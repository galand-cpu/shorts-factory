"""The free AI chain: one Gemini-style request in, {"text", "via"} out - the same answer the n8n gateway gives, so
no writer changes. Every provider here is $0; each one REFUSES (429 / error) at its free limit, none can charge:

  1. Gemini direct   GEMINI_API_KEY (free AI Studio key, project WITHOUT billing): Flash -> Flash-Lite -> newest Gemma
  2. Groq            GROQ_API_KEY (free plan, no card): openai/gpt-oss-120b -> qwen
  3. GitHub Models   the run's own GITHUB_TOKEN (workflow permission `models: read`): DeepSeek V3 -> GPT-4.1
  4. OpenRouter      OPENROUTER_API_KEY, ":free" models only, sharing the council's daily cap: DeepSeek (when free) -> GLM -> Nemotron 3.5 -> Gemma
  5. n8n gateway     GATEWAY_URL/GATEWAY_TOKEN (the old route, its own Gemini key) - first when there is no Gemini key yet

A provider without its key is skipped. A reply that should be JSON but is not counts as a failure and the next one tries.
Every script still goes to the same 7/10 editors afterwards: who wrote it never changes the bar.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

GEMINI = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]      # each has its own free daily limit; Gemma found at run time
GROQ = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
GITHUB = "https://models.github.ai/inference/chat/completions"
GITHUB_MODELS = ["deepseek/deepseek-v3-0324", "openai/gpt-4.1"]
OPENROUTER_MODELS = ["z-ai/glm-5.3:free", "nvidia/nemotron-3.5-super-vl:free", "google/gemma-4-31b-it:free"]      # preference; any free DeepSeek goes first
OPENROUTER_TRIES = 3     # each try counts against the shared daily cap
OPENROUTER_LIST = "https://openrouter.ai/api/v1/models"
_cache: dict = {}


class Failed(ConnectionError):      # callers already treat a lost connection as "the AI is busy: lose this try, not the video"
    pass


# ------------------------------------------------------------------ helpers
def _post(url: str, body: dict, headers: dict, timeout: float) -> dict:
    from worker.trends import net
    net.check(url)                       # the free-host gate: only hosts listed as $0 can be called
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=max(20, timeout)) as r:
        return json.loads(r.read().decode() or "{}")


def _get(url: str, headers: dict | None = None, timeout: float = 30) -> dict:
    from worker.trends import net
    net.check(url)
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def wants_json(req: dict) -> bool:
    gc = req.get("generationConfig") or {}
    return bool(gc.get("responseSchema") or gc.get("responseMimeType") == "application/json")


def has_media(req: dict) -> bool:
    return any("inline_data" in p or "inlineData" in p or "file_data" in p or "fileData" in p for c in req.get("contents", []) for p in c.get("parts", []))


def flatten(req: dict) -> tuple[str, str]:
    """(system, prompt) as plain text, with the JSON schema spelled out for models that have no schema mode."""
    sys_ = "\n".join(p.get("text", "") for p in (req.get("systemInstruction") or {}).get("parts", []))
    text = "\n\n".join(p.get("text", "") for c in req.get("contents", []) for p in c.get("parts", []) if "text" in p)
    schema = (req.get("generationConfig") or {}).get("responseSchema")
    if schema:
        text += "\n\nReply with ONLY one JSON value, no markdown fences, no comments, matching this schema (Gemini schema types):\n" + json.dumps(schema)
    elif wants_json(req):
        text += "\n\nReply with ONLY valid JSON, no markdown fences."
    return sys_, text


def clean(text: str, as_json: bool) -> str:
    """Strip thinking and fences; for JSON keep the outermost object/array and prove it parses."""
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    if not as_json:
        return t
    t = re.sub(r"```(?:json)?", "", t)
    starts = [i for i in (t.find("{"), t.find("[")) if i >= 0]
    if not starts:
        raise Failed("reply had no JSON")
    a = min(starts)
    b = t.rfind("}" if t[a] == "{" else "]")
    t = t[a:b + 1]
    json.loads(t)                        # raises -> this model failed, the next one tries
    return t


# ------------------------------------------------------------------ providers (each returns text or raises)
def _gemini_text(d: dict) -> str:
    c = ((d.get("candidates") or [{}])[0].get("content") or {})
    return "".join(p.get("text", "") for p in c.get("parts", []) if not p.get("thought"))


def gemma_name(key: str) -> list[str]:
    if "gemma" not in _cache:
        try:
            names = [m["name"].replace("models/", "") for m in _get(f"{GEMINI}/models?pageSize=1000", {"x-goog-api-key": key}).get("models", [])
                     if "generateContent" in (m.get("supportedGenerationMethods") or [])]
        except Exception:  # noqa: BLE001
            names = []
        ver = lambda n: int((re.match(r"gemma-(\d+)", n) or [0, 0])[1])
        size = lambda n: int((re.search(r"(\d+)b", n) or [0, 0])[1])
        _cache["gemma"] = sorted((n for n in names if re.match(r"gemma-\d", n) and not re.search(r"embed|nano|tts|image", n)),
                                 key=lambda n: (-ver(n), -size(n), len(n)))[:2]
    return _cache["gemma"]


def gemini(req: dict, timeout: float, log) -> tuple[str, str]:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise LookupError("no GEMINI_API_KEY")
    as_json, last = wants_json(req), None
    for m in GEMINI_MODELS + gemma_name(key):
        body = req
        if m.startswith("gemma"):        # Gemma has no system role or schema mode: spell both out in the prompt
            s, t = flatten(req)
            body = {"contents": [{"parts": [{"text": (s + "\n\n" if s else "") + t}]}],
                    "generationConfig": {"temperature": (req.get("generationConfig") or {}).get("temperature", .7), "maxOutputTokens": 8192}}
        try:
            d = _post(f"{GEMINI}/models/{m}:generateContent", body, {"x-goog-api-key": key}, timeout)
            return clean(_gemini_text(d), as_json), f"{m} (direct)"
        except Exception as e:  # noqa: BLE001 - quota, overload or a bad reply: the next model tries
            last = e
            log(f"  AI: {m} skipped ({_why(e)})")
    raise Failed(f"Gemini direct: {_why(last)}")


def _chat(url: str, headers: dict, models: list[str], name: str, req: dict, timeout: float, log, before=None) -> tuple[str, str]:
    if has_media(req):
        raise LookupError(f"{name} gets text only")
    s, t = flatten(req)
    msgs = ([{"role": "system", "content": s}] if s else []) + [{"role": "user", "content": t}]
    temp = (req.get("generationConfig") or {}).get("temperature", .7)
    last = None
    for m in models:
        try:
            if before:
                before(m)
            d = _post(url, {"model": m, "messages": msgs, "temperature": temp, "max_tokens": 8192}, headers, timeout)
            return clean(d["choices"][0]["message"].get("content") or "", wants_json(req)), f"{name} {m}"
        except LookupError:
            raise
        except Exception as e:  # noqa: BLE001
            last = e
            log(f"  AI: {name} {m} skipped ({_why(e)})")
    raise Failed(f"{name}: {_why(last)}")


def groq(req: dict, timeout: float, log) -> tuple[str, str]:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        raise LookupError("no GROQ_API_KEY")
    return _chat(GROQ, {"Authorization": f"Bearer {key}"}, GROQ_MODELS, "Groq", req, timeout, log)


def github(req: dict, timeout: float, log) -> tuple[str, str]:
    tok = os.environ.get("GITHUB_TOKEN", "").strip() if os.environ.get("GITHUB_ACTIONS") == "true" else ""
    if not tok:
        raise LookupError("GitHub Models only inside GitHub Actions")
    return _chat(GITHUB, {"Authorization": f"Bearer {tok}"}, GITHUB_MODELS, "GitHub Models", req, timeout, log)


def openrouter_models() -> list[str]:
    if "or" not in _cache:
        try:
            free = [m["id"] for m in _get(OPENROUTER_LIST).get("data", []) if m["id"].endswith(":free")]
        except Exception:  # noqa: BLE001
            free = []
        deep = [m for m in free if "deepseek" in m]
        _cache["or"] = (deep[:1] + [m for m in OPENROUTER_MODELS if not free or m in free])[:OPENROUTER_TRIES]
    return _cache["or"]


def openrouter(req: dict, timeout: float, log) -> tuple[str, str]:
    from worker import council
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise LookupError("no OPENROUTER_API_KEY")

    def before(m):
        if not m.endswith(":free"):
            raise LookupError(f"{m} is not free; refused ($0 rule)")
        if council._count() >= council.CAP:
            raise LookupError(f"OpenRouter cap of {council.CAP} calls reached today")
        council._count(1)                # one shared daily counter with the council, so the free account never runs out
    return _chat(council.URL, {"Authorization": f"Bearer {key}", "X-Title": "shorts-factory writer"}, openrouter_models(), "OpenRouter", req, timeout, log, before)


def gateway(req: dict, timeout: float, log) -> tuple[str, str]:
    url, tok = os.environ.get("GATEWAY_URL", "").strip(), os.environ.get("GATEWAY_TOKEN", "").strip()
    if not (url and tok):
        raise LookupError("no gateway")
    r = urllib.request.Request(url.rstrip("/") + "/story", data=json.dumps({"request": req}).encode(), method="POST",
                               headers={"Content-Type": "application/json", "X-GH-Gateway": tok})
    with urllib.request.urlopen(r, timeout=max(30, timeout)) as resp:
        d = json.loads(resp.read().decode() or "{}")
    d = d[0] if isinstance(d, list) and d else d
    return d["text"], str(d.get("via") or "gateway")


def _why(e) -> str:
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTP {e.code}" + (" (free limit or busy)" if e.code == 429 else "")
    return f"{type(e).__name__}: {str(e)[:80]}" if e else "no answer"


# ------------------------------------------------------------------ the chain
def order() -> list[tuple[str, object, float]]:
    """(name, provider, the most seconds it may use). With no Gemini key yet the old gateway keeps its place at the front."""
    backups = [("groq", groq, 150), ("github", github, 240), ("openrouter", openrouter, 240)]
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return [("gemini", gemini, 300)] + backups + [("gateway", gateway, 600)]
    return [("gateway", gateway, 600)] + backups


def story(req: dict, timeout: float = 960, log=print) -> dict:
    """One answer from the first free provider that gives a usable one, within `timeout` seconds in all."""
    end, tried = time.time() + timeout, []
    for name, fn, most in order():
        left = end - time.time()
        if left < 20:
            break
        try:
            text, via = fn(req, min(most, left), log)
            if tried:
                log(f"  AI: answered by {via} after {', '.join(tried)} failed")
            return {"text": text, "via": via}
        except LookupError as e:         # not set up / not suitable: skip quietly
            if name in ("gemini", "gateway"):
                log(f"  AI: {name} not used ({e})")
        except Exception as e:  # noqa: BLE001
            tried.append(name)
            log(f"  AI: {name} failed ({_why(e)})")
    raise Failed("every free AI was busy or unreachable: " + (", ".join(tried) or "none set up"))

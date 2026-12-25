"""Offline: the free AI chain (worker/ai.py). No network: every provider call is faked.
Checks the order, skipping on 429/500, JSON proof, the $0 guards and that the factory/Orbit writers use it."""
import json
import os
import sys
import tempfile
import urllib.error
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker import ai, council  # noqa: E402
from worker.trends import net  # noqa: E402

REQ = {"contents": [{"parts": [{"text": "Write it."}]}],
       "generationConfig": {"responseMimeType": "application/json", "temperature": .5, "responseSchema": {"type": "OBJECT", "properties": {"a": {"type": "STRING"}}}}}
KEYS = ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "GATEWAY_URL", "GATEWAY_TOKEN", "GITHUB_TOKEN", "GITHUB_ACTIONS")


def err(code):
    return urllib.error.HTTPError("u", code, "busy", {}, None)


def setup(env: dict, script: dict):
    """script: url-part -> list of replies (an int = HTTP error code, a str = model text)."""
    for k in KEYS:
        os.environ.pop(k, None)
    os.environ.update(env)
    ai._cache.clear()
    ai._cache["gemma"] = ["gemma-4-31b-it"]
    ai._cache["or"] = ["deepseek/deepseek-chat:free", "z-ai/glm-5.3:free"]
    calls = []

    def post(url, body, headers, timeout):
        net.check(url)
        key = next(k for k in script if k in url + " " + str(body.get("model", "")))
        calls.append(key)
        r = script[key].pop(0)
        if isinstance(r, int):
            raise err(r)
        if "generativelanguage" in url:
            return {"candidates": [{"content": {"parts": [{"thought": True, "text": "hmm"}, {"text": r}]}}]}
        return {"choices": [{"message": {"content": r}}]}

    def gw(req, timeout, log):
        if not os.environ.get("GATEWAY_URL"):
            raise LookupError("no gateway")       # like the real one
        calls.append("gateway")
        r = script["gateway"].pop(0)
        if isinstance(r, int):
            raise err(r)
        return r, "gemini-flash (gateway)"
    ai._post = post
    globals()["_gw"] = gw
    return calls


def run(req=REQ):
    lines = []
    orig, ai.gateway = ai.gateway, _gw
    try:
        return ai.story(req, timeout=900, log=lines.append), lines
    finally:
        ai.gateway = orig


def no_key_keeps_gateway_first_then_backups():
    calls = setup({"GATEWAY_URL": "x", "GATEWAY_TOKEN": "y", "GROQ_API_KEY": "g"},
                  {"gateway": [500], "groq.com": ['```json\n{"a": "from groq"}\n```']})
    r, lines = run()
    assert calls == ["gateway", "groq.com"], calls
    assert json.loads(r["text"]) == {"a": "from groq"} and r["via"] == "Groq openai/gpt-oss-120b", r
    assert any("answered by Groq" in x for x in lines)
    print("  no Gemini key yet: the old gateway goes first; when it is busy (500) Groq writes instead of skipping")


def gemini_first_and_its_own_models_fall_back():
    calls = setup({"GEMINI_API_KEY": "k"}, {"gemini-flash-latest": [429], "gemini-flash-lite-latest": ['{"a": "lite"}']})
    r, _ = run()
    assert calls == ["gemini-flash-latest", "gemini-flash-lite-latest"] and r["via"] == "gemini-flash-lite-latest (direct)"
    assert json.loads(r["text"]) == {"a": "lite"}      # the thought part is dropped
    print("  with the free Gemini key: Flash at its limit (429) -> Flash-Lite answers, thinking text removed")


def bad_json_is_a_failure_and_the_next_model_tries():
    calls = setup({"GEMINI_API_KEY": "k", "GROQ_API_KEY": "g"},
                  {"gemini-flash-latest": ["not json"], "gemini-flash-lite-latest": [503], "gemma": [429],
                   "gpt-oss-120b": ["<think>plan</think> sorry"], "qwen": ['{"a": "qwen"}']})
    r, _ = run()
    assert r["via"] == "Groq qwen/qwen3.8-27b" and calls[-1] == "qwen", calls
    print("  a reply that is not valid JSON never reaches the editor: the next free model writes it")


def github_models_only_inside_actions_and_deepseek_first():
    calls = setup({"GITHUB_TOKEN": "t"}, {})
    try:
        run()
        raise AssertionError("should fail: nothing set up")
    except ai.Failed:
        pass
    assert calls == []
    calls = setup({"GITHUB_TOKEN": "t", "GITHUB_ACTIONS": "true"}, {"deepseek-v3": ['{"a": "deepseek"}']})
    r, _ = run()
    assert r["via"] == "GitHub Models deepseek/deepseek-v3-0324"
    print("  GitHub Models uses the run's own token (only in GitHub Actions) and asks DeepSeek V3 first")


def openrouter_free_only_and_shares_the_council_cap():
    council.USE = Path(tempfile.mkdtemp()) / "calls.json"
    calls = setup({"OPENROUTER_API_KEY": "o"}, {"deepseek": [429], "glm": ['{"a": "glm"}']})
    r, _ = run()
    assert r["via"] == "OpenRouter z-ai/glm-5.3:free" and council._count() == 2
    council._count(council.CAP)
    calls = setup({"OPENROUTER_API_KEY": "o"}, {"deepseek": ['{"a": 1}']})
    try:
        run()
        raise AssertionError("cap ignored")
    except ai.Failed:
        pass
    assert calls == []
    ai._cache.clear(); ai._cache["or"] = ["some/paid-model"]
    try:
        ai.openrouter(REQ, 60, print)
        raise AssertionError("paid model allowed")
    except LookupError as e:
        assert "not free" in str(e) or "cap" in str(e)
    print("  OpenRouter: ':free' models only, and the same daily cap as the council (never runs the free account out)")


def pictures_go_to_gemini_only_and_total_failure_is_busy():
    img = {"contents": [{"parts": [{"text": "Rate"}, {"inline_data": {"mime_type": "image/jpeg", "data": "AA=="}}]}]}
    calls = setup({"GROQ_API_KEY": "g", "GITHUB_TOKEN": "t", "GITHUB_ACTIONS": "true"}, {})
    try:
        run(img)
        raise AssertionError("text-only models got a picture")
    except ai.Failed as e:
        assert isinstance(e, ConnectionError)          # callers already treat this as "the AI is busy"
    assert calls == []
    print("  a picture review only goes to Gemini; if no AI answers, writers see 'busy' (lose the try, not the video)")


def gemma_gets_plain_prompt():
    seen = {}
    setup({"GEMINI_API_KEY": "k"}, {"gemini-flash-latest": [429], "gemini-flash-lite-latest": [429], "gemma": ['{"a": "g"}']})
    real = ai._post

    def spy(url, body, headers, timeout):
        seen[url] = body
        return real(url, body, headers, timeout)
    ai._post = spy
    r, _ = run({**REQ, "systemInstruction": {"parts": [{"text": "SYS"}]}})
    body = next(v for k, v in seen.items() if "gemma" in k)
    assert "responseSchema" not in json.dumps(body) and body["contents"][0]["parts"][0]["text"].startswith("SYS")
    assert "matching this schema" in body["contents"][0]["parts"][0]["text"] and r["via"].startswith("gemma")
    print("  Gemma gets the system note and the JSON shape inside the prompt (it has no schema mode)")


def wired_in_and_free_hosts():
    for h in ("generativelanguage.googleapis.com", "api.groq.com", "models.github.ai"):
        assert h in net.FREE_HOSTS
    for f in ("factory", "trends", "orbit-episode"):
        y = yaml.safe_load((ROOT / ".github" / "workflows" / f"{f}.yml").read_text(encoding="utf-8"))
        assert y["permissions"].get("models") == "read", f
        text = (ROOT / ".github" / "workflows" / f"{f}.yml").read_text(encoding="utf-8")
        assert "GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}" in text and "GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}" in text
    run_py = (ROOT / "ci" / "run.py").read_text(encoding="utf-8")
    assert 'if path == "story":' in run_py and "ai.story(" in run_py
    assert "ai.story(" in (ROOT / "orbit" / "pipeline" / "write.py").read_text(encoding="utf-8")
    assert "claude" not in (ROOT / "worker" / "ai.py").read_text(encoding="utf-8").lower()       # owner: free models only
    print("  every writer (factory, research, Little Orbit) uses the chain; new hosts are on the $0 list")


if __name__ == "__main__":
    no_key_keeps_gateway_first_then_backups()
    gemini_first_and_its_own_models_fall_back()
    bad_json_is_a_failure_and_the_next_model_tries()
    github_models_only_inside_actions_and_deepseek_first()
    openrouter_free_only_and_shares_the_council_cap()
    pictures_go_to_gemini_only_and_total_failure_is_busy()
    gemma_gets_plain_prompt()
    wired_in_and_free_hosts()
    print("free AI chain (Gemini direct, Groq, GitHub Models, OpenRouter free, gateway; $0 guards): all checks passed")

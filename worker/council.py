"""A $0 "LLM Council" (the idea of Andrej Karpathy's llm-council, rebuilt here; his code is not copied).

Stage 1  every member judges the same thing on its own (same prompt, same JSON shape):
         the free Gemini route we already use + free OpenRouter models from other makers.
Stage 2  the chairman reads all opinions, anonymised as Opinion A, B, C (so nobody plays favourites), notes where they
         disagree, and returns the final verdict in the same JSON shape.
If OpenRouter has no key, is busy, or today's call cap is used up, the council is just the usual single editor, so
nothing ever stops. Only ':free' models are allowed (refused before sending); a free account cannot be charged.
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEMBERS = ["z-ai/glm-5.3:free", "nvidia/nemotron-3-ultra-550b-a55b:free"]      # + the free Gemini route = 3 makers
URL = "https://openrouter.ai/api/v1/chat/completions"
CAP = 40                 # OpenRouter calls a day (free accounts get about 50; the laptop app shares the key)
USE = ROOT / "data" / "research" / "_openrouter_calls.json"


def _count(add: int = 0) -> int:
    u = json.loads(USE.read_text(encoding="utf-8")) if USE.exists() else {}
    n = u.get(date.today().isoformat(), 0) + add
    if add:
        USE.parent.mkdir(parents=True, exist_ok=True)
        USE.write_text(json.dumps({date.today().isoformat(): n}), encoding="utf-8")
    return n


def openrouter(model: str, text: str, timeout: int = 180) -> str:
    if not model.endswith(":free"):
        raise ValueError(f"{model} is not a free model; refused ($0 rule)")
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise LookupError("no OpenRouter key")
    from worker.trends import net
    net.check(URL)                      # the module-wide free-host gate
    if _count() >= CAP:
        raise LookupError(f"OpenRouter cap of {CAP} calls reached today")
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": text + "\n\nReply with the JSON object only."}],
                       "response_format": {"type": "json_object"}, "temperature": .2}).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                                          "X-Title": "shorts-factory council"})
    _count(1)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())["choices"][0]["message"]["content"] or ""
    return out[out.find("{"): out.rfind("}") + 1]


def judge(text: str, schema: dict, ask, log: list | None = None) -> str:
    """Returns the JSON text of the verdict, exactly like ask() would. ask = the free Gemini route."""
    log = log if log is not None else []
    first = ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": schema}})
    opinions = [first]
    for m in MEMBERS:
        try:
            o = openrouter(m, text + "\n\nJSON shape to return: " + json.dumps(schema))
            json.loads(o)
            opinions.append(o)
        except Exception as e:  # noqa: BLE001 - a missing member never stops the verdict
            log.append(f"council: {m.split('/')[0]} skipped ({type(e).__name__}: {str(e)[:80]})")
    if len(opinions) == 1:
        log.append("council: only the usual editor this time")
        return first
    names = "ABCDEFG"
    shown = "\n\n".join(f"Opinion {names[i]}:\n{o}" for i, o in enumerate(opinions))
    final = ask({"contents": [{"parts": [{"text": f"""You chair a council of independent editors. They each judged the task below; their identities are hidden.
Read every opinion, weigh where they agree and disagree, and give the council's FINAL verdict in exactly the same JSON shape.
Be strict: when the editors disagree about a mark, explain nothing, just give the mark the strongest argument supports; never round up to pass something.

THE TASK THEY JUDGED:
{text}

THEIR OPINIONS:
{shown}"""}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .1, "responseSchema": schema}})
    log.append(f"council: {len(opinions)} editors (Gemini + {len(opinions) - 1} OpenRouter free models), chairman decided")
    return final

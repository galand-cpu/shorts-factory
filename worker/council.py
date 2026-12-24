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
SEATS = [      # each seat = one council member; if its model is busy (free models get crowded) the next one sits in
    ["z-ai/glm-5.3:free", "prime-intellect/intellect-4:free", "google/gemma-4-31b-it:free"],
    ["nvidia/nemotron-3.5-super-vl:free", "nvidia/nemotron-3-ultra-550b-a55b:free"]]
MEMBERS = [s[0] for s in SEATS]      # + the free Gemini route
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


def judge(text: str, schema: dict, ask, log: list | None = None, merge=None) -> str:
    """Returns the JSON text of the verdict, exactly like ask() would. ask = the free Gemini route.
    Free fallbacks only: if Gemini fails, the OpenRouter ':free' seats still judge; if the chairman fails, merge(opinions)
    decides (e.g. the strictest mark), else the first opinion. Raises only when no editor at all answered."""
    log = log if log is not None else []
    opinions = []
    try:
        first = ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": schema}})
        json.loads(first)
        opinions.append(first)
    except Exception as e:  # noqa: BLE001 - timeouts happen on the free route
        log.append(f"council: Gemini editor failed ({type(e).__name__}: {str(e)[:60]}); free OpenRouter seats judge")
        first = None
    for seat in SEATS:
        for m in seat:
            try:
                o = openrouter(m, text + "\n\nJSON shape to return: " + json.dumps(schema))
                json.loads(o)
                opinions.append(o)
                log.append(f"council: seat taken by {m}")
                break
            except LookupError as e:          # no key / today's cap: stop asking OpenRouter at all
                log.append(f"council: {e}")
                seat = None
                break
            except Exception as e:  # noqa: BLE001 - busy or broken: the next model in this seat tries
                log.append(f"council: {m} busy ({type(e).__name__}: {str(e)[:60]})")
        if seat is None:
            break
    if not opinions:
        raise RuntimeError("no editor answered (Gemini and every free seat failed)")
    if len(opinions) == 1:
        log.append("council: only one editor this time" + ("" if first else " (a free OpenRouter model)"))
        return opinions[0]
    names = "ABCDEFG"
    shown = "\n\n".join(f"Opinion {names[i]}:\n{o}" for i, o in enumerate(opinions))
    try:
        final = _chair(ask, text, shown, schema)
        json.loads(final)
    except Exception as e:  # noqa: BLE001
        log.append(f"council: chairman failed ({type(e).__name__}); " + ("strictest mark of each editor used" if merge else "first opinion used"))
        return merge(opinions) if merge else opinions[0]
    log.append(f"council: {len(opinions)} editors (" + ("Gemini + " if first else "") + f"{len(opinions) - (1 if first else 0)} OpenRouter free models), chairman decided")
    return final


def _chair(ask, text, shown, schema):
    return ask({"contents": [{"parts": [{"text": f"""You chair a council of independent editors. They each judged the task below; their identities are hidden.
Read every opinion, weigh where they agree and disagree, and give the council's FINAL verdict in exactly the same JSON shape.
Be strict: when the editors disagree about a mark, explain nothing, just give the mark the strongest argument supports; never round up to pass something.

THE TASK THEY JUDGED:
{text}

THEIR OPINIONS:
{shown}"""}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .1, "responseSchema": schema}})

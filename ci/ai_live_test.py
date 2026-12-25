"""TEMPORARY live check of the free AI chain inside GitHub Actions (removed before the PR is merged)."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worker import ai, council
council.USE = Path("/tmp/or_calls.json")
REQ = {"contents": [{"parts": [{"text": "Give one surprising, true psychology fact for a 30-second Short, with a one-line hook."}]}],
       "generationConfig": {"responseMimeType": "application/json", "temperature": .7,
                            "responseSchema": {"type": "OBJECT", "required": ["hook", "fact"], "properties": {"hook": {"type": "STRING"}, "fact": {"type": "STRING"}}}}}
saved = {k: os.environ.get(k, "") for k in ("GATEWAY_URL", "GATEWAY_TOKEN", "OPENROUTER_API_KEY", "GITHUB_TOKEN")}
def only(*keep):
    for k, v in saved.items():
        os.environ[k] = v if k in keep else ""
    ai._cache.clear()
for label, keep in (("GitHub Models only", ("GITHUB_TOKEN",)), ("OpenRouter free only", ("OPENROUTER_API_KEY",)),
                    ("full chain as production (gateway first)", tuple(saved))):
    only(*keep)
    t = time.time()
    try:
        r = ai.story(REQ, timeout=600, log=lambda *a: print(*a, flush=True))
        print(f"RESULT {label}: OK by {r['via']} in {time.time()-t:.0f}s -> {json.loads(r['text'])}", flush=True)
    except Exception as e:
        print(f"RESULT {label}: FAILED {type(e).__name__}: {str(e)[:200]}", flush=True)

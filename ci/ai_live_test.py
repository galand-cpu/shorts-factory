"""TEMPORARY live check inside GitHub Actions (removed before merge): are Groq and Gemini real services, and does the chain answer?"""
import json, os, sys, time, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
ai_UA = "shorts-factory/1.0 (+https://github.com/galand-cpu/shorts-factory)"
for name, url in (("Groq", "https://api.groq.com/openai/v1/models"), ("Gemini", "https://generativelanguage.googleapis.com/v1beta/models")):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ai_UA}), timeout=30) as r:
            print(f"RESULT {name} alive? {r.status} {r.read()[:120]!r}", flush=True)
    except urllib.error.HTTPError as e:
        print(f"RESULT {name} alive? HTTP {e.code} (expected 401/403 with no key) {e.read()[:160]!r}", flush=True)
from worker import ai, council
council.USE = Path("/tmp/or_calls.json")
REQ = {"contents": [{"parts": [{"text": "Give one surprising, true psychology fact for a 30-second Short, with a one-line hook."}]}],
       "generationConfig": {"responseMimeType": "application/json", "temperature": .7,
                            "responseSchema": {"type": "OBJECT", "required": ["hook", "fact"], "properties": {"hook": {"type": "STRING"}, "fact": {"type": "STRING"}}}}}
t = time.time()
try:
    r = ai.story(REQ, timeout=900, log=lambda *a: print(*a, flush=True))
    print(f"RESULT full chain as production: OK by {r['via']} in {time.time()-t:.0f}s -> {json.loads(r['text'])}", flush=True)
except Exception as e:
    print(f"RESULT full chain as production: FAILED {type(e).__name__}: {str(e)[:200]}", flush=True)

"""One-off live test (branch only): does the explainer writer now follow THIS channel's research targets?
Writes one Short per explainer channel with the free AI (Groq, then OpenRouter only - the n8n gateway and its Gemini key
stay for production), checks each against the targets, and saves everything to follow-out/. Nothing is rendered,
voiced, uploaded or committed."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from worker import ai, explain  # noqa: E402
from worker.learning import reference as R  # noqa: E402

OUT = ROOT / "follow-out"
OUT.mkdir(exist_ok=True)
ai.order = lambda: [("groq", ai.groq, 150), ("openrouter", ai.openrouter, 240)]      # protect production's gateway quota
calls = []


def ask(req):
    r = ai.story(req, timeout=400)
    calls.append(r["via"])
    return r["text"]


res = {}
for brand in sys.argv[1:] or ["cpf", "lab", "tmrw"]:
    t = R.targets(brand, "short")
    try:
        s = explain.write(brand, ask, "short", tries=3)
        res[brand] = {"targets": t, "targets_text": R.targets_text(t), "title": s.get("title"), "editor": s.get("editor"),
                      "below_a_plus": s.get("below_a_plus", False), "research_check": s.get("research_check"),
                      "lines": [{"text": l["text"], "view": l["view"], "pause": l["pause"]} for l in s["lines"]]}
    except Exception as e:  # noqa: BLE001
        res[brand] = {"targets": t, "error": str(e)[:400]}
    (OUT / "results.json").write_text(json.dumps({"results": res, "ai_calls": calls}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(brand, json.dumps(res[brand].get("research_check") or res[brand].get("error"))[:600], flush=True)
    time.sleep(20)
print("AI calls:", len(calls), sorted(set(calls)))

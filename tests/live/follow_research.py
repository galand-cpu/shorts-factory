"""One-off live test (branch only): does the explainer writer now follow THIS channel's research targets?
Writes one Short per explainer channel with the free AI (Groq, then OpenRouter only - the n8n gateway and its Gemini key
stay for production), checks each against the targets, and saves everything to follow-out/. Nothing is rendered,
voiced, uploaded or committed."""
import json
import os
import sys
import time
import urllib.request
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
    if os.environ.get("LOCAL_LLM"):      # an open model on this runner (Apache-2.0 Qwen 7B): no shared quota at all
        sys_, text = ai.flatten(req)
        body = {"messages": ([{"role": "system", "content": sys_}] if sys_ else []) + [{"role": "user", "content": text}],
                "temperature": .6, "max_tokens": 1800, "response_format": {"type": "json_object"}}
        r = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=1800) as x:
            out = json.load(x)["choices"][0]["message"]["content"]
        calls.append("local qwen2.5-vl-7b (text)")
        return ai.clean(out, True)
    r = ai.story(req, timeout=400)
    calls.append(r["via"])
    return r["text"]


res = {}
for brand in sys.argv[1:] or ["cpf", "lab", "tmrw"]:
    t = R.targets(brand, "short")
    try:
        s = explain.write(brand, ask, "short", tries=2)
        res[brand] = {"targets": t, "targets_text": R.targets_text(t), "title": s.get("title"), "editor": s.get("editor"),
                      "below_a_plus": s.get("below_a_plus", False), "research_check": s.get("research_check"),
                      "lines": [{"text": l["text"], "view": l["view"], "pause": l["pause"]} for l in s["lines"]]}
    except Exception as e:  # noqa: BLE001
        res[brand] = {"targets": t, "error": str(e)[:400]}
    (OUT / "results.json").write_text(json.dumps({"results": res, "ai_calls": calls}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(brand, json.dumps(res[brand].get("research_check") or res[brand].get("error"))[:600], flush=True)
    time.sleep(20)
print("AI calls:", len(calls), sorted(set(calls)))

"""CanPolymer search mode, offline: brand profile, topic bank, rules, skin, schedule routing, quote line, no long Reels."""
import json, sys
from pathlib import Path
from datetime import datetime
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import explain, cine, youtube, pipeline  # noqa: E402

b = explain.BRANDS["cpf"]
assert b["search"] and b["views"] == explain.BASE_VIEWS and "canpolymer.com" in b["quote"]
# the topic bank: enough topics, each with an angle, a known pillar and at least 2 facts, all usable for Shorts and long
bank = explain.topics("cpf")
assert len(bank) >= 12, len(bank)
for t in bank:
    assert t["pillar"] in b["pillars"], t["id"]
    assert len(t["facts"]) >= 2 and t["angle"] and "short" in t["form"] and "long" in t["form"], t["id"]
assert len({t["id"] for t in bank}) == len(bank)
# rules carry search mode for cpf only
r = explain._rules("cpf", "short")
assert "SEARCH MODE" in r and "Never quote prices" in r and "SHORT:" in r
assert "SEARCH MODE" not in explain._rules("lab", "short")
assert "Never quote prices" in explain._rules("cpf", "long")
# the quote line is added once
d = explain._with_quote("What is MFI? It is how easily a melt flows.", "cpf")
assert d.endswith(b["quote"]) and explain._with_quote(d, "cpf") == d and explain._with_quote("x", "lab") == "x"
# skin: its own file, parses as a set of definitions the explainer needs
skin = ROOT / "brand" / "story" / (explain.SKIN["cpf"] + ".js")
js = skin.read_text(encoding="utf-8")
assert "const SK=" in js and "#FFD34D" in js and "Oswald" not in js
# picking a topic works with an empty log
assert explain.pick_topic("cpf", "long")["id"]
# transitions, YouTube category, length limit, dark-frame check
assert cine.BRAND_TRANS["cpf"] and "flash" not in cine.BRAND_TRANS["cpf"]
assert youtube.CATEGORY["cpf"] == "28" and pipeline.MAX_SECONDS["cpf"] == 90.0
# schedule: 1 Short a day, long Mon/Wed/Fri, explainer route on, old stock retired
from ci import run  # noqa: E402
assert "cpf" in run.EXPLAIN and run.CPF_SEARCH and run.LONG_HOUR["cpf"] == [6] and run.LONG_SLOT["cpf"] == ["10:00"]
assert json.loads((ROOT / "brand/story/live.json").read_text())["cpf"] == 1
day = json.loads((ROOT / "brand/story/longform.json").read_text())["cpf"]
assert [x[:3] for x in day.split(",")] == ["mon", "wed", "fri"]
assert all(json.loads(f.read_text(encoding="utf-8")).get("explain") for f in (ROOT / "topics/story-stock/cpf").glob("*.json"))      # only search-mode explainers in stock; old thriller scripts stay retired
# produce_cpf hands over to the explainer when uploading
called = []
run.produce_explain = lambda brand: called.append(brand)
run.produce_cpf()
assert called == ["cpf"]
# no Instagram Reel for a long CanPolymer video; Facebook still queued when connected
from worker import app  # noqa: E402
app.instagram.connected = lambda brand: True
app.facebook.connected = lambda brand: True
j = {"brand": "cpf", "form": "long"}; app._queue_social(j, "now")
assert "ig_status" not in j and j["fb_status"] == "waiting"
j = {"brand": "cpf", "form": "short"}; app._queue_social(j, "now")
assert j["ig_status"] == "waiting"
j = {"brand": "ntm", "form": "long"}; app._queue_social(j, "now")
assert j["ig_status"] == "waiting"      # other channels unchanged
print("CanPolymer search mode: all checks passed")

# plastics icons exist in both the drawing code and the allowed list
ejs = (ROOT / "brand/story/explain.js").read_text(encoding="utf-8")
for name in ("pellets", "bag", "molder", "bottle", "cap", "film", "pipe", "truck", "thermo", "certificate"):
    assert name in explain.ICONS and f"  {name}:()=>" in ejs, name


# a 7/10 draft survives when the AI stops answering on a later try (bug seen 2026-12-23: 4, 7, 5, then "too slow" lost the 7)
def good_lines():
    views = ["title", "icon", "list", "stat", "steps", "versus", "question", "icon", "chart", "title", "end"]
    items = {"title": ["Black specks explained", "pellets"], "icon": ["molder", "the barrel"], "list": ["thermo|too hot", "clock|too long"],
             "stat": ["10 minutes", "the MFI test time"], "steps": ["pellets|feed", "molder|melt", "cap|part"], "versus": ["check|clean", "cross|burnt"],
             "question": ["Where do specks come from?"], "chart": ["a|1", "b|2"], "end": []}
    return [{"text": f"Line {i} about black specks in molded caps and what a buyer should check first.", "view": v, "items": items[v]} for i, v in enumerate(views)]


calls = {"n": 0}
def flaky_ask(req):
    calls["n"] += 1
    text = req["contents"][0]["parts"][0]["text"]
    if "toughest editor" in text:
        return json.dumps({"hook": 7, "clear": 7, "true": 8, "pictures": 7, "payoff": 7, "wrong_pictures": [], "problems": ["could be sharper"]})
    if calls["n"] > 2:
        raise RuntimeError("the AI is too slow right now")
    return json.dumps({"title": "Black specks in molded parts: the causes", "description": "Why black specks appear.", "tags": ["molding"], "lines": good_lines()})


explain._validate = lambda s, brand, form: []
out = explain.write("cpf", flaky_ask, "short")
assert out["editor"] == 7 and out.get("below_a_plus") and out["description"].endswith(b["quote"]), out.get("editor")
# with no checked draft yet, the error still reaches the caller (the factory then falls back)
def dead_ask(req):
    raise RuntimeError("the AI is too slow right now")
try:
    explain.write("cpf", dead_ask, "short"); raise SystemExit("should have raised")
except RuntimeError:
    pass
print("CanPolymer icons + keep-best-draft: all checks passed")

# CanPolymer's look never shows another channel's name (sample 5 had "TOMORROW EXPLAINED" on the badge and end card)
skin_js = (ROOT / "brand/story/cpfx.js").read_text(encoding="utf-8")
import re as _re
assert not _re.search(r"(?i)tomorrow|the future|mind lab", skin_js), "another channel's branding in cpfx.js"
assert "CANPOLYMER" in skin_js and "icon('pellets'" in skin_js
print("CanPolymer branding only: all checks passed")

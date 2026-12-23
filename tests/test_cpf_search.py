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
assert not list((ROOT / "topics/story-stock/cpf").glob("*.json"))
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

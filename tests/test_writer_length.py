"""A too-short explainer draft is repaired (not thrown away), and research pauses the writer missed are set by rule
and recorded as such - so the research provably reaches the finished script."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import explain as E  # noqa: E402
from worker.learning import reference as R  # noqa: E402

aim = {"refs": 1, "pauses_per_min": 7.0, "form": "short", "hook_words": 14}
views = sorted(E.BRANDS["lab"]["views"] - {"end"})
short = {"title": "t", "lines": [{"text": "Short line here.", "view": ["title", "icon"][i % 2], "items": [["x"], ["star", "x"]][i % 2], "pause": .22} for i in range(8)]
         + [{"text": "Follow for more.", "view": "end", "items": [], "pause": .3}]}
long_line = " ".join(["word"] * 11)


def fake_ask(req):
    txt = req["contents"][0]["parts"][0]["text"]
    assert "It was rejected only for" in txt and "exactly 12 lines" in txt and "RESEARCH TARGETS" in txt
    ls = [{"text": long_line + (" but why?" if i == 3 else "."), "view": ["title", "icon"][i % 2],
           "items": [["a 1"], ["star", "a 1"]][i % 2], "pause": .22} for i in range(11)] + [{"text": "Follow for more about your mind.", "view": "end", "items": [], "pause": .3}]
    return json.dumps({"lines": ls})


topic = {"title": "T", "facts": ["1 fact"], "pillar": ""}
bad = E._validate(json.loads(json.dumps(short)), "lab", "short")
assert any("words (needs" in b for b in bad) and all(any(f in b for f in E.FIXABLE) for b in bad), bad
fixed = E._expand(short, "lab", "short", fake_ask, topic, bad, aim)
assert len(fixed["lines"]) == 12 and sum(len(l["text"].split()) for l in fixed["lines"]) >= 100

# the writer left every pause at 0.22: the rule sets them on the hook, the question and before the ending
s = json.loads(json.dumps(fixed))
E._validate(s, "lab", "short")
before = R.check(s, aim)
assert not before["pauses"]["met"] and not before["key_beats"]["met"]
n = E._tune_pauses(s, aim)
after = R.check(s, aim)
assert n > 0 and after["pauses"]["met"] and after["key_beats"]["met"], after
assert s["lines"][0]["pause"] == .7 and s["lines"][3]["pause"] >= .45, [l["pause"] for l in s["lines"]]
assert s["lines"][-1]["pause"] == .3, "the ending keeps its own pause"
print("test_writer_length: PASS")

"""Explainer research is actionable: the schema lets the writer set pauses, the targets are numbers from THIS channel's
licensed references only, the check tells a script that follows them from one that does not, and directions the
explainer format cannot use (delivery notes, fewer lines, a different music mood) are not given to it."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.learning import reference as R  # noqa: E402
from worker import explain as E  # noqa: E402

R.DATA = Path(tempfile.mkdtemp())
assert R.targets("lab") == {} and R.targets_text({}) == "", "no references: no targets, nothing claimed"

lib = R.load("lab")
for i, (pauses, dur) in enumerate([(7, 60), (9, 60), (5, 60)]):
    lib["videos"][f"cc{i}"] = {"id": f"cc{i}", "source": "cc", "duration_s": dur, "editing": {"hard_cuts": 2},
                               "narration": {"has_speech": True, "words_per_minute": 150, "pauses": {"count": pauses}},
                               "opening_hook": {"speech_starts_s": 1.0}, "music_and_sound": {"music_share": .3}}
lib["videos"]["own1"] = {"id": "own1", "source": "own", "duration_s": 60, "editing": {"hard_cuts": 20},
                         "narration": {"has_speech": True, "pauses": {"count": 40}}}
R.save("lab", lib)
R.save("tmrw", {"videos": {"x": {"id": "x", "source": "cc", "duration_s": 60, "editing": {}, "narration": {"has_speech": True, "pauses": {"count": 30}}}}})

t = R.targets("lab", "short")
assert t["refs"] == 3 and t["pauses_per_min"] == 7.0, t          # median of THIS channel's CC refs; our own video and tmrw ignored
txt = R.targets_text(t)
assert "7 deliberate pauses a minute" in txt and "\"pause\"" in txt and "first line is at most 14 words" in txt, txt

good = {"lines": [{"text": "You ignore your own eyes to fit in.", "pause": .7}] +
        [{"text": "one two three four five six seven eight nine ten eleven", "pause": p} for p in (.2, .45, .2, .4, .2, .7, .2, .4, .2, .45, .2)] +
        [{"text": "Follow for more.", "pause": .3}]}
flat = {"lines": [dict(l, pause=.22) for l in good["lines"]]}
cg, cf = R.check(good, t), R.check(flat, t)
assert cg["met"] == 4, cg
assert not cf["pauses"]["met"] and not cf["key_beats"]["met"] and cf["hook"]["met"], cf     # the old 0.22-everywhere script fails the research
long_hook = {"lines": [{"text": " ".join(["word"] * 20), "pause": .7}] + good["lines"][1:]}
assert not R.check(long_hook, t)["hook"]["met"]

d_ex = " ".join(R.directions("lab", writer="explain"))
d_all = " ".join(R.directions("lab"))
assert "'how' delivery note" not in d_ex and "RESEARCH TARGETS" in d_ex and "line a minute" not in d_ex, d_ex
assert "'how' delivery note" in d_all, "the other writers keep the directions they can use"
assert "fixed by its identity" in d_ex

sch = E._line_schema("lab")
assert "pause" in sch["properties"] and "pause" in sch["required"]
s = {"lines": [{"text": "a b c", "view": "title", "items": ["x"], "pause": .6}, {"text": "d e f", "view": "title", "items": ["y"], "pause": 3},
               {"text": "g h", "view": "title", "items": ["z"], "pause": "oops"}, {"text": "i", "view": "title", "items": ["w"]}]}
E._validate(s, "lab", "long")
assert [l["pause"] for l in s["lines"]] == [.6, 1.0, .22, .22], [l["pause"] for l in s["lines"]]
print("test_explain_targets: PASS")

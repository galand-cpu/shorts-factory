"""Reference library: findings stack, duplicates are never added twice, patterns need 4+ videos with views, history kept."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.learning import reference as R  # noqa: E402

R.DATA = Path(tempfile.mkdtemp())
b = "lab"
assert R.patterns(b)[0].startswith("0 reference videos"), "an empty library claims nothing"


def rec(i, views, wpm, changes):
    return {"id": f"v{i}", "file": f"v{i}.mp4", "views": views, "duration_s": 30 + i, "narration": {"words_per_minute": wpm},
            "editing": {"picture_changes_per_min": changes}, "captions": {"on_screen_text_share": .9}, "music_and_sound": {"music_share": .1},
            "visual": {"contrast": 40}}


lib = R.load(b)
for i, (v, w, c) in enumerate([(5000, 170, 30), (4000, 165, 28), (90, 120, 8), (60, 125, 10)]):
    lib["videos"][f"v{i}"] = rec(i, v, w, c)
R.save(b, lib)
ps = R.patterns(b)
assert any("speech pace" in p and "168" in p and "122" in p for p in ps), ps
assert all("not proof" in p for p in ps), "never claims cause"
assert "REFERENCE LIBRARY" in R.text(b) and "Never reuse" in R.text(b)

h = R.remember(b)
h = R.remember(b)
assert len(h) == 1, "one snapshot a day"
lib = R.load(b)
lib["history"][0]["date"] = "2026-12-01"
R.save(b, lib)
assert len(R.remember(b)) == 2, "earlier days are kept, never overwritten"
assert len(R.load(b)["videos"]) == 4, "nothing removed"

f = Path(tempfile.mkdtemp()) / "a.mp4"
f.write_bytes(b"same bytes")
g = f.with_name("renamed.mp4")
g.write_bytes(b"same bytes")
assert R.fingerprint(f) == R.fingerprint(g), "a renamed copy is the same video"

inbox = Path(tempfile.mkdtemp())
R.REFS = inbox
(inbox / b / "inbox").mkdir(parents=True)
(inbox / b / "inbox" / "x.mp4").write_bytes(b"x")
out = R.run_inbox(b)
assert "skipped" in out[0] and "permission" in out[0], "no permission note -> never analysed"
print("reference library ok")

"""Offline: Little Orbit's game screen picture is repaired from the crew's answer instead of throwing away the whole
script (2026-12-25: two runs failed on 'needs a valid pic, got None'). Nothing invented: no answer -> still refused."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orbit.pipeline.write import fix_pic  # noqa: E402

for pic, ans, want in [(None, "RED", "color:red"), ("shape:horseshoe", "STAR", "shape:star"), ("Colour:Red", None, "color:red"),
                       (None, "FOUR SHELLS", "count:4"), ("", "4", "count:4"), (None, "B", "letter:B"), (None, "HALF MOON", "moon:half"),
                       ("shape:circle", "RED", "shape:circle"), (None, "ROCKET", ""), ("letter:a", None, "letter:A"), (None, None, "")]:
    assert fix_pic(pic, ans) == want, (pic, ans, fix_pic(pic, ans), want)
src = (ROOT / "orbit" / "pipeline" / "write.py").read_text(encoding="utf-8")
assert "fix_pic(l.get('pic'), (nxt or {}).get('answer'))" in src and "raise Bad(f\"game question" in src
print("Little Orbit screen picture repair: all checks passed")

# 2026-12-25 second round: real colours a shadow or a rock can have, and speaker typos ('narrarr') no longer sink a script
assert fix_pic("color:black", "BLACK") == "color:black" and fix_pic(None, "GREY") == "color:gray" and fix_pic("colour:Brown", None) == "color:brown"
show = (ROOT / "orbit" / "engine" / "assets" / "show.js").read_text(encoding="utf-8")
assert all(f"{c}: '#" in show for c in ("black", "brown", "gray", "white"))      # the screen can draw every allowed colour
assert "difflib.get_close_matches(l['who']" in src and "unknown speaker" in src      # typo matched, nonsense still refused
import difflib  # noqa: E402
names = sorted({"zoomi", "kiko", "pip", "bolt", "hoot", "tumble", "crew", "narr", "narrator"})
assert difflib.get_close_matches("narrarr", names, n=1, cutoff=0.75) == ["narrator"]
assert difflib.get_close_matches("zoomy", names, n=1, cutoff=0.75) == ["zoomi"]
assert not difflib.get_close_matches("dragon", names, n=1, cutoff=0.75)
# long videos are made at 4 and 6 AM, before the Shorts of that run
from ci import run as R  # noqa: E402
assert R.LONG_HOUR == {"lab": [4, 6], "tmrw": [4, 6], "cpf": [4]}
body = (ROOT / "ci" / "run.py").read_text(encoding="utf-8")
pe = body[body.index("def produce_explain"):body.index("def make_long_if_due")]
assert pe.index("make_long_if_due(brand)") < pe.index("produce_shorts(brand)")
print("Little Orbit extra repairs + morning long videos: all checks passed")

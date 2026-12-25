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

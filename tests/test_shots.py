"""Shot-level research: only verified/measured observations become directions; each channel reads only its own files;
the check measures whether a finished script used them."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worker.learning import reference, shots  # noqa: E402

f = shots.features(shots.load("ntm")[0])
assert "charm" in f["terms_on_screen_verified"] and "regression" in f["terms_on_screen_verified"]
assert "kum" in f["terms_on_screen_unconfirmed"], "a misread word (not in the narration) must not count"
d = shots.directions("ntm")
assert any("NAME IT ON SCREEN" in x for x in d)
assert not any(x.startswith("SHOT LENGTH") for x in d), "NTM cuts disagree (FFmpeg vs model): no shot-length rule"
assert any("seen by the vision model only" in x for x in d)
assert any(x.startswith("SHOT LENGTH") for x in shots.directions("acorn"))
assert not any("Toyor" in x or "Baby" in x for x in shots.features(shots.load("acorn")[0])["terms_on_screen_verified"]), "opening titles are not a technique"
assert shots.directions("lab") == [] and shots.text("mot") == "", "no research borrowed from another channel"
assert "SHOT-LEVEL RESEARCH" in reference.text("ntm") and "SHOT-LEVEL RESEARCH" not in reference.text("lab")
assert "whole_video" not in shots.text("ntm") and "summary" not in shots.text("ntm").lower()

good = {"lines": [{"text": "This is called hostile attribution bias.", "items": ["hostile attribution bias"]},
                  {"text": "About 1 in 3 people do it.", "view": "stat", "items": ["1 in 3"]}]}
bad = {"lines": [{"text": "This is called hostile attribution bias.", "items": ["brain"]},
                 {"text": "About 1 in 3 people do it.", "view": "icon", "items": ["people"]}]}
assert shots.check("ntm", good) == {"named_terms": 1, "named_terms_on_screen": 1, "number_lines": 1, "numbers_on_screen": 1}
assert shots.check("ntm", bad)["named_terms_on_screen"] == 0 and shots.check("ntm", bad)["numbers_on_screen"] == 0
print("test_shots: PASS")

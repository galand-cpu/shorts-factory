"""Offline: Unstoppable Steps films follow the owner's 3 caption rules and the 7/10 editor (python tests/test_mot_captions.py)."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker import film, writer  # noqa: E402


def run():
    tmp = Path(tempfile.mkdtemp())
    writer.LOG = tmp / "story-log.json"
    writer.RESEARCH = tmp / "research"
    scene = min(film.SCENES)            # with an empty log the writer picks the first scene alphabetically
    keys = [k for k, _, _ in film.SCENES[scene][1]]
    old = {k: "He kept going." for k in keys}
    good = {k: "Most quit here." for k in keys}
    good[keys[0]], good[keys[-1]] = "You get one light.", "Who lit yours?"
    assert len(film.caption_rules({k: old[k] for k in keys}, film.SCENES[scene][1])) == 3      # the old describing style breaks all 3 rules
    assert film.caption_rules(good, film.SCENES[scene][1]) == []

    lesson = writer.LESSONS["mot"][0]["id"]
    (tmp / "research" / "mot").mkdir(parents=True)
    (tmp / "research" / "mot" / "queue.json").write_text(json.dumps([{"id": "Rabc", "date": "2026-12-23", "title": "The Quietest Season", "angle": "a", "hooks": ["Nobody claps for 4 AM."],
                                                                     "story": "s", "format": "f", "audience": "x", "lesson": lesson, "marks": {}, "sources": ["https://youtu.be/x"]}]))
    calls, prompts = [], []

    def ask(req):
        t = req["contents"][0]["parts"][0]["text"]
        prompts.append(t)
        if "toughest editor" in t:
            calls.append("editor")
            low = len(calls) < 3
            return json.dumps({**{k: 8 for k in film.MARKS}, "reply": 5 if low else 9, "fix": "end with a question"})
        n = len([p for p in prompts if "toughest editor" not in p])
        words = old if n == 1 else good
        return json.dumps({"lesson": lesson, "words": words, "title": "One light", "description": "d", "tags": ["a"]})

    ep = film.write(ask, tries=5)
    first = [p for p in prompts if "CAPTION RULES" in p][0]
    assert "rule 1" in prompts[1] or "rule 1" in " ".join(prompts), "rule breaks are sent back to the writer"
    assert "The Quietest Season" in first and "HOOK" in first and "REPLY" in first
    assert ep["words"] == {k: (v if v[-1] in ".?," else v + ".") for k, v in good.items()}
    assert min(ep["editor"].values()) >= 8 and set(ep["editor"]) == set(film.MARKS)     # the second draft had reply 5 -> rewritten
    assert ep["ingredients"]["brief"] == "Rabc" and ep["research"]["idea"] == "The Quietest Season"
    assert writer.MOT_GOOD[0] >= 7 and writer.MOT_OK[0] >= 7 and film.FILM_MIN >= 7
    print("Unstoppable Steps: 3 caption rules + 7/10 editors + researched idea: all checks passed")


def test_mot_captions():
    run()


if __name__ == "__main__":
    run()

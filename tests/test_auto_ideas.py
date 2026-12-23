"""Offline: the 7/10 idea editor approves only strong ideas tied to a checked fact, and the writer uses each once."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker import writer  # noqa: E402
from worker.trends import research  # noqa: E402


def idea(t):
    return {"title": t, "angle": "a", "why": "w", "audience": "x", "hooks": ["h1"], "story": "s", "format": "f", "date": research.today(),
            "evidence": [{"url": "https://www.youtube.com/watch?v=1"}], "signal": {"verified_views_in_cited_videos": 100, "cited_sources": ["youtube"]}}


def run():
    tmp = Path(tempfile.mkdtemp())
    research.DATA = tmp / "research"
    lesson = writer.LESSONS["mot"][0]["id"]
    ide = [idea("Strong and true"), idea("Weak hook"), idea("Strong but no fact")]

    def ask(req):
        return json.dumps({"ratings": [
            {"n": 1, "relevance": 8, "hook": 8, "original": 7, "evidence": 7, "fit": 9, "lesson": lesson, "why": "ok"},
            {"n": 2, "relevance": 9, "hook": 5, "original": 8, "evidence": 8, "fit": 8, "lesson": lesson, "why": "flat opening"},
            {"n": 3, "relevance": 9, "hook": 9, "original": 9, "evidence": 9, "fit": 9, "lesson": "made_up_fact", "why": "x"}]})
    research.rate("mot", {"name": "Unstoppable Steps", "niche": "motivation"}, ide, ask)
    assert [i["status"] for i in ide] == ["auto_approved", "rejected", "rejected"], [i.get("reason") for i in ide]
    assert "hook 5" in ide[1]["reason"] and "checked fact" in ide[2]["reason"]
    q = research.queue("mot", [i for i in ide if i["status"] == "auto_approved"])
    assert len(q) == 1 and research.queue("mot", [ide[0]]) == q          # no duplicates

    writer.RESEARCH = research.DATA
    br = writer.researched("mot", [])
    assert br and br["title"] == "Strong and true" and br["lesson"] == lesson
    assert "ONLY the checked fact" in writer.brief_text({"brief": br})
    assert writer.researched("mot", [{"brief": br["id"]}]) is None        # used once
    assert writer.researched("mot", [{"lesson": lesson}]) is None         # same fact taught in the last 3 videos -> wait
    p = writer.pick("mot", seed=1)
    assert p["brief"]["id"] == br["id"] and p["lesson"]["id"] == lesson
    print("auto ideas: 7/10 editor + checked fact + used once: all checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


def test_auto_ideas():
    run()


if __name__ == "__main__":
    run()

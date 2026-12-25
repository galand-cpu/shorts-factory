"""Offline: the learner finds each model account's breakout Reels (vs that account's own median), measures how they
differ from its ordinary Reels, asks the AI why (labelled an estimate), and hands the lessons to the writers.
Research-only pages (Mind Lab, Tomorrow Explained, Little Orbit) read through NTM's keys and skip music/candidates."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker.trends import engine, learn, pages, sources  # noqa: E402


def reel(c, plays, cap, likes=None, com=5, posted="2026-12-20T15:00:00+0000"):
    return {"id": f"{c}{plays}", "creator": c, "plays": plays, "likes": likes if likes is not None else plays // 50, "comments": com,
            "posted": posted, "caption": cap, "url": f"https://instagram.com/reel/{c}{plays}"}


REELS = ([reel("big", v, "Ordinary update about our week") for v in (100_000, 110_000, 90_000, 105_000, 95_000)] +
         [reel("big", 400_000, "Why do we freeze when someone calls our name?", com=900), reel("big", 350_000, "What if you stopped waiting?", com=700)] +
         [reel("small", v, "a quiet film") for v in (2_000, 2_200, 1_900, 2_100, 2_000)] + [reel("small", 9_000, "Why does one light matter?", com=80)])


def breakouts_are_relative():
    wins, typ = learn.split(REELS, ["big", "small"])
    assert [w["creator"] for w in wins] == ["small", "big", "big"], [(w["creator"], w["ratio"]) for w in wins]   # 4.4x beats ~3.7x though 9k < 400k
    assert 4.3 < wins[0]["ratio"] < 4.5 and all(t["ratio"] < 1.5 for t in typ)
    f = learn.measured(wins, typ)
    assert any("100% of breakouts open with a question vs 0%" in x for x in f), f
    assert any("engagement per view" in x for x in f)
    print("  breakouts ranked by views vs the account's own median (fair for small and big pages); differences measured")


def why_is_labelled_and_fed_to_writers():
    learn.DATA = Path(tempfile.mkdtemp())
    seen = {}

    def ask(req):
        seen["t"] = req["contents"][0]["parts"][0]["text"]
        return json.dumps({"lessons": [{"what": "Open on a question the viewer has asked themselves", "why": "curiosity gap", "apply": "start with an everyday puzzle", "kind": "hook"}]})
    out = learn.learn("ntm", REELS, ["big", "small"], {"niche": "psychology", "sub_niche": "x"}, ask)
    assert "never claim anything about visuals" in seen["t"] and "Never copy" in seen["t"]
    assert out["why"][0]["label"].startswith("AI ESTIMATE") and 4.3 < out["breakouts"][0]["ratio"] < 4.5
    t = learn.lessons_text("ntm")
    assert "WHAT IS WORKING" in t and "curiosity gap" in t and "never copy" in t and "measured:" in t
    assert learn.lessons_text("mot") == ""          # nothing learned -> nothing added
    print("  'why' is an AI estimate from captions + numbers only; lessons reach the writers' prompts")


def research_only_pages():
    env = {"IG_USER_ID": "1", "IG_USER_ID_MOT": "2"}
    P = pages.pages(env)
    assert {"lab", "tmrw", "orbit"} <= set(P) and P["orbit"]["watch_only"] and P["orbit"]["keys_from"] == "ntm"
    assert "pocoyo" in P["orbit"]["seed_competitors"] and "alanbecker" in P["ntm"]["seed_competitors"] and "__blueflames" in P["mot"]["seed_competitors"]
    assert "lab" not in pages.pages({"IG_USER_ID_MOT": "2"})          # no NTM keys -> no research-only pages
    calls = []
    engine.DATA = Path(tempfile.mkdtemp())
    learn.DATA = engine.DATA
    orig = (sources.licensed, sources.discover)
    sources.licensed = lambda *a, **k: calls.append("music") or []
    sources.discover = lambda b, u, *a, **k: calls.append(("bd", b, u)) or {"username": u, "followers": 1, "media": [
        {"id": f"{u}{i}", "media_type": "VIDEO", "view_count": v, "like_count": v // 40, "comments_count": 3, "caption": ("Why " if v > 5000 else "") + "song", "timestamp": "2026-12-20T15:00:00+0000"}
        for i, v in enumerate((1000, 1100, 900, 1050, 950, 8000))]}
    try:
        L = engine.research("orbit", P["orbit"], ask=None)
    finally:
        sources.licensed, sources.discover = orig
    assert "music" not in calls and [c[2] for c in calls] == ["pocoyo", "cocomelon", "numberblocks"]
    assert sources.KEYS_FROM["orbit"] == "ntm" and L["learned"]["breakouts"] and L["learned"]["breakouts"][0]["ratio"] >= 7
    rep = (engine.DATA / "orbit" / "reports").glob("*.md").__next__().read_text(encoding="utf-8")
    assert "What is working for the pages we learn from" in rep
    print("  research-only pages (lab, tmrw, orbit) learn through NTM's keys, no music lookups, report shows the lessons")


if __name__ == "__main__":
    breakouts_are_relative()
    why_is_labelled_and_fed_to_writers()
    research_only_pages()
    print("learner (breakouts, measured differences, AI why, writers, research-only pages): all checks passed")

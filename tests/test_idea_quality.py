"""Offline: the idea writer gets the editor's own rules per channel, a pre-screen catches hard-rule breaks, rejections are
remembered and taught back, a 2nd round learns from round 1, the 7/10 bar never moves, and an AI timeout falls back to free
editors (or waits) - an idea is never approved without the editor."""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker import council, explain  # noqa: E402
from worker.trends import research as R  # noqa: E402

R.RETRY_PAUSE = 0
PROF = {"ntm": {"name": "Notice the Mind", "niche": "psychology", "sub_niche": "everyday psychology"},
        "mot": {"name": "Unstoppable Steps", "niche": "motivation", "sub_niche": "wordless films"},
        "cpf": {"name": "CanPolymer", "niche": "plastics", "sub_niche": "PP/PE resin and FIBC buyers"}}
EV = [{"id": "E1", "source": "youtube", "title": "How to read a resin COA", "url": "https://youtu.be/1", "date": "2026-12-20", "metrics": {"viewCount": 5000}},
      {"id": "E2", "source": "youtube", "title": "Motivation vs Discipline vs Obsession", "url": "https://youtu.be/2", "date": "2026-12-01", "metrics": {"viewCount": 56_000_000}},
      {"id": "E3", "source": "stackexchange", "title": "Why do I replay conversations at night?", "url": "https://x/3", "date": "2026-12-22", "metrics": {}}]
MARKS = ("relevance", "hook", "original", "evidence", "fit")


def fresh_data():
    R.DATA = Path(tempfile.mkdtemp()) / "research"
    R.published = lambda page: []
    council.openrouter = lambda m, t, timeout=180: (_ for _ in ()).throw(LookupError("no OpenRouter key (offline test)"))


def lesson(page, n=0):
    return R.lessons_of(page)[n]["id"]


def idea(title, page, **k):
    return {"title": title, "angle": "an angle", "why": "E1 has views", "audience": "a", "hooks": ["h1", "h2"], "story": "one person and one object",
            "format": "f", "evidence": ["E1"], "lesson": lesson(page), "people": 1, "question": "What is it?", **k}


def rating(n, lesson_id, low=None, val=8):
    r = {"n": n, **{k: val for k in MARKS}, "lesson": lesson_id, "why": "ok", "fix": ""}
    if low:
        r.update({low[0]: low[1]}, why=f"{low[0]} weak", fix=f"make the {low[0]} stronger")
    return r


def rules_reach_the_writer():
    for page, must in (("mot", "ONE person on screen"), ("ntm", "Teach ONLY one psychology fact"), ("cpf", "NO fictional business stories")):
        fresh_data()
        seen = {}

        def ask(req):
            seen["t"] = req["contents"][0]["parts"][0]["text"]
            return json.dumps({"ideas": []})
        R.ideas(page, PROF[page], EV, ask)
        t = seen["t"]
        assert must in t and "THE EDITOR'S RULES" in t, page
        assert lesson(page) in t and "CHECKED FACTS" in t, page           # the writer sees the checked facts
        assert "10 to 15" in t and "WHAT FAILED BEFORE" in t, page
    print("  rules + checked facts reach the writer for ntm, mot, cpf")


def prescreen_per_channel():
    fresh_data()
    mot = [idea("A quiet lantern", "mot"), idea("The Race of the Mind", "mot", people=3),
           idea("Rival runners", "mot", story="two stick figures race up a hill")]
    keep = R.prescreen("mot", mot, EV)
    assert [i["title"] for i in keep] == ["A quiet lantern"] and all(i["reason"] == "breaks the one-person format" for i in mot[1:])
    cpf = [idea("What does melt flow index mean?", "cpf", question="What does melt flow index mean?"),
           idea("The Liner Drop Disaster", "cpf", question="Liner drop"),
           idea("How to read a resin COA", "cpf", question="How do I read a COA?")]      # same as a 5,000-view video? no: popular = 100k+
    keep = R.prescreen("cpf", cpf, EV)
    assert [i["title"] for i in keep] == ["What does melt flow index mean?", "How to read a resin COA"], [i.get("reason") for i in cpf]
    assert cpf[1]["reason"].startswith("a fictional story")
    ntm = [idea("Replaying conversations at night", "ntm"), idea("The Chameleon Friend", "ntm", lesson="made-up-fact"),
           idea("Motivation vs Discipline vs Obsession", "ntm")]
    keep = R.prescreen("ntm", ntm, EV)
    assert [i["title"] for i in keep] == ["Replaying conversations at night"]
    assert "no checked fact" in ntm[1]["reason"] and ntm[2]["reason"] == "too close to an existing popular video"
    print("  pre-screen: one-person rule (mot), no fiction + real question (cpf), checked fact only (ntm), no copies of hits")


def threshold_is_7():
    fresh_data()
    ide = [{**idea(t, "ntm"), "signal": {"verified_views_in_cited_videos": 1, "cited_sources": ["youtube"]}} for t in ("All sevens", "One six", "Nines no fact")]
    L = lesson("ntm")

    def ask(req):
        return json.dumps({"ratings": [rating(1, L, val=7), rating(2, L, ("original", 6), 9), rating(3, "none", val=9)]})
    R.rate("ntm", PROF["ntm"], ide, ask)
    assert [i["status"] for i in ide] == ["auto_approved", "rejected", "rejected"], [i.get("reason") for i in ide]
    assert R.IDEA_MIN == 7 and ide[1]["reason"] == "below 7: original 6" and ide[1]["fix"] == "make the original stronger"
    print("  7/10 bar: all-7 passes, any 6 fails, no checked fact fails")


def rejection_learning():
    fresh_data()
    bad = {**idea("The Chameleon Friend", "ntm"), "status": "rejected", "stage": "editor", "date": R.today(), "reason": "below 7: original 6",
           "failed": ["original"], "fix": "find a new everyday moment", "marks": {"original": 6}}
    R.remember_rejections("ntm", [bad])
    rec = R.rejections("ntm")[0]
    assert rec["title"] == "The Chameleon Friend" and rec["marks"] == {"original": 6} and rec["why"] == "below 7: original 6"
    assert rec["change"] == "find a new everyday moment" and rec["avoid"] == [R.AVOID["original"]]
    taught = R.lessons_learned("ntm")
    assert "The Chameleon Friend" in taught and "failed 1x" in taught
    again = [idea("The Chameleon Friend!", "ntm")]
    assert R.prescreen("ntm", again, EV) == [] and again[0]["reason"] == "already rejected before"
    print("  rejection memory: idea, marks, why, what to change, how to avoid; taught back; never re-proposed")


def second_round_learns():
    fresh_data()
    L, prompts = lesson("cpf"), []

    def ask(req):
        t = req["contents"][0]["parts"][0]["text"]
        if "Rate these researched ideas" in t:
            n = t.count("\n1. ") and len([x for x in t.split("IDEAS\n")[1].split("\n\nCHECKED")[0].splitlines() if x.strip()])
            return json.dumps({"ratings": [rating(k, L, None if "Good" in t else ("hook", 5)) for k in range(1, n + 1)]})
        prompts.append(t)
        if len(prompts) == 1:
            return json.dumps({"ideas": [idea("Flat question one", "cpf", question="Why is resin flat?"), idea("The Ghost Resin Mystery", "cpf", question="Ghost?")]})
        return json.dumps({"ideas": [idea("Good: what a COA must show", "cpf", question="What must a COA show?")]})
    log = []
    allx = R.rounds("cpf", PROF["cpf"], EV, ask, log)
    assert len(prompts) == 2 and "ROUND 1 WAS REJECTED" in prompts[1] and "Flat question one" in prompts[1] and "fictional story" in prompts[1]
    st = {i["title"]: i["status"] for i in allx}
    assert st == {"Flat question one": "rejected", "The Ghost Resin Mystery": "rejected", "Good: what a COA must show": "auto_approved"}, st
    q = json.loads((R.DATA / "cpf" / "queue.json").read_text(encoding="utf-8"))
    assert [x["title"] for x in q] == ["Good: what a COA must show"] and q[0]["question"] == "What must a COA show?"
    assert len(R.rejections("cpf")) == 2 and any("round 2" in x for x in log)
    explain._log = lambda: []
    root = R.DATA.parent / "repo"
    explain.ROOT = root
    (root / "data" / "research" / "cpf").mkdir(parents=True)
    (root / "data" / "research" / "cpf" / "queue.json").write_text(json.dumps(q), encoding="utf-8")
    (root / "brand" / "story").mkdir(parents=True)
    (root / "brand" / "story" / "lessons.json").write_text((ROOT / "brand/story/lessons.json").read_text(encoding="utf-8"), encoding="utf-8")
    t = explain.pick_topic("cpf", "short")
    assert t["researched"] and t["title"] == "What must a COA show?" and t["facts"][0] == R.lessons_of("cpf")[0]["fact"]
    print("  round 2 writes from round 1's rejections; approved CanPolymer idea becomes the next explainer with its checked fact")


def timeout_falls_back():
    fresh_data()
    L = lesson("mot")
    text_schema = {"type": "OBJECT"}

    def dead(req):
        raise TimeoutError("The read operation timed out")
    council.openrouter = lambda m, t, timeout=180: json.dumps({"ratings": [rating(1, L)]})
    log = []
    out = council.judge("rate", text_schema, dead, log)
    assert json.loads(out)["ratings"][0]["lesson"] == L and "Gemini editor failed" in log[0] and "chairman failed" in log[-1]
    # chairman down: the strictest mark of the editors wins (never rounds up)
    calls = {"n": 0}

    def gemini_then_dead(req):
        calls["n"] += 1
        if calls["n"] > 1:
            raise TimeoutError("chair timed out")
        return json.dumps({"ratings": [rating(1, L, val=9)]})
    council.openrouter = lambda m, t, timeout=180: json.dumps({"ratings": [rating(1, L, ("hook", 6), 9)]})
    out = json.loads(council.judge("rate", text_schema, gemini_then_dead, [], merge=R._min_merge))
    assert out["ratings"][0]["hook"] == 6 and out["ratings"][0]["fit"] == 9
    # every free AI down: nothing approved, nothing lost - the ideas wait and are scored on the next run
    fresh_data()
    ide = [{**idea("Lantern in the rain", "mot"), "date": R.today(), "status": "proposed", "signal": {"verified_views_in_cited_videos": 1, "cited_sources": ["youtube"]}}]
    R.rate("mot", PROF["mot"], ide, dead)
    assert ide[0]["status"] == "waiting_for_editor" and "marks" not in ide[0]
    y = (date.today() - timedelta(days=1)).isoformat()
    R._save(R.DATA / "mot" / "ideas" / f"{y}.json", ide)
    p = R.pending("mot")
    assert [i["title"] for i in p] == ["Lantern in the rain"] and p[0]["status"] == "proposed"
    assert R.pending("mot") == []            # carried once, never twice
    print("  timeout: free seats judge when Gemini fails; strictest mark when the chairman fails; all down -> ideas wait, never approved")


if __name__ == "__main__":
    for t in (rules_reach_the_writer, prescreen_per_channel, threshold_is_7, rejection_learning, second_round_learns, timeout_falls_back):
        t()
    print("idea quality (rules, pre-screen, rejection learning, 2 rounds, 7/10, AI fallback): all checks passed")

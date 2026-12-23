"""Offline checks for the niche research, the free-host gate and the key check (python tests/test_research.py)."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker.trends import health, net, research  # noqa: E402


class FakeYT:
    """Stands in for the YouTube Data API client: same call shapes, fixed public numbers."""
    def __init__(self):
        self.calls = []

    def _ret(self, x):
        class R:
            def execute(s):
                return x
        return R()

    def search(self):
        y = self
        class S:
            def list(s, **k):
                y.calls.append("search")
                return y._ret({"items": [{"id": {"videoId": "v1"}}, {"id": {"videoId": "v2"}}]})
        return S()

    def videos(self):
        y = self
        class V:
            def list(s, **k):
                y.calls.append("videos")
                return y._ret({"items": [
                    {"id": "v1", "snippet": {"title": "Why you quit at day 3", "publishedAt": "2026-12-20T00:00:00Z", "channelTitle": "GritLab", "channelId": "C1"},
                     "statistics": {"viewCount": "2100000", "likeCount": "90000", "commentCount": "1200"}, "contentDetails": {"duration": "PT41S"}},
                    {"id": "v2", "snippet": {"title": "The 1% habit nobody keeps", "publishedAt": "2026-12-18T00:00:00Z", "channelTitle": "StepUp", "channelId": "C2"},
                     "statistics": {"viewCount": "800000"}, "contentDetails": {"duration": "PT58S"}}]})
        return V()

    def commentThreads(self):
        y = self
        class C:
            def list(s, **k):
                y.calls.append("comments")
                return y._ret({"items": [{"snippet": {"topLevelComment": {"snippet": {"textDisplay": "Great. But how do I keep going when nobody notices my progress?"}}}}]})
        return C()

    def channels(self):
        y = self
        class Ch:
            def list(s, **k):
                y.calls.append("channels")
                return y._ret({"items": [{"id": "C1", "statistics": {"subscriberCount": "500000", "viewCount": "90000000", "videoCount": "300"}}]})
        return Ch()


def fake_get(calls):
    def get(url, timeout=40, raw=False):
        net.check(url)                       # the real gate still runs
        calls.append(url)
        h = net.host(url)
        if h == "wikimedia.org":
            return {"items": [{"views": 100}] * 21 + [{"views": 300}] * 7}
        if h == "api.stackexchange.com":
            return {"items": [{"title": "Does willpower run out?", "link": "https://psychology.stackexchange.com/q/1", "creation_date": 1766000000, "view_count": 5400, "score": 31, "answer_count": 4}]}
        if h in ("news.google.com", "trends.google.com"):
            return b"""<rss><channel><item><title>Study: habits form in 66 days on average</title><link>https://example.org/a</link><pubDate>Mon, 21 Dec 2026 10:00:00 GMT</pubDate></item>
                       <item><title>discipline trend</title><link>https://example.org/t</link><pubDate>Mon, 21 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
        if h == "graph.facebook.com":
            return {"data": {"is_valid": True, "expires_at": 0, "data_access_expires_at": 1767000000, "scopes": ["instagram_basic", "pages_read_engagement"]}}
        raise AssertionError(url)
    return get


def run():
    tmp = Path(tempfile.mkdtemp())
    research.DATA = tmp / "research"
    research.TRENDS = tmp / "repo" / "data" / "trends"
    (tmp / "repo" / "topics").mkdir(parents=True)
    (tmp / "repo" / "topics" / "story-log.json").write_text(json.dumps([{"brand": "mot", "title": "The 1% habit nobody keeps"}]))
    health.DATA = tmp / "trends"
    calls = []
    net.get = fake_get(calls)
    research.net.get = net.get
    prof = {"name": "Unstoppable Steps", "niche": "motivation", "sub_niche": "discipline", "relevance": ["discipline", "habit"],
            "research": {"youtube": ["discipline motivation"], "stackexchange": ["psychology"], "wikipedia": ["Habit"], "news": ["habits study"]}}
    seen = {}

    def fake_ask(req):
        seen["prompt"] = req["contents"][0]["parts"][0]["text"]
        return json.dumps({"ideas": [
            {"title": "Day 3 is where most people quit", "angle": "a", "why": "E1 has 2.1M views in 3 days", "audience": "beginners", "hooks": ["h1", "h2"], "story": "s", "format": "f", "evidence": ["E1", "E4"]},
            {"title": "Made-up trend", "angle": "a", "why": "w", "audience": "x", "hooks": ["h"], "story": "s", "format": "f", "evidence": ["E99"]},
            {"title": "The 1% habit nobody keeps", "angle": "a", "why": "w", "audience": "x", "hooks": ["h"], "story": "s", "format": "f", "evidence": ["E2"]},
            {"title": "Day 3 is where most people quit (again)", "angle": "a", "why": "w", "audience": "x", "hooks": ["h"], "story": "s", "format": "f", "evidence": ["E1"]}]})

    yt = FakeYT()
    R = research.run("mot", prof, fake_ask, yt=yt)
    # 1. evidence carries source, link, date and only the numbers the source published
    v = R["top_videos"][0]
    assert v["metrics"]["viewCount"] == 2100000 and v["url"].endswith("v1") and v["date"] == "2026-12-20" and v["seconds"] == 41
    assert "likeCount" not in R["top_videos"][1]["metrics"]          # a number the source did not give is never filled in
    assert any("nobody notices" in q for q in R["questions"]) and any("willpower" in q for q in R["questions"])
    wiki = R["interest"][0]
    assert wiki["metrics"]["views_last_7_days"] == 2100 and wiki["computed"]["trend_ratio"] == 3.0
    # 2. ideas: uncited / invented-evidence ideas dropped, published repeats dropped, near-duplicates dropped
    titles = [i["title"] for i in R["ideas"]]
    assert titles == ["Day 3 is where most people quit"], titles
    i = R["ideas"][0]
    assert i["status"] in ("auto_approved", "rejected") and i["evidence"][0]["url"].endswith("v1") and i["signal"]["verified_views_in_cited_videos"] == 2100000
    assert "ESTIMATE" in i["signal"]["label"]
    assert "The 1% habit nobody keeps" in seen["prompt"]               # the writer is told what was already published
    # 3. history: creators tracked over time, emerging terms wait for enough days
    cr = json.loads((research.DATA / "mot" / "creators.json").read_text())
    assert cr["C1"]["history"][0]["subscribers"] == 500000
    assert R["topics"]["emerging_terms"] == []
    # 4. YouTube quota cap respected
    research._units(research.YT_UNITS_PER_DAY)
    try:
        research.youtube(yt, "x")
        raise AssertionError("cap ignored")
    except research.Skip:
        pass
    # 5. $0 gate: anything that is not a free official host is refused before sending
    for bad in ("https://api.apify.com/v2/acts", "https://serpapi.com/search", "https://api.openai.com/v1"):
        try:
            net.check(bad)
            raise AssertionError(bad)
        except net.Blocked:
            pass
    assert all(net.host(c) in net.FREE_HOSTS for c in calls)
    # 6. key check: a missing permission and an expiring data access are reported, never assumed fine
    import os
    os.environ["FB_PAGE_TOKEN_MOT"], os.environ["IG_USER_ID_MOT"] = "x", ""
    m = health.meta("mot")
    assert any("instagram_manage_insights" in p for p in m["problems"]) and any("instagram_content_publish" in p for p in m["problems"])
    assert any("data access expires" in p for p in m["problems"])
    os.environ["FB_PAGE_TOKEN_MOT"] = ""
    assert "missing" in health.meta("mot")["page_key"]
    print("niche research + $0 gate + key check: all checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


def test_research():
    run()


if __name__ == "__main__":
    run()

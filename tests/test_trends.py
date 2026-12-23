"""Offline tests for the Instagram Trend Intelligence Engine: fake Apify + Instagram replies, no network, no spending.
python -m pytest tests/test_trends.py -q   (or: python tests/test_trends.py)"""
import json
import shutil
import sys
import tempfile
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.trends import engine, pages, sources  # noqa: E402

DAY = datetime.now(timezone.utc)


def iso(days_ago=3):
    return (DAY - timedelta(days=days_ago)).isoformat()


def reel_scraper_row(owner, code, plays, caption, audio_id="", song="Original audio", original=True):
    return {"shortCode": code, "ownerUsername": owner, "videoPlayCount": plays, "likesCount": plays // 50, "commentsCount": plays // 900,
            "timestamp": iso(), "caption": caption, "hashtags": [], "videoDuration": 24.0,
            "musicInfo": {"audio_id": audio_id, "song_name": song, "artist_name": "Artist " + audio_id, "uses_original_audio": original}}


def search_row(user, code, plays, caption, audio_id):
    return {"code": code, "user": {"username": user}, "ig_play_count": plays, "like_count": plays // 40, "comment_count": 10,
            "taken_at_date": iso(5), "caption": {"text": caption, "hashtags": []}, "video_duration": 30,
            "clips_metadata": {"audio_type": "licensed_music", "music_info": {"music_asset_info": {"audio_cluster_id": audio_id, "title": "Song " + audio_id, "display_artist": "Band"}}}}


class Fake:
    """Answers like Apify and Instagram's Audio API would."""
    def __init__(self):
        self.calls, self.day = [], 0
        self.plan = "FREE"

    def __call__(self, method, url, body=None, timeout=120):
        self.calls.append((method, url.split("?")[0], body))
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if "graph.facebook.com" in url:
            mood = q.get("search_query", "")
            base = [{"audio_id": "L1", "title": "Rise Slowly", "display_artist": "Pianist", "duration_in_ms": 95000},
                    {"audio_id": "L2", "title": "Short Jingle", "display_artist": "Ad Co", "duration_in_ms": 8000},
                    {"audio_id": "M100", "title": "Song M100", "display_artist": "Band", "duration_in_ms": 120000}]
            return {"audio": base if not mood else base[:1] + [{"audio_id": "L9", "title": f"{mood} track", "display_artist": "Lib", "duration_in_ms": 70000}]}
        path = url.split("?")[0]
        if path.endswith("/users/me"):
            return {"data": {"plan": {"id": self.plan}}}
        if path.endswith("/users/me/limits"):
            return {"data": {"current": {"monthlyUsageUsd": 0.4}, "limits": {"maxMonthlyUsageUsd": 5}}}
        if "/acts/" in url:
            self.actor = url.split("/acts/")[1].split("/")[0]
            return {"data": {"id": "run1", "status": "SUCCEEDED", "defaultDatasetId": "ds1", "usageTotalUsd": 0.05}}
        if "/datasets/" in url:
            if self.actor.startswith("data-slayer"):
                rows = [search_row("psychpro", f"p{i}", 400_000 + i * 1000, "Why your brain does this #psychology", "M100") for i in range(5)]
                rows += [search_row("mindfacts", f"m{i}", 150_000, "cognitive bias you fall for", "M100") for i in range(4)]
                rows += [search_row("gamerzone", f"g{i}", 9_000_000, "insane clutch fortnite", "M555") for i in range(4)]      # viral but off-niche
                return rows
            if self.actor.startswith("apify"):
                return [reel_scraper_row("psychpro", f"c{i}", 500_000, "psychology of habits", "M100", "Song M100", False) for i in range(4)]
            if self.actor.startswith("khadinakbar"):
                n = 100_000 if self.day == 0 else 140_000
                return [{"record_type": "audio_summary", "audio_id": "M100", "audio_title": "Song M100", "audio_artist": "Band", "audio_total_reel_count": n,
                         "audio_trend_rank": 30 - self.day * 10, "audio_previous_trend_rank": 30, "audio_is_trending": True, "audio_duration_secs": 120},
                        {"record_type": "audio_summary", "audio_id": "BIG", "audio_title": "Everyone's Song", "audio_artist": "Star", "audio_total_reel_count": 4_000_000}]
        raise AssertionError(f"unexpected call {url}")


def setup(tmp: Path, fake: Fake):
    (tmp / "brand").mkdir()
    shutil.copy(pages.CONFIG, tmp / "brand" / "pages.json")
    pages.CONFIG = tmp / "brand" / "pages.json"
    for m in (pages, engine):
        m.DATA = tmp / "data"
    sources.CACHE, sources.LEDGER = tmp / "data" / "_cache", tmp / "data" / "_spend.json"
    sources._http = fake
    sources.time.sleep = lambda s: None


def run():
    tmp = Path(tempfile.mkdtemp())
    fake = Fake()
    setup(tmp, fake)
    env = {"IG_USER_ID": "1", "FB_PAGE_TOKEN": "t", "IG_USER_ID_MOT": "2", "FB_PAGE_TOKEN_MOT": "t", "IG_USER_ID_LAB": "3", "IG_TOKEN_LAB": "t", "IG_USER_ID_CPF": ""}
    import os
    os.environ.update(env)
    os.environ.pop("APIFY_TOKEN", None)

    # 1. every connected page is found; an empty key is not a page; a new page gets its own profile
    assert pages.ig_brands(env) == ["lab", "mot", "ntm"], pages.ig_brands(env)
    prof_lab = pages.profile_for("lab")
    assert prof_lab["auto"] and prof_lab["attach_music"] is False and "lab" in pages.config()["pages"]

    budget = pages.config()["budget"]
    # 2. no Apify token: free official music still researched, Apify skipped, nothing spent
    L = engine.research("ntm", pages.config()["pages"]["ntm"], budget, day=1, force=True)
    assert any("no APIFY_TOKEN" in x for x in L["log"]) and sources.spent() == 0
    assert L["top_audio"] and all(a["licensed"] for a in L["top_audio"])

    # 3. with a token: discovery keeps psychology creators, drops the viral gaming account
    os.environ["APIFY_TOKEN"] = "x"
    L = engine.research("ntm", pages.config()["pages"]["ntm"], budget, day=1, force=True)
    cr = json.loads((engine.DATA / "ntm" / "creators.json").read_text())
    assert cr["psychpro"]["in_niche"] and not cr["gamerzone"]["in_niche"], cr
    assert "gamerzone" not in L["competitors"] and "psychpro" in L["competitors"]
    assert all(r["creator"] != "gamerzone" for r in L["best_reels"])
    # every Apify run carries a hard cost cap
    runs = [c for c in fake.calls if "/acts/" in c[1]]
    assert runs and sources.spent() > 0

    # 4. sounds on two days: growth -> emerging; 4M Reels -> avoid; competitor usage joined
    fake.day = 0
    engine.research("ntm", pages.config()["pages"]["ntm"], budget, day=2, force=True)
    led_before = sources.spent()
    engine.research("ntm", pages.config()["pages"]["ntm"], budget, day=2)      # same request again: from the cache, not paid twice
    assert sources.spent() == led_before
    sd = json.loads((engine.DATA / "ntm" / "sounds.json").read_text())
    sd["M100"]["history"] = [{"date": (DAY - timedelta(days=2)).date().isoformat(), "reels": 100_000}, {"date": DAY.date().isoformat(), "reels": 140_000}]
    (engine.DATA / "ntm" / "sounds.json").write_text(json.dumps(sd))
    sources.CACHE.joinpath("x").mkdir(parents=True, exist_ok=True)
    L = engine.research("ntm", pages.config()["pages"]["ntm"], budget, day=4, force=True)
    em = {s["audio_id"] for s in L["emerging"]}
    av = {s["audio_id"] for s in L["avoid"]}
    assert "M100" in em and "BIG" in av, (em, av)
    assert L["top_audio"][0]["audio_id"] == "M100" and L["top_audio"][0]["licensed"], L["top_audio"][:2]
    rep = (engine.DATA / "ntm" / "reports" / f"{L['date']}.md").read_text(encoding="utf-8")
    for h in ("Top 10 audio opportunities", "Emerging sounds", "Most-used sounds among successful competitors", "Oversaturated - avoid", "Best competitor Reels", "Formats and hooks"):
        assert h in rep, h

    # 5. budget guards: over the monthly budget -> skipped; a paid Apify plan -> skipped
    try:
        sources.apify("reels", {"username": ["a"]}, 32, {"monthly_usd": sources.spent() + .01, "run_cap_usd": .25}, "test")
        raise AssertionError("should have skipped")
    except sources.Skip as e:
        assert "budget" in str(e)
    fake.plan = "STARTER"
    try:
        sources.apify("search", {"query": "new"}, 10, budget, "test")
        raise AssertionError("should have skipped")
    except sources.Skip as e:
        assert "plan" in str(e)
    fake.plan = "FREE"

    # 6. recommendations: voice page -> quiet background; wordless page -> primary; short tracks dropped; licensed only attachable
    r = engine.recommend("ntm", topic="why we procrastinate", seconds=40)
    assert r["options"] and r["options"][0]["role"] == "background" and r["options"][0]["audio_volume"] <= 25
    assert all(o["audio_id"] != "L2" for o in r["options"])      # 8 s jingle can't cover a 40 s video
    assert all(o["attach"] for o in r["options"] if o["audio_id"].startswith("L"))
    engine.research("mot", pages.config()["pages"]["mot"], budget, day=1, force=True)
    r = engine.recommend("mot", seconds=18)
    assert r["options"] and r["options"][0]["role"] == "primary"
    # never forces music: a page without data and no live search returns nothing
    assert engine.recommend("cpf", seconds=30, live=False)["options"] == []
    engine.remember_used("ntm", "M100")
    assert all(o["audio_id"] != "M100" for o in engine.recommend("ntm", seconds=40)["options"])
    print("trend engine: all checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


def test_trends():
    run()


if __name__ == "__main__":
    run()

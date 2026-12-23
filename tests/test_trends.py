"""Offline tests for the Instagram Trend Intelligence Engine ($0): fake Graph API + fake Gemini, no network.
python tests/test_trends.py"""
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.trends import engine, pages, sources  # noqa: E402


def D(n=0):
    return (date.today() - timedelta(days=n)).isoformat()


def media(owner, i, views, caption):
    return {"id": f"{owner}{i}", "caption": caption, "media_type": "VIDEO", "media_product_type": "REELS", "permalink": f"https://www.instagram.com/reel/{owner}{i}/",
            "timestamp": D(3) + "T10:00:00+0000", "like_count": views // 40, "comments_count": views // 900, "view_count": views}


ACCOUNTS = {
    "moonshotmotion": [media("moonshotmotion", i, 300_000 + i * 20_000, "Discipline beats motivation #motivation #stickman") for i in range(8)],
    "calmsteps": [media("calmsteps", i, 120_000 + i * 5_000, "Small steps every day. Consistency is a habit #mindset") for i in range(7)],
    "onehit": [media("onehit", 0, 9_000_000, "motivation")] + [media("onehit", i, 2_000, "motivation day") for i in range(1, 6)],
    "gamerzone": [media("gamerzone", i, 5_000_000, "insane clutch fortnite") for i in range(8)],
}


class Fake:
    def __init__(self):
        self.bd_allowed, self.calls = False, []

    def __call__(self, url, timeout=40):
        self.calls.append(url.split("?")[0])
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if "/ig_audio" in url:
            mood = q.get("search_query", "")
            if "Golden Hour" in mood:
                return {"audio": [{"audio_id": "L77", "title": "Golden Hour", "display_artist": "JVKE", "duration_in_ms": 180000}]}
            base = [{"audio_id": "L1", "title": "Rise Slowly", "display_artist": "Pianist", "duration_in_ms": 95000},
                    {"audio_id": "L2", "title": "Short Jingle", "display_artist": "Ad Co", "duration_in_ms": 8000}]
            return {"audio": base if not mood else base[:1] + [{"audio_id": "L9", "title": f"{mood} track", "display_artist": "Lib", "duration_in_ms": 70000}]}
        if "business_discovery" in q.get("fields", ""):
            if not self.bd_allowed:
                raise urllib.error.HTTPError(url, 400, "", {}, BytesIO(b'{"error":{"code":10,"message":"(#10) Application does not have permission for this action"}}'))
            u = q["fields"].split("username(")[1].split(")")[0]
            if u not in ACCOUNTS:
                raise urllib.error.HTTPError(url, 400, "", {}, BytesIO(b'{"error":{"code":110,"message":"Invalid user id"}}'))
            return {"business_discovery": {"username": u, "followers_count": 50000, "media_count": 99, "media": {"data": ACCOUNTS[u]}}}
        raise AssertionError(f"unexpected call {url}")


def fake_ask(req):
    text = req["contents"][0]["parts"][0]["text"]
    if "usernames" in text:
        return json.dumps({"usernames": ["calmsteps", "onehit", "gamerzone", "made_up_account", "bad name!"]})
    if "hook PATTERNS" in text:
        return json.dumps({"patterns": ["Open on the struggle, reveal the payoff at the end", "A number, then a turn"]})
    return json.dumps({"niche": "psychology", "sub_niche": "x", "keywords": ["a"], "relevance": ["mind"], "music_queries": ["lofi"], "mood": "calm"})


def setup(tmp: Path, fake: Fake):
    (tmp / "brand").mkdir()
    shutil.copy(pages.CONFIG, tmp / "brand" / "pages.json")
    pages.CONFIG = tmp / "brand" / "pages.json"
    for m in (pages, engine):
        m.DATA = tmp / "data"
    sources.CACHE, sources.INBOX = tmp / "data" / "_cache", tmp / "data" / "inbox.csv"
    sources._get = fake


def run():
    tmp = Path(tempfile.mkdtemp())
    fake = Fake()
    setup(tmp, fake)
    env = {"IG_USER_ID": "1", "FB_PAGE_TOKEN": "t", "IG_USER_ID_MOT": "2", "FB_PAGE_TOKEN_MOT": "t", "IG_USER_ID_LAB": "3", "IG_TOKEN_LAB": "t", "IG_USER_ID_CPF": ""}
    os.environ.update(env)

    # pages: every connected page found, empty keys ignored; a new page gets its own profile (never auto-attaching)
    assert pages.ig_brands(env) == ["lab", "mot", "ntm"]
    p = pages.profile_for("lab", fake_ask)
    assert p["niche"] == "psychology" and p["attach_music"] is False

    mot = pages.config()["pages"]["mot"]
    # 1. Business Discovery not permitted yet: honest message, research continues on licensed music, no candidates tried
    L = engine.research("mot", mot, fake_ask, week_day=0)
    assert any("instagram_manage_insights" in x for x in L["log"]), L["log"]
    assert L["top_audio"] and all(a["licensed"] for a in L["top_audio"]) and not L["best_reels"]
    assert "Manual research today" in (engine.DATA / "mot" / "reports" / f"{D()}.md").read_text(encoding="utf-8")

    # 2. permitted: seed competitor studied; AI candidates verified - in-niche + consistent kept; one-hit, gaming and fake accounts rejected
    fake.bd_allowed = True
    for f in sources.CACHE.glob("bd-*"):
        f.unlink()
    L = engine.research("mot", mot, fake_ask, week_day=0)
    cand = json.loads((engine.DATA / "mot" / "candidates.json").read_text())
    assert "moonshotmotion" in L["competitors"] and "calmsteps" in L["competitors"], L["competitors"]
    assert "gamerzone" not in L["competitors"] and not cand["gamerzone"]["in_niche"]
    assert not cand["onehit"]["consistent"] and "onehit" not in L["competitors"], cand["onehit"]
    assert "rejected" in cand["made_up_account"] and "bad name!" not in cand
    assert L["best_reels"][0]["creator"] == "moonshotmotion" and L["best_reels"][0]["plays"] == 440_000
    assert any(f.startswith("pattern:") for f in L["formats"])

    # 3. manual inbox from three free sources: recurring + emerging + saturated; matched to the licensed library
    sources.add_to_inbox("all", "snaplytics", "Golden Hour", "JVKE", "https://www.instagram.com/reels/audio/123456/", "9", "800K", date=D(2))
    sources.add_to_inbox("all", "snaplytics", "Golden Hour", "JVKE", "https://www.instagram.com/reels/audio/123456/", "4", "950K", date=D(0))
    sources.add_to_inbox("mot", "tiktok_cc", "Golden Hour", "JVKE", "", "12", "", date=D(1))
    sources.add_to_inbox("ntm", "edits", "Brain Fog Beat", "Lo Kid", "", "", "", date=D(0))
    sources.add_to_inbox("mot", "instagram_app", "Everyone's Song", "Star", "", "", "4.1M reels", date=D(0))
    sources.add_to_inbox("mot", "competitor_reel", "Original audio", "moonshotmotion", "", "", "", note="his voiceover", date=D(0))
    L = engine.research("mot", mot, fake_ask, week_day=3)
    gh = json.loads((engine.DATA / "mot" / "sounds.json").read_text())["123456"]
    assert gh["licensed_id"] == "L77", gh
    em, rec, av = ({s["title"] for s in L[k]} for k in ("emerging", "recurring", "avoid"))
    assert "Golden Hour" in em and "Golden Hour" in rec and "Everyone's Song" in av, (em, rec, av)
    assert not any(s["title"] == "Brain Fog Beat" for s in L["recurring"] + L["emerging"] + L["top_audio"])      # noted for the other page
    top = L["top_audio"][0]
    assert top["title"] == "Golden Hour" and top["licensed"] and top["audio_id"] == "L77", top
    assert all(t["title"] != "Original audio" for t in L["top_audio"])

    # 4. recommendations: wordless -> primary; voice -> quiet background; too short dropped; never forced; no repeats
    r = engine.recommend("mot", seconds=18)
    assert r["options"][0]["title"] == "Golden Hour" and r["options"][0]["role"] == "primary" and r["options"][0]["attach"]
    engine.research("ntm", pages.config()["pages"]["ntm"], fake_ask, week_day=3)
    r = engine.recommend("ntm", seconds=40)
    assert r["options"] and r["options"][0]["role"] == "background" and r["options"][0]["audio_volume"] <= 25
    assert all(o["audio_id"] != "L2" for o in r["options"])
    assert engine.recommend("cpf", seconds=30, live=False)["options"] == []
    engine.remember_used("mot", "L77")
    assert all(o["audio_id"] != "L77" for o in engine.recommend("mot", seconds=18)["options"])

    # 5. $0: the only host ever called is Meta's Graph API (Gemini is the existing free route, faked here); no paid service in the code
    assert all(c.startswith("https://graph.facebook.com/") for c in fake.calls), set(fake.calls)
    code = "".join(f.read_text(encoding="utf-8") for f in (ROOT / "worker" / "trends").glob("*.py")).lower()
    assert "api.apify.com" not in code and "apify_token" not in code
    print("trend engine ($0): all checks passed")
    shutil.rmtree(tmp, ignore_errors=True)


def test_trends():
    run()


if __name__ == "__main__":
    run()

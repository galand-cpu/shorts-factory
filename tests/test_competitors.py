"""Offline: YouTube competitor research after the 2027-01-02 policy rework (worker/trends/competitors.py + applied.py).
Proves: 7 separate channel histories; figures stored exactly as reported, with their date; nothing older than 30 days
kept (videos, channels, snapshots); no derived metric anywhere (no medians, ratios, per-day, engagement); this module
makes no API calls; performance / signals / not-available are labelled apart; a channel's identity comes first;
recommendations are recorded after a video is made.   python tests/test_competitors.py"""
import json
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.learning import applied  # noqa: E402
from worker.trends import breakouts, competitors, research  # noqa: E402

PAGES = ["ntm", "mot", "cpf", "lab", "tmrw", "orbit", "acorn"]
tmp = Path(tempfile.mkdtemp())
research.DATA = tmp
UNITS = {"n": 0}
research._units = lambda add=0: UNITS.__setitem__("n", UNITS["n"] + add) or UNITS["n"]
CEIL = breakouts.ceiling(research)
DAY = {"d": date(2027, 1, 1)}


class FakeDate(date):
    @classmethod
    def today(cls):
        return cls(DAY["d"].year, DAY["d"].month, DAY["d"].day)


competitors.date = FakeDate
competitors.now = lambda: datetime(DAY["d"].year, DAY["d"].month, DAY["d"].day, 6, 45)
OURS = {p: [] for p in PAGES}
competitors.ours = lambda page, days=30: OURS[page]
competitors._cc_pace = lambda page: None
NOFEED = lambda u: type("R", (), {"status_code": 404})()   # noqa: E731 - feeds "down": the API fallback and its caps are tested
_upd = competitors.update
competitors.update = lambda *a, **k: _upd(*a, **{"get": NOFEED, **k})


class Q:
    def __init__(self, r): self.r = r
    def execute(self): return self.r


class YT:
    """Channel c<page><i> uploads 15 videos with 10,000 x (i+1) views each, all 60 days old."""
    def __init__(self, fail=None): self.calls, self.fail = [], fail
    def channels(self): return self
    def playlistItems(self): return self
    def videos(self): return self

    def list(self, **k):
        self.calls.append(k)
        if self.fail:
            raise RuntimeError(self.fail)
        old = (DAY["d"] - timedelta(days=60)).isoformat() + "T00:00:00Z"
        if "playlistId" in k:
            c = k["playlistId"][2:]
            return Q({"items": [{"contentDetails": {"videoId": f"{c}-u{j}", "videoPublishedAt": old}} for j in range(15)]})
        if k.get("part") == "contentDetails,statistics":
            return Q({"items": [{"id": c, "statistics": {"subscriberCount": "50000", "videoCount": "90"},
                                 "contentDetails": {"relatedPlaylists": {"uploads": "UU" + c}}} for c in k["id"].split(",")]})
        items = []
        for vid in k["id"].split(","):
            c = vid.split("-u")[0]
            items.append({"id": vid, "statistics": {"viewCount": str(10_000 * (int(c[-1]) + 1))}})
        return Q({"items": items})


def vids(page, n=10, extra=()):
    """n channels per page (channel i's normal = 10,000 x (i+1)). Even videos: 400,000 views, Shorts, question titles
    -> breakouts for channels 0,2,4,6,8 (40x ... 4.4x). Odd videos: 20,000 views (at or below their normal)."""
    out = []
    for i in range(n):
        q = "?" if i % 2 == 0 else ""
        secs = 45 if i % 2 == 0 else 700
        out.append({"url": f"https://www.youtube.com/watch?v={page}v{i}", "title": f"Why {page} topic{i} works{q} hidden trick",
                    "creator": f"{page.upper()} Creator {i}", "channel_id": f"c{page}{i}", "date": (DAY["d"] - timedelta(days=20)).isoformat(),
                    "seconds": secs, "views": 400_000 if i % 2 == 0 else 20_000, "likes": 900, "comments": 40})
    return out + list(extra)



DERIVED = ("ratio", "normal", "median", "views_per_day", "engagement", "per_sub", "trend", "outlier", "breakouts")


def no_derived(x, where):
    blob = json.dumps(x).lower()
    for k in DERIVED:
        assert f'"{k}' not in blob, f"{where}: derived field '{k}' stored"


# --- 1. seven channels, seven separate histories; figures as reported; 0 API units
for p in PAGES:
    yt = YT()
    log = competitors.update(p, yt, research, vids(p), CEIL, recipes=[{"format": f"{p} recipe"}])
    assert yt.calls == [] and UNITS["n"] == 0, "this module must make no API calls"
    st = json.loads((tmp / p / "competitors.json").read_text(encoding="utf-8"))
    assert all(k.startswith(p + "v") for k in st["videos"]) and all(c.startswith("c" + p) for c in st["channels"]), p
    assert all(v["reported_on"] == "2027-01-01" and v["views"] in (400_000, 20_000) for v in st["videos"].values())
    h = competitors.latest(p)
    blob = json.dumps(h)
    assert not any(f"watch?v={o}v" in blob for o in PAGES if o != p), f"{p} history holds another channel's videos"
    no_derived(st, p + " store"); no_derived(h, p + " snapshot")
print("1. separate histories, reported figures only, 0 units ok")

# --- 2. performance = views as reported (sorted, not computed); signals = metadata counts; not-available listed
h = competitors.latest("ntm")
views = [v["views"] for v in h["youtube_reported"]]
assert views == sorted(views, reverse=True) and views[0] == 400_000
assert h["signals"]["features"].get("question") == 5 and "not a YouTube metric" in h["signals"]["what"]
assert "click-through rate" in h["not_available"]
print("2. labels ok:", h["signals"]["what"])

# --- 3. 30-day retention: a video not refreshed for 31 days is deleted with its channel; old snapshots go too
newv = {"url": "https://www.youtube.com/watch?v=ntmNEW", "title": "A brand new angle on trust", "creator": "Fresh Channel",
        "channel_id": "cntmNEW9", "date": "2027-01-20", "seconds": 50, "views": 5_000, "likes": 10, "comments": 1}
DAY["d"] = date(2027, 1, 25)
competitors.update("ntm", YT(), research, [newv], CEIL)
st = json.loads((tmp / "ntm" / "competitors.json").read_text(encoding="utf-8"))
assert "ntmv0" in st["videos"], "24 days old: still inside the window"
DAY["d"] = date(2027, 2, 1)
competitors.update("ntm", YT(), research, [newv], CEIL)
st = json.loads((tmp / "ntm" / "competitors.json").read_text(encoding="utf-8"))
assert set(st["videos"]) == {"ntmNEW"} and set(st["channels"]) == {"cntmNEW9"}, (list(st["videos"]), list(st["channels"]))
assert sorted(f.stem for f in (tmp / "ntm" / "history").glob("*.json")) == ["2027-01-25", "2027-02-01"], "a snapshot older than 30 days was kept"
assert st["videos"]["ntmNEW"]["first_seen"] == "2027-01-25" and st["videos"]["ntmNEW"]["reported_on"] == "2027-02-01", "refreshed, not duplicated"
print("3. 30-day retention ok")

# --- 4. an old store from the first design is cleaned of derived numbers
f = tmp / "cpf" / "competitors.json"
st = json.loads(f.read_text(encoding="utf-8"))
for c in st["channels"].values():
    c.update(median=12345, n=15, checked="2027-01-01", normal_from="api")
f.write_text(json.dumps(st), encoding="utf-8")
DAY["d"] = date(2027, 1, 2)
competitors.update("cpf", YT(), research, vids("cpf"), CEIL)
no_derived(json.loads(f.read_text(encoding="utf-8")), "migrated cpf store")
print("4. old derived numbers removed ok")

# --- 5. recommendations recorded after a video is made (only against research its writer saw)
DAY["d"] = date(2027, 2, 21)
OURS["ntm"] = [{"job": "2027-02-21-0823-ntm", "title": "Liars smile more", "created": "2027-02-21T08:23:00", "topic": "", "seconds": 40, "lines": 9}]
extra = {"url": "https://www.youtube.com/watch?v=ntmvQ", "title": "Why do we trust faces?", "creator": "NTM Creator Q", "channel_id": "cntmQ",
         "date": "2027-02-10", "seconds": 50, "views": 90_000, "likes": 1, "comments": 1}
competitors.update("ntm", YT(), research, vids("ntm") + [extra], CEIL)
snap = competitors.latest("ntm")
ids = [c["id"] for c in snap["improvements"]]
assert snap["improvements"] and len(snap["improvements"]) <= 3 and all("not proof" in c["evidence"] or c["id"].startswith(("topic:", "length")) for c in snap["improvements"]), snap["improvements"]
OURS["ntm"].append({"job": "2027-02-21-1023-ntm", "title": "Why do people trust confident strangers?", "created": "2027-02-21T10:23:00",
                    "topic": "", "seconds": 45, "lines": 10, "youtube_id": "abc"})
OURS["ntm"].append({"job": "2026-12-01-0823-ntm", "title": "Old video", "created": "2026-12-01T08:23:00", "topic": "", "seconds": 30, "lines": 5})
applied.record("ntm")
rec = json.loads((tmp / "ntm" / "applied.json").read_text(encoding="utf-8"))
assert "2026-12-01-0823-ntm" not in rec
r = rec["2027-02-21-1023-ntm"]
assert r["research_date"] == "2027-02-21" and [x["id"] for x in r["recommendations"]] == ids
if "question" in ids:
    assert next(x for x in r["recommendations"] if x["id"] == "question")["applied"] is True
assert applied.check({"check": "pace:6"}, {"lines": None, "seconds": 40}) is None
print("5. applied ok:", {x["id"]: x["applied"] for x in r["recommendations"]})

# --- 6. reports and the writer block: labelled, own channel only
for p in PAGES:
    t = competitors.report(p, competitors.NAMES[p]).read_text(encoding="utf-8")
    for sec in ("New channels discovered", "New videos discovered", "YouTube performance", "Signals (metadata, not performance)",
                "Three practical improvements to test", "Topics and formats to avoid repeating"):
        assert f"## {sec}" in t, (p, sec)
    assert "Not available:" in t and "derived metrics" in t and "x their" not in t
    assert not any(f"watch?v={o}v" in t for o in PAGES if o != p), f"{p} report shows another channel's videos"
for p in PAGES:
    (tmp / p / "breakouts.json").write_text(json.dumps({"date": "2027-01-21", "measured": ["x"], "recipes": [], "library": []}), encoding="utf-8")
    t = breakouts.text(p)
    assert "MOST-VIEWED RECENT VIDEOS IN THIS CHANNEL'S NICHE" in t and "NOT available" in t, p
    assert not any(f"{o.upper()} Creator" in t for o in PAGES if o != p), f"{p} writer got another channel's research"
print("6. reports + writer block ok")

# --- 7. a channel's established identity comes first
sig = {"features": {"long": 9, "question": 8}, "n": 10, "topics": {}, "seconds": [], "title_words": []}
OURS["mot"] = [{"job": f"j{i}", "title": "Rise again", "created": "2027-03-01T08:00:00", "topic": "", "seconds": 20, "lines": 5} for i in range(10)]
ids = [c["id"] for c in competitors.improvements("mot", {"signals": sig, "date": "2027-03-01"})]
assert "long" not in ids and "question" in ids, ids
assert not any("60 s or shorter" in x for x in competitors.avoid("mot")["formats"])
print("7. identity ok")
print("ALL COMPETITOR TESTS PASS")

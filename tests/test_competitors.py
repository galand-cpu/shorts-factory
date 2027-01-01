"""Offline: YouTube competitor research (worker/trends/competitors.py + worker/learning/applied.py).
Proves: 7 separate channel histories, new discoveries tracked (no duplicates), each channel's normal measured and
breakouts judged against it, the research unit ceiling and per-page cap hold, a quota error stops research for the
day, recommendations are recorded after a video is made, daily reports are written, and the writer block holds only
its own channel's findings.   python tests/test_competitors.py"""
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


# --- 1. seven channels, seven separate histories
for p in PAGES:
    log = competitors.update(p, YT(), research, vids(p), CEIL, recipes=[{"format": f"{p} recipe"}])
    assert any("new channel" in x for x in log), log
for p in PAGES:
    st = json.loads((tmp / p / "competitors.json").read_text(encoding="utf-8"))
    h = json.loads((tmp / p / "history" / "2027-01-01.json").read_text(encoding="utf-8"))
    assert all(k.startswith(p + "v") or k.startswith("c" + p) for k in st["videos"]), (p, list(st["videos"])[:3])
    assert all(c.startswith("c" + p) for c in st["channels"]), p
    others = [o for o in PAGES if o != p]
    blob = json.dumps(h) + json.dumps(st)
    assert not any(f"https://www.youtube.com/watch?v={o}v" in blob for o in others), f"{p} history holds another channel's videos"
    assert h["recipes"] == [f"{p} recipe"]
print("1. seven separate histories ok:", ", ".join(f"{p} {len(json.loads((tmp / p / 'competitors.json').read_text())['channels'])} channels" for p in PAGES))

# --- 2. each channel's normal, and breakouts judged against it (not raw views)
h = competitors.latest("ntm")
by = {b["creator"]: b for b in h["breakouts"]}
assert by["NTM Creator 0"]["ratio"] == 40.0 and by["NTM Creator 0"]["normal"] == 10_000, h["breakouts"][:2]
assert sorted(by) == [f"NTM Creator {i}" for i in (0, 2, 4, 6, 8)], sorted(by)
assert all(b["ratio"] >= competitors.OUTLIER for b in h["breakouts"]), "a video under 3x its channel's normal counted as a breakout"
assert "NTM Creator 1" not in by, "20,000 views on a channel whose normal is 20,000 is not a breakout"
print(f"2. normals ok: {h['counts']['channels_with_normal']} channels measured; breakouts {[(b['creator'], b['ratio']) for b in h['breakouts']]}")

# --- 3. the next cycle: new discoveries tracked, nothing duplicated
DAY["d"] = date(2027, 1, 2)
newv = {"url": "https://www.youtube.com/watch?v=ntmNEW", "title": "A brand new angle on trust", "creator": "Fresh Channel",
        "channel_id": "cntmNEW9", "date": "2026-12-30", "seconds": 50, "views": 9_000, "likes": 10, "comments": 1}
log = competitors.update("ntm", YT(), research, vids("ntm") + [newv, dict(newv)], CEIL)
st = json.loads((tmp / "ntm" / "competitors.json").read_text(encoding="utf-8"))
cyc = st["cycles"][-1]
assert cyc["date"] == "2027-01-02" and cyc["new_videos"] == ["ntmNEW"] and cyc["new_channels"] == ["cntmNEW9"], cyc
assert st["videos"]["ntmv0"]["first_seen"] == "2027-01-01", "a known video lost its first-seen date"
assert len(st["videos"]) == 11 and len(st["channels"]) == 11, (len(st["videos"]), len(st["channels"]))
assert sorted(f.name for f in (tmp / "ntm" / "history").glob("*.json")) == ["2027-01-01.json", "2027-01-02.json"], "history was overwritten"
print("3. discovery ok:", log[0])

# --- 4. quota: research ceiling and per-page cap hold; a quota error stops research for the day
UNITS["n"] = CEIL                                     # research already used its whole share today
yt = YT()
DAY["d"] = date(2027, 1, 20)                          # normals are due again (14 days)
competitors.update("mot", yt, research, vids("mot"), CEIL)
assert yt.calls == [] and UNITS["n"] == CEIL, "a call was made past the research ceiling"
UNITS["n"] = 0
many = vids("cpf", n=40)
yt = YT()
competitors.update("cpf", yt, research, many, CEIL)
assert UNITS["n"] <= competitors.PAGE_UNITS and len(yt.calls) <= competitors.PAGE_UNITS, UNITS["n"]
UNITS["n"] = 100
competitors.update("lab", YT(fail="<HttpError 403 quotaExceeded>"), research, vids("lab"), CEIL)
assert UNITS["n"] == CEIL, "after quotaExceeded research must mark its share spent"
UNITS["n"] = 0
print(f"4. quota ok: 0 calls past the ceiling ({CEIL} units), <= {competitors.PAGE_UNITS} units per page per day, quotaExceeded stops research")

# --- 5. a failed API call never loses discovery progress
competitors.update("tmrw", YT(fail="timeout"), research, vids("tmrw") + [{**newv, "url": "https://www.youtube.com/watch?v=tmrwZ", "channel_id": "ctmrwZ9"}], CEIL)
assert "tmrwZ" in json.loads((tmp / "tmrw" / "competitors.json").read_text(encoding="utf-8"))["videos"]
print("5. crash safety ok: discovery saved before the API calls")

# --- 6. recommendations recorded after a video is made (only against research its writer saw)
DAY["d"] = date(2027, 1, 21)
OURS["ntm"] = [{"job": "2027-01-21-0823-ntm", "title": "Why do liars smile", "created": "2027-01-21T08:23:00", "topic": "", "seconds": 40, "lines": 9}]
competitors.update("ntm", YT(), research, vids("ntm"), CEIL)
snap = competitors.latest("ntm")
ids = [c["id"] for c in snap["improvements"]]
assert snap["improvements"] and len(snap["improvements"]) <= 3, snap["improvements"]
OURS["ntm"].append({"job": "2027-01-21-1023-ntm", "title": "Why do people trust confident strangers?", "created": "2027-01-21T10:23:00",
                    "topic": "", "seconds": 45, "lines": 10, "youtube_id": "abc"})
OURS["ntm"].append({"job": "2026-12-01-0823-ntm", "title": "Old video", "created": "2026-12-01T08:23:00", "topic": "", "seconds": 30, "lines": 5})
applied.record("ntm")
rec = json.loads((tmp / "ntm" / "applied.json").read_text(encoding="utf-8"))
assert "2026-12-01-0823-ntm" not in rec, "a video made before any competitor research got a record"
r = rec["2027-01-21-1023-ntm"]
assert r["research_date"] == "2027-01-21" and [x["id"] for x in r["recommendations"]] == ids
if "question" in ids:
    assert next(x for x in r["recommendations"] if x["id"] == "question")["applied"] is True
assert applied.check({"check": "pace:6"}, {"lines": None, "seconds": 40}) is None, "an unmeasurable check must be null, not guessed"
assert applied.check({"check": "long"}, {"seconds": 45}) is False and applied.check({"check": "short"}, {"seconds": 45}) is True
applied.record("ntm")
assert len(json.loads((tmp / "ntm" / "applied.json").read_text(encoding="utf-8"))) == len(rec), "a video was recorded twice"
print("6. applied ok:", {x["id"]: x["applied"] for x in r["recommendations"]})

# --- 7. effect: no claim without enough 72-hour views
eff = applied.effect("ntm")
assert all("not enough" in e["note"] for e in eff.values()), eff
print("7. effect ok:", next(iter(eff.values()))["note"] if eff else "no measurable recommendation")

# --- 8. daily reports for all seven channels, six sections each, own data only
for p in PAGES:
    f = competitors.report(p, competitors.NAMES[p])
    t = f.read_text(encoding="utf-8")
    for sec in ("New channels discovered", "New videos discovered", "Videos analysed", "Most interesting findings",
                "Three practical improvements to test", "Topics and formats to avoid repeating"):
        assert f"## {sec}" in t, (p, sec)
    assert competitors.NAMES[p] in t.splitlines()[0]
    assert not any(f"watch?v={o}v" in t for o in PAGES if o != p), f"{p} report shows another channel's videos"
print("8. reports ok:", ", ".join(f"{p}/reports/{competitors.latest(p)['date']}.md" for p in PAGES))

# --- 9. the writer block: own channel's findings only, inside breakouts.text
for p in PAGES:
    (tmp / p / "breakouts.json").write_text(json.dumps({"date": "2027-01-21", "measured": ["x"], "recipes": [], "library": []}), encoding="utf-8")
for p in PAGES:
    t = breakouts.text(p)
    assert "COMPETITOR BREAKOUTS IN THIS CHANNEL'S NICHE" in t and "IMPROVEMENTS TO TEST" in t, p
    assert f"{p.upper()} Creator" in t and not any(f"{o.upper()} Creator" in t for o in PAGES if o != p), f"{p} writer got another channel's research"
print("9. writer block ok: each channel's prompt has only its own competitors")
# --- 10. public RSS feed first: 0 API units, fresh uploads left out of the normal
def FEEDXML(u):
    cid = u.split("=")[-1]
    ent = "".join(f"""<entry><yt:videoId>{cid}-f{j}</yt:videoId><published>{(DAY['d'] - timedelta(days=3 if j == 0 else 40)).isoformat()}T00:00:00+00:00</published>
      <media:group><media:community><media:statistics views="{999_999 if j == 0 else 1_000 * (j + 1)}"/></media:community></media:group></entry>""" for j in range(7))
    return type("R", (), {"status_code": 200, "content": ('<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
                                                          'xmlns:media="http://search.yahoo.com/mrss/">' + ent + "</feed>").encode()})()


UNITS["n"] = 0
DAY["d"] = date(2027, 3, 1)
yt = YT()
_upd("orbit", yt, research, vids("orbit"), CEIL, get=FEEDXML)
st = json.loads((tmp / "orbit" / "competitors.json").read_text(encoding="utf-8"))
ch = st["channels"]["corbit0"]
assert ch["normal_from"] == "rss" and ch["n"] == 6 and ch["median"] == 4_500, ch     # the 3-day-old 999,999 upload is left out
assert yt.calls == [] and UNITS["n"] == 0, "the feed path must not spend API units"
print("10. public feeds ok: normals from RSS, 0 API units, fresh uploads excluded (median", ch["median"], ")")
assert all("feed_failed" not in c for c in st["channels"].values() if c.get("normal_from") == "rss")

# --- 11. a channel's established identity comes first
DAY["d"] = date(2027, 3, 2)
snap = {"over_used_by_breakouts": {"long": {"breakouts": 0.9, "all": 0.3}, "question": {"breakouts": 0.8, "all": 0.4}},
        "breakout_topics": [], "breakout_seconds": [], "breakout_words": [], "n_breakouts": 10}
OURS["mot"] = [{"job": f"j{i}", "title": "Rise again", "created": "2027-03-01T08:00:00", "topic": "", "seconds": 20, "lines": 5} for i in range(10)]
ids = [c["id"] for c in competitors.improvements("mot", snap)]
assert "long" not in ids and "question" in ids, ids
competitors._cc_pace = lambda page: 1.6
OURS["ntm"] = [{"job": f"n{i}", "title": "Why x", "created": "2027-03-01T08:00:00", "topic": "", "seconds": 40, "lines": 9} for i in range(10)]
assert "pace" not in [c["id"] for c in competitors.improvements("ntm", {**snap, "over_used_by_breakouts": {}})], "a 13x pace gap is a different format, not a tweak"
assert not any("60 s or shorter" in x for x in competitors.avoid("mot")["formats"]), "a Shorts channel's length is its format, not a repeat"
print("11. identity ok: a Shorts channel is never pushed long; a different-format pace is not suggested; own length never listed as a repeat")

# --- 12. a failed feed is retried after 3 days, not every day
DAY["d"] = date(2027, 4, 1)
calls = []
_upd("acorn", None, research, vids("acorn"), CEIL, get=lambda u: calls.append(u) or NOFEED(u))
n1 = len(calls)
DAY["d"] = date(2027, 4, 2)
_upd("acorn", None, research, vids("acorn"), CEIL, get=lambda u: calls.append(u) or NOFEED(u))
assert n1 > 0 and len(calls) == n1, (n1, len(calls))
DAY["d"] = date(2027, 4, 4)
_upd("acorn", None, research, vids("acorn"), CEIL, get=lambda u: calls.append(u) or NOFEED(u))
assert len(calls) > n1
print("12. retries ok: a failed feed waits 3 days")
print("ALL COMPETITOR TESTS PASS")

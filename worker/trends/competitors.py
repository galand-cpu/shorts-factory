"""YouTube competitor research per channel: who is new, what beats its OWN channel's normal, what keeps working ($0, read-only).

Owner 2026-12-31: "continuously discover relevant YouTube creators", "do not assume a video is successful simply because it
has many views - consider upload age, channel size, engagement and views relative to the channel's normal performance",
"preserve historical findings", "three practical improvements to test", "record which recommendations were implemented".

Builds on worker/trends/breakouts.py (its niche searches find the videos; nothing here searches):
1. Discovery: every channel and video the searches return gets a first-seen date, so each cycle's NEW ones are known.
2. Normal performance: for a few channels a day, the median views of their last BASELINE_N uploads, read from the
   channel's public RSS feed (0 API units); only if a feed fails, 1-unit API calls (channels.list, playlistItems.list,
   videos.list) inside the research ceiling. A video's ratio = its views / that median, with its age next to it.
3. History: a dated snapshot per cycle (data/research/<page>/history/<date>.json). Title/length features that
   breakout videos over-use show as REPEATEDLY SUCCESSFUL when they recur, and as FADING when they stop.
4. Use: three improvements to test, built only from measured numbers (never invented), go to the writers through
   breakouts.text(); worker/learning/applied.py later records which ones each of our videos really used.

Limits (honest): other creators' videos are never downloaded (YouTube's Terms), so nothing here claims anything about
their visuals, narration delivery, music or first seconds - only public metadata, titles and thumbnails.
Each page (channel) has its own files; nothing is shared between channels.
"""
from __future__ import annotations

import json
import os
import re
import statistics
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

BASELINE_N = 15          # a channel's normal = median views of its last 15 uploads
BASELINE_DAYS = 14       # a channel's normal is re-measured every 14 days
MAX_BASELINES = int(os.environ.get("COMP_MAX_BASELINES", 12))   # channels measured per page per day
PAGE_UNITS = 30          # hard cap on this module's YouTube units per page per day
MIN_AGE = 7              # uploads younger than this are left out of the normal (they are still growing)
MIN_BASE = 5             # a normal needs at least 5 uploads
OUTLIER = 3.0            # 3x the channel's own normal = a breakout for that channel
MIN_NORMAL = 1_000       # a channel needs an established audience (normal 1,000+ views) before a ratio means anything
KEEP_SNAPSHOTS = 120     # dated history kept per page
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
STOP = {"anyone", "everyone", "someone", "inside", "without", "before", "after", "behind", "around", "only", "see", "out", "into", "over", "more", "much", "could", "would", "should", "than", "then", "them", "there",
        "these", "those", "way", "ways", "things", "thing", "works", "work", "most", "people", "every", "ever", "really", "here", "about", "like", "make", "makes",
        "get", "gets", "one", "first", "best", "top", "actually", "explained", "facts", "minutes", "seconds", "day", "days", "year", "years",
        "the", "a", "an", "of", "to", "you", "your", "is", "and", "in", "how", "why", "what", "for", "on", "this", "that", "with",
        "it", "are", "do", "i", "my", "me", "we", "be", "can", "will", "from", "at", "or", "by", "they", "their", "shorts", "short",
        "video", "videos", "full", "episode", "part", "new", "vs", "when", "who", "if", "not", "no", "all", "its", "it's", "just"}
NAMES = {"ntm": "Notice the Mind", "mot": "Unstoppable Steps", "cpf": "CanPolymer", "lab": "The Mind Lab",
         "tmrw": "Tomorrow Explained", "orbit": "Little Orbit", "acorn": "Acorn Lane Pals"}
FEATURES = {"short": "60 s or shorter", "long": "8 minutes or longer", "question": "a question in the title",
            "number": "a number in the title", "you": '"you/your" in the title', "why_how": 'the title starts with "why/how"'}


# ------------------------------------------------------------------ files (one folder per page, never shared)
def _dir(page: str) -> Path:
    from . import research
    return research.DATA / page


def _load(f: Path, default):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _save(f: Path, x) -> None:
    """Atomic: a run cut off mid-write never leaves a broken file."""
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(f.suffix + ".tmp")
    tmp.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)


def now() -> datetime:
    """Toronto wall time, the same clock the factory writes into job.json 'created' (TZ=America/Toronto)."""
    return datetime.now().replace(microsecond=0)


def _vid(url: str) -> str:
    return url.split("v=")[-1]


def feats(v: dict) -> dict:
    from .breakouts import features
    f = features(v.get("title", ""))
    s = v.get("seconds") or 0
    return {"short": 0 < s <= 60, "long": s >= 480, "question": f["question"], "number": f["number"], "you": f["you"], "why_how": f["why_how"]}


def words(title: str) -> list[str]:
    title = re.sub(r"[#@]\S+", " ", title)            # hashtags and handles are tags, not topics
    return [w for w in re.findall(r"[a-z][a-z']+", title.lower()) if w not in STOP and len(w) > 2]


# ------------------------------------------------------------------ YouTube (1-unit calls only, inside the research ceiling)
class _Budget:
    def __init__(self, research, ceiling: int):
        self.r, self.ceiling, self.spent = research, ceiling, 0

    def take(self, n: int = 1) -> bool:
        if self.spent + n > PAGE_UNITS or self.r._units() + n > self.ceiling:
            return False
        self.r._units(n)
        self.spent += n
        return True

    def stop_today(self) -> None:
        """YouTube said the quota is used up: mark research's share as spent so no other research call runs today."""
        left = self.ceiling - self.r._units()
        if left > 0:
            self.r._units(left)


def _quota_error(e: Exception) -> bool:
    return "quotaExceeded" in str(e) or "dailyLimitExceeded" in str(e)


def feed(cid: str, get=None) -> dict | None:
    """The channel's public RSS feed: its last 15 uploads with publish dates and view counts (no login, no API units)."""
    if get is None and not re.fullmatch(r"UC[\w-]{22}", cid or ""):
        return None                       # not a real channel id: nothing is requested
    if get is None:
        import requests
        get = lambda u: requests.get(u, timeout=15, headers={"User-Agent": "video-research/1.0 (feed reader)"})  # noqa: E731
    r = get(FEED.format(cid))
    if getattr(r, "status_code", 200) != 200:
        return None
    root = ET.fromstring(r.content if hasattr(r, "content") else r)
    out = {}
    for e in root.findall("a:entry", NS):
        vid, pub = e.findtext("yt:videoId", "", NS), e.findtext("a:published", "", NS)[:10]
        st = e.find("m:group/m:community/m:statistics", NS)
        if vid and st is not None and st.get("views") is not None:
            out[vid] = (pub, int(st.get("views")))
    return out or None


def _normal(ch: dict, uploads: dict, today: date, source: str) -> bool:
    """uploads: video id -> (published, views). Fresh uploads (< MIN_AGE days) are left out: they are still growing."""
    views = [v for pub, v in uploads.values() if pub and (today - date.fromisoformat(pub)).days >= MIN_AGE]
    ch.update(checked=today.isoformat(), n=len(views), median=int(statistics.median(views)) if len(views) >= MIN_BASE else None,
              uploads_per_30d=sum(1 for pub, _ in uploads.values() if pub and (today - date.fromisoformat(pub)).days <= 30), normal_from=source)
    return ch["median"] is not None


def baselines(yt, research, store: dict, ceiling: int, log: list[str], get=None) -> int:
    """The normal views of channels that need it (never measured, or older than BASELINE_DAYS), most-seen first.
    RSS feed first (0 units); the API only for channels whose feed failed. Returns the API units spent."""
    today = date.today()
    need = [c for c, ch in store["channels"].items()
            if (not ch.get("checked") or (today - date.fromisoformat(ch["checked"])).days >= BASELINE_DAYS)
            and not (ch.get("feed_failed") and (today - date.fromisoformat(ch["feed_failed"])).days < 3)]
    need.sort(key=lambda c: (-len(store["channels"][c].get("videos", [])), store["channels"][c].get("checked") or ""))
    need = need[:MAX_BASELINES]
    if not need:
        return 0
    by_feed, failed = 0, []
    for c in need:
        try:
            up = feed(c, get)
        except Exception:  # noqa: BLE001 - feed down or changed: the API may still measure it
            up = None
        if up:
            by_feed += _normal(store["channels"][c], up, today, "rss")
            store["channels"][c].pop("feed_failed", None)
        else:
            store["channels"][c]["feed_failed"] = today.isoformat()     # retried in 3 days; the API may measure it sooner
            failed.append(c)
        if get is None and re.fullmatch(r"UC[\w-]{22}", c):
            time.sleep(1)                 # polite: one feed a second
    log.append(f"competitors: normal performance from public feeds for {by_feed} channel(s) (0 API units)")
    need = failed
    if not need or yt is None:
        return 0
    b = _Budget(research, ceiling)
    done = 0
    try:
        if not b.take():
            log.append("competitors: research unit ceiling reached - channel baselines wait for tomorrow")
            return 0
        info = yt.channels().list(part="contentDetails,statistics", id=",".join(need)).execute()
        up = {}
        for x in info.get("items", []):
            ch = store["channels"].get(x["id"])
            if ch is None:
                continue
            st = x.get("statistics", {})
            if not st.get("hiddenSubscriberCount") and st.get("subscriberCount"):
                ch["subs"] = int(st["subscriberCount"])
            ch["uploads_total"] = int(st.get("videoCount", 0) or 0)
            up[x["id"]] = ((x.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        for c in need:
            ch = store["channels"][c]
            if not up.get(c):
                ch.update(checked=today.isoformat(), median=None, n=0)
                continue
            if not b.take():
                log.append("competitors: unit cap reached - remaining channel baselines wait for tomorrow")
                break
            pl = yt.playlistItems().list(part="contentDetails", playlistId=up[c], maxResults=BASELINE_N).execute()
            ids = {i["contentDetails"]["videoId"]: i["contentDetails"].get("videoPublishedAt", "")[:10] for i in pl.get("items", [])}
            if not ids or not b.take():
                ch.update(checked=today.isoformat(), median=None, n=0)
                continue
            st = yt.videos().list(part="statistics", id=",".join(ids)).execute()
            _normal(ch, {x["id"]: (ids.get(x["id"]) or "", int(x["statistics"]["viewCount"])) for x in st.get("items", [])
                         if "viewCount" in x.get("statistics", {})}, today, "api")
            done += 1
    except Exception as e:  # noqa: BLE001 - what was measured stays; the rest waits for the next run
        if _quota_error(e):
            b.stop_today()
            log.append("competitors: YouTube quota is used up - all research stops for today so uploads keep their share")
        else:
            log.append(f"competitors: baselines stopped ({type(e).__name__}: {str(e)[:100]})")
    log.append(f"competitors: normal performance from the API for {done} channel(s) whose feed failed, {b.spent} YouTube units")
    return b.spent


# ------------------------------------------------------------------ one research cycle
def update(page: str, yt, research, videos: list[dict], ceiling: int, recipes: list[dict] | None = None, get=None) -> list[str]:
    """Called by breakouts.run after its searches and refresh. Saves after discovery, after baselines and after the snapshot."""
    log: list[str] = []
    f = _dir(page) / "competitors.json"
    store = _load(f, {"channels": {}, "videos": {}, "queries": []})
    today = date.today().isoformat()
    new_ch, new_v = [], []
    for v in videos:
        if not v.get("url") or not v.get("channel_id"):
            continue
        k = _vid(v["url"])
        rec = store["videos"].get(k)
        if rec is None:
            rec = store["videos"][k] = {"first_seen": today}
            new_v.append(k)
        rec.update(url=v["url"], title=v["title"], channel_id=v["channel_id"], creator=v.get("creator", ""), date=v.get("date"),
                   seconds=v.get("seconds", 0), views=v.get("views", 0), likes=v.get("likes", 0), comments=v.get("comments", 0),
                   last_seen=today, window=v.get("window", rec.get("window", "2 years")))
        ch = store["channels"].get(v["channel_id"])
        if ch is None:
            ch = store["channels"][v["channel_id"]] = {"name": v.get("creator", ""), "first_seen": today, "videos": []}
            new_ch.append(v["channel_id"])
        ch["last_seen"] = today
        if k not in ch["videos"]:
            ch["videos"] = (ch["videos"] + [k])[-40:]
        if v.get("subs"):
            ch["subs"] = v["subs"]
    store.setdefault("cycles", []).append({"date": today, "new_channels": new_ch, "new_videos": new_v})
    store["cycles"] = [c for i, c in enumerate(store["cycles"]) if c["date"] != today or i == len(store["cycles"]) - 1][-KEEP_SNAPSHOTS:]
    _save(f, store)                                   # progress kept even if the API calls below fail
    log.append(f"competitors: {len(new_ch)} new channel(s), {len(new_v)} new video(s) today; {len(store['channels'])} channels tracked")
    baselines(yt, research, store, ceiling, log, get)
    _save(f, store)
    scored = score(store)
    snap = snapshot(page, store, scored, recipes or [], new_ch, new_v)
    hist = _dir(page) / "history"
    _save(hist / f"{today}.json", snap)
    for old in sorted(hist.glob("*.json"))[:-KEEP_SNAPSHOTS]:
        old.unlink()
    store["queries"] = learned_queries(page, scored)
    _save(f, store)
    log.append(f"competitors: {len(snap['breakouts'])} video(s) at {OUTLIER:.0f}x+ their own channel's normal; "
               f"{len(snap['improvements'])} improvements to test")
    return log


def score(store: dict) -> list[dict]:
    """Every tracked video with its channel's normal: ratio = views / the channel's median, with age and engagement beside it."""
    out = []
    today = date.today()
    for k, v in store["videos"].items():
        ch = store["channels"].get(v.get("channel_id"), {})
        try:
            age = max(1, (today - date.fromisoformat(v.get("date") or today.isoformat())).days)
        except ValueError:
            age = 1
        med = ch.get("median")
        out.append({**v, "id": k, "age_days": age, "views_per_day": round(v.get("views", 0) / age),
                    "engagement": round((v.get("likes", 0) + v.get("comments", 0)) / max(1, v.get("views", 0)), 4),
                    "subs": ch.get("subs"), "normal": med,
                    "ratio": round(v.get("views", 0) / med, 1) if med else None})
    return out


def snapshot(page: str, store: dict, scored: list[dict], recipes: list[dict], new_ch: list[str], new_v: list[str]) -> dict:
    rated = [v for v in scored if v["ratio"] is not None and v["normal"] >= MIN_NORMAL]
    brk = sorted((v for v in rated if v["ratio"] >= OUTLIER and v["age_days"] >= 3), key=lambda v: (-min(v["ratio"], 100), -v["views_per_day"]))
    recent = [v for v in brk if v["age_days"] <= 30]
    over = {}
    if len(brk) >= 4 and len(rated) >= 10:
        for k in FEATURES:
            a = sum(feats(v)[k] for v in brk) / len(brk)
            b = sum(feats(v)[k] for v in rated) / len(rated)
            if a - b >= 0.15:
                over[k] = {"breakouts": round(a, 2), "all": round(b, 2)}
    topics = Counter(w for v in brk for w in set(words(v["title"])))
    snap = {"page": page, "date": date.today().isoformat(), "saved_at": now().isoformat(),
            "counts": {"channels": len(store["channels"]), "videos": len(store["videos"]), "channels_with_normal": sum(1 for c in store["channels"].values() if c.get("median")),
                       "new_channels": len(new_ch), "new_videos": len(new_v), "rated_videos": len(rated)},
            "new_channels": [store["channels"][c]["name"] for c in new_ch][:20],
            "breakouts": [{k: v.get(k) for k in ("url", "title", "creator", "views", "normal", "ratio", "age_days", "seconds", "engagement", "subs")} for v in brk[:15]],
            "recent_breakouts": [{k: v.get(k) for k in ("url", "title", "creator", "views", "normal", "ratio", "age_days", "seconds")} for v in recent[:8]],
            "over_used_by_breakouts": over, "breakout_topics": [w for w, n in topics.most_common(10) if n >= 2], "n_breakouts": len(brk),
            "topic_counts": {w: n for w, n in topics.most_common(10) if n >= 2},
            "breakout_seconds": [v["seconds"] for v in brk if v.get("seconds")], "breakout_words": [len(re.findall(r"[a-z0-9']+", v["title"].lower())) for v in brk],
            "recipes": [r.get("format", "") for r in recipes][:6]}
    snap["trend"] = trend(page, snap)
    snap["improvements"] = improvements(page, snap)
    snap["avoid"] = avoid(page)
    return snap


def history(page: str) -> list[dict]:
    return [s for s in (_load(f, None) for f in sorted((_dir(page) / "history").glob("*.json"))) if s]


def trend(page: str, today_snap: dict) -> dict:
    """Features breakouts over-use in 3+ of the last 5 cycles = repeatedly successful; over-used in 2+ earlier cycles but in
    none of the last 3 = fading. Needs a few cycles of history; until then it says so."""
    past = [s for s in history(page) if s.get("date") != today_snap["date"]] + [today_snap]
    last5, last3, earlier = past[-5:], past[-3:], past[:-3]
    rep = [k for k in FEATURES if sum(k in s.get("over_used_by_breakouts", {}) for s in last5) >= 3]
    fade = [k for k in FEATURES if sum(k in s.get("over_used_by_breakouts", {}) for s in earlier) >= 2
            and not any(k in s.get("over_used_by_breakouts", {}) for s in last3)]
    tw = Counter(w for s in last5 for w in s.get("breakout_topics", []))
    old_tw = Counter(w for s in earlier for w in s.get("breakout_topics", []))
    return {"cycles": len(past), "repeatedly_successful": [FEATURES[k] for k in rep], "fading": [FEATURES[k] for k in fade],
            "lasting_topics": [w for w, n in tw.most_common(6) if n >= 3],
            "faded_topics": [w for w, n in old_tw.most_common(10) if n >= 2 and w not in tw][:5]}


# ------------------------------------------------------------------ our own recent videos (this channel only)
def ours(page: str, days: int = 30) -> list[dict]:
    """Our own published videos of this channel: title, length, lines (when the script is on main), created time."""
    from .research import TRENDS
    root = TRENDS.parents[1]
    out = []
    cut = (now() - timedelta(days=days)).isoformat()
    if page in ("acorn", "orbit"):
        for h in _load(root / page / "history.json", []):
            if page == "orbit":           # history 'date' = the day the episode was written (3:05 or 11:05 AM run)
                at, when = h.get("date") or "", (h.get("date") or "") + "T03:05:00"
            else:                         # Acorn: the 7:40 PM run writes the next day's episodes
                pub = (h.get("publish_at") or "")[:10]
                at = pub and (date.fromisoformat(pub) - timedelta(days=1)).isoformat()
                when = f"{at}T19:40:00" if at else ""
            if at and at >= cut[:10]:
                out.append({"job": f"{page}-{at}-{h.get('title', '')[:30]}", "title": h.get("title", ""), "created": when,
                            "topic": h.get("lesson") or h.get("idea") or "", "seconds": None, "lines": None,
                            "youtube_id": h.get("youtube") if isinstance(h.get("youtube"), str) else next(iter((h.get("youtube") or {}).values()), None)})
        return out
    for p in sorted((root / "output").glob("*/job.json")):
        j = _load(p, {})
        if j.get("brand") != page or not j.get("youtube_id") or j.get("cancelled") or (j.get("created") or "") < cut:
            continue
        s = _load(p.parent / "script.json", {})
        out.append({"job": p.parent.name, "title": j.get("title") or s.get("title", ""), "created": j.get("created", ""),
                    "topic": s.get("summary") or j.get("summary") or "", "seconds": j.get("duration_s"),
                    "lines": len(s.get("lines") or []) or None, "youtube_id": j.get("youtube_id")})
    return out


def _cc_pace(page: str) -> float | None:
    """Real cuts a minute in THIS channel's Creative Commons references (the same number reference.directions gives)."""
    try:
        from worker.learning import reference
        lib = reference.load(page)
    except Exception:  # noqa: BLE001
        return None
    xs = []
    for v in lib.get("videos", {}).values():
        e, d = (v.get("editing") or {}).get("hard_cuts"), v.get("duration_s")
        if v.get("source") == "cc" and v.get("role") != "footage" and isinstance(e, (int, float)) and d:
            xs.append(e / d * 60)
    return round(statistics.median(xs), 1) if xs else None


def improvements(page: str, snap: dict) -> list[dict]:
    """Three changes to test in the next videos, each from measured numbers with its evidence. 'check' is how
    worker/learning/applied.py later tells whether one of our videos used it."""
    mine = ours(page)
    cands = []
    have = [v for v in mine if v["seconds"]]
    shorts_share = sum(v["seconds"] <= 60 for v in have) / len(have) if have else None
    fixed = "short" if shorts_share is not None and shorts_share >= 0.9 else "long" if shorts_share is not None and shorts_share <= 0.1 else None
    for k, sh in sorted(snap["over_used_by_breakouts"].items(), key=lambda x: -(x[1]["breakouts"] - x[1]["all"])):
        if k in ("short", "long") and fixed and fixed != k:
            continue                      # the channel's established format comes first: never push a Shorts channel long
        if k in ("short", "long"):
            our = sum((0 < v["seconds"] <= 60) if k == "short" else (v["seconds"] >= 480) for v in have) / len(have) if have else None
        else:
            our = sum(feats({"title": v["title"]})[k] for v in mine) / len(mine) if mine else None
        if our is not None and our >= sh["breakouts"]:
            continue                      # we already do it at least as often
        cands.append({"id": k, "check": k, "text": f"Test {FEATURES[k]}",
                      "evidence": f"{sh['breakouts']:.0%} of competitor breakouts (3x+ their channel's normal) vs {sh['all']:.0%} of all tracked videos"
                                  + (f"; ours: {our:.0%} of the last {len(mine)}" if our is not None else "")})
    recent_titles = " ".join(v["title"].lower() + " " + v["topic"].lower() for v in mine)
    topics = []
    for w in snap["breakout_topics"]:
        if w not in recent_titles:
            n = snap.get("topic_counts", {}).get(w, 0)
            topics.append({"id": f"topic:{w}", "check": f"topic:{w}", "text": f"Test the word '{w}' in the title or topic, where it is true for the video (our own angle and facts)",
                           "evidence": f"'{w}' is in {n} of the {snap.get('n_breakouts', 0)} competitor breakouts; in none of our last {len(mine)} videos"})
    cands += topics[:1]
    secs = [x for x in snap.get("breakout_seconds", []) if (x <= 60) == (fixed != "long")] if fixed else []
    if len(secs) >= 4 and have:
        b, o = statistics.median(secs), statistics.median(v["seconds"] for v in have)
        if abs(o - b) / b >= 0.3:
            cands.append({"id": "length", "check": f"len:{b:.0f}", "text": f"Test a length near {b:.0f} s",
                          "evidence": f"median length of the {len(secs)} competitor breakouts in our format: {b:.0f} s; ours: {o:.0f} s"})
    tw = snap.get("breakout_words", [])
    if len(tw) >= 4 and mine:
        b, o = statistics.median(tw), statistics.median(len(re.findall(r"[a-z0-9']+", v["title"].lower())) for v in mine)
        if abs(o - b) >= 3:
            cands.append({"id": "title_words", "check": f"words:{b:.0f}", "text": f"Test titles of about {b:.0f} words",
                          "evidence": f"competitor breakouts' titles: median {b:.0f} words; ours: {o:.0f}"})
    pace = _cc_pace(page)
    paced = [v["lines"] / v["seconds"] * 60 for v in mine if v.get("lines") and v.get("seconds")]
    if pace and paced:
        ours_pace = statistics.median(paced)
        if 0.3 <= abs(ours_pace - pace) / pace and max(ours_pace, pace) / min(ours_pace, pace) < 2:   # a bigger gap is a different format, not a tweak
            cands.append({"id": "pace", "check": f"pace:{pace}", "text": f"Test about {max(1, round(pace))} lines (shots) a minute",
                          "evidence": f"this channel's Creative Commons references cut {pace:.1f} times a minute; our last {len(paced)} videos: {ours_pace:.1f} lines a minute"})
    ranked = cands + topics[1:2]          # a second keyword only fills a gap
    seen, out = set(), []
    for c in ranked:
        if c["id"] not in seen:
            seen.add(c["id"])
            out.append(c)
    return out[:3]


def avoid(page: str) -> dict:
    mine = ours(page, days=14)
    lens = [v["seconds"] for v in mine if v.get("seconds")]
    fmt = []
    del lens                              # our length is the channel's own format: never listed as a repeat to avoid
    opens = Counter(" ".join(re.findall(r"[a-z']+", v["title"].lower())[:1]) for v in mine if v["title"])
    fmt += [f"titles opening with '{w.capitalize()} ...': {n} of our last {len(mine)} - vary the opening" for w, n in opens.most_common(2) if w and n >= max(3, len(mine) // 2)]
    words_used = Counter(w for v in mine for w in set(words(v["title"])))
    fmt += [f"'{w}' is in {n} of our last {len(mine)} titles" for w, n in words_used.most_common(3) if n >= 3]
    return {"recent_titles": [v["title"] for v in mine][-10:], "formats": fmt}


def learned_queries(page: str, scored: list[dict]) -> list[str]:
    """New search phrases from breakout titles (2 words that recur in 3+ breakouts), so each cycle reaches new channels."""
    from .breakouts import QUERIES
    brk = [v for v in scored if v["ratio"] and v["ratio"] >= OUTLIER]
    pairs = Counter()
    for v in brk:
        w = words(v["title"])
        pairs.update({f"{a} {b}" for a, b in zip(w, w[1:])})
    have = {q.lower() for q in QUERIES.get(page, [])}
    return [p for p, n in pairs.most_common(10) if n >= 3 and p not in have][:3]


# ------------------------------------------------------------------ what the writer gets, and the daily report
def latest(page: str) -> dict | None:
    h = history(page)
    return h[-1] if h else None


def _x(r: float) -> str:
    return "100x+" if r > 100 else f"{r}x"


def text(page: str) -> str:
    """Appended to breakouts.text(page): this channel's competitor findings only. Empty until the first cycle."""
    s = latest(page)
    if not s or not (s["breakouts"] or s["improvements"]):
        return ""
    out = f"\nCOMPETITOR BREAKOUTS IN THIS CHANNEL'S NICHE (videos far above their OWN channel's normal, public YouTube data, {s['date']}):"
    for v in s["breakouts"][:5]:
        out += f"\n- \"{v['title'][:80]}\" ({v['creator']}): {_x(v['ratio'])} its channel's usual views, {v['age_days']} days old, {v.get('seconds') or '?'} s"
    if s["improvements"]:
        try:
            from worker.learning import applied
            eff = applied.effect(page)
        except Exception:  # noqa: BLE001
            eff = {}
        out += "\nIMPROVEMENTS TO TEST (measured; use one or two only where they fit this channel's own rules and style):"
        for i, c in enumerate(s["improvements"], 1):
            note = eff.get(c["id"], {}).get("note")
            out += f"\n{i}. {c['text']} - {c['evidence']}" + (f" [{note}]" if note else "")
    t = s.get("trend") or {}
    if t.get("repeatedly_successful"):
        out += "\nREPEATEDLY SUCCESSFUL in breakouts over recent cycles: " + "; ".join(t["repeatedly_successful"])
    if t.get("fading"):
        out += "\nFADING (no longer in breakouts): " + "; ".join(t["fading"])
    return out + "\nLearn the format only: never reuse their titles, words, characters, footage or music.\n"


def report(page: str, name: str = "") -> Path | None:
    s = latest(page)
    if not s:
        return None
    c = s["counts"]
    L = [f"# {name or page} - competitor research {s['date']}", "",
         "Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). "
         "Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.", "",
         "## New channels discovered", f"{c['new_channels']} today ({c['channels']} tracked in total)" + (": " + ", ".join(s["new_channels"][:12]) if s["new_channels"] else ""), "",
         "## New videos discovered", f"{c['new_videos']} today ({c['videos']} tracked in total)", "",
         "## Videos analysed",
         f"{c['rated_videos']} videos compared with their own channel's normal ({c['channels_with_normal']} channels have a measured normal: median of their last {BASELINE_N} uploads older than {MIN_AGE} days)", "",
         "## Most interesting findings"]
    for v in s["breakouts"][:5]:
        L.append(f"- [{v['title'][:80]}]({v['url']}) - {v['creator']}: {v['views']:,} views = {_x(v['ratio'])} their usual {v['normal']:,}; "
                 f"{v['age_days']} days old, {v.get('seconds') or '?'} s, engagement {v['engagement']:.2%}")
    for v in s["recent_breakouts"][:2]:
        if v["url"] not in {b["url"] for b in s["breakouts"][:5]}:
            L.append(f"- recent: [{v['title'][:80]}]({v['url']}) - {v['creator']}: {_x(v['ratio'])} their normal in {v['age_days']} days")
    for k, sh in s["over_used_by_breakouts"].items():
        L.append(f"- breakouts use {FEATURES[k]} more: {sh['breakouts']:.0%} vs {sh['all']:.0%} of all tracked videos")
    t = s.get("trend") or {}
    L.append(f"- history: {t.get('cycles', 1)} cycle(s) recorded" + (f"; repeatedly successful: {'; '.join(t['repeatedly_successful'])}" if t.get("repeatedly_successful") else "")
             + (f"; fading: {'; '.join(t['fading'])}" if t.get("fading") else "") + ("" if t.get("cycles", 1) >= 5 else " (trends need 5+ cycles)"))
    if not s["breakouts"]:
        L.append("- no breakout yet: channel normals are still being measured (a few channels a day)")
    L += ["", "## Three practical improvements to test"]
    L += [f"{i}. {x['text']} - {x['evidence']}" for i, x in enumerate(s["improvements"], 1)] or ["- not enough measured data yet"]
    try:
        from worker.learning import applied
        eff = applied.effect(page)
    except Exception:  # noqa: BLE001
        eff = {}
    if eff:
        L += ["", "## Recommendations our videos used"] + [f"- {k}: {v['note']}" for k, v in eff.items()]
    a = s.get("avoid") or {}
    L += ["", "## Topics and formats to avoid repeating"] + [f"- {x}" for x in a.get("formats", [])] \
        + ([f"- recent titles: {' | '.join(t[:50] for t in a.get('recent_titles', [])[-6:])}"] if a.get("recent_titles") else []) \
        + ([f"- topics that faded from breakouts: {', '.join(t['faded_topics'])}"] if t.get("faded_topics") else [])
    if len(L) and L[-1] == "## Topics and formats to avoid repeating":
        L.append("- nothing repeated in the last 14 days")
    f = _dir(page) / "reports" / f"{s['date']}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f

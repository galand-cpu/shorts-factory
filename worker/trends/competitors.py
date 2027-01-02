"""YouTube competitor research per channel: who is new in the niche and which recent videos YouTube reports the most
views for ($0, read-only, public data), reworked 2027-01-02 against the YouTube API Services Developer Policies:

- III.E.4 (storage): every statistic is stored with the date YouTube reported it and deleted, with its video, when the
  daily search has not refreshed it within 30 days; dated snapshots are kept 30 days only.
- III.E.4.h (no new or derived metrics): nothing is computed from YouTube's numbers - no channel medians, views/median
  ratios, views per day, engagement rates or growth between snapshots. Videos are listed by the view count YouTube
  reported; what we compare is metadata (title features, length) and our own channel's videos.
- III.E.2 (no combining across content owners into new data): each listed video keeps its own reported figures.
- III.D.1.c (one project per API client): this module makes no API calls of its own (0 units); the factory's existing
  search/refresh (worker/trends/breakouts.py) stays inside its research ceiling in the same project as the factory.

Three kinds of information are kept apart in the reports and the writer block: YouTube performance (reported counts),
signals (metadata counts, suggestions to test, not proof) and what is not available (retention, click-through, watch
time, impressions: private analytics of other creators are never accessible). Other creators' videos are never
downloaded, so nothing here is about their visuals, narration or music.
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

PAGE_UNITS = 0           # this module itself makes no YouTube API calls
RETAIN_DAYS = 30         # YouTube Developer Policies III.E.4: public statistics stored at most 30 days, then refreshed or deleted
KEEP_SNAPSHOTS = RETAIN_DAYS
TOP_N = 15               # most-viewed recent niche videos listed, by the view count YouTube reported (no derived metric)
RECENT_DAYS = 90         # 'recent' = uploaded in the last 90 days
NOT_AVAILABLE = ["retention / average view duration", "click-through rate", "impressions", "watch time", "traffic sources",
                 "any other creator's private YouTube Analytics"]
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


def purge(page: str, store: dict, today: date) -> int:
    """Policy III.E.4: every stored statistic is at most RETAIN_DAYS old. A video or channel not refreshed (seen again by
    the daily search) within that window is deleted with all its data; so are dated snapshots older than the window."""
    old = (today - timedelta(days=RETAIN_DAYS)).isoformat()
    gone = [k for k, v in store["videos"].items() if (v.get("last_seen") or "") < old]
    for k in gone:
        del store["videos"][k]
    for c in [c for c, ch in store["channels"].items() if (ch.get("last_seen") or "") < old]:
        del store["channels"][c]
    for ch in store["channels"].values():
        ch["videos"] = [k for k in ch.get("videos", []) if k in store["videos"]]
        for k in ("median", "n", "checked", "normal_from", "uploads_per_30d", "feed_failed"):     # derived numbers from the old design
            ch.pop(k, None)
    store["cycles"] = [c for c in store.get("cycles", []) if c["date"] >= old]
    for f in (_dir(page) / "history").glob("*.json"):
        if f.stem < old:
            f.unlink()
    return len(gone)


def update(page: str, yt, research, videos: list[dict], ceiling: int, recipes: list[dict] | None = None, get=None) -> list[str]:
    """Called by breakouts.run after its searches and refresh. Records what YouTube reported today (no extra API calls:
    0 units), deletes anything older than 30 days, saves a dated snapshot. yt/research/ceiling/get are kept for the caller."""
    log: list[str] = []
    f = _dir(page) / "competitors.json"
    store = _load(f, {"channels": {}, "videos": {}, "queries": []})
    today = date.today()
    t = today.isoformat()
    new_ch, new_v = [], []
    for v in videos:
        if not v.get("url") or not v.get("channel_id"):
            continue
        k = _vid(v["url"])
        rec = store["videos"].get(k)
        if rec is None:
            rec = store["videos"][k] = {"first_seen": t}
            new_v.append(k)
        rec.update(url=v["url"], title=v["title"], channel_id=v["channel_id"], creator=v.get("creator", ""), date=v.get("date"),
                   seconds=v.get("seconds", 0), views=v.get("views", 0), likes=v.get("likes", 0), comments=v.get("comments", 0),
                   reported_on=t, last_seen=t, window=v.get("window", rec.get("window", "2 years")))
        ch = store["channels"].get(v["channel_id"])
        if ch is None:
            ch = store["channels"][v["channel_id"]] = {"name": v.get("creator", ""), "first_seen": t, "videos": []}
            new_ch.append(v["channel_id"])
        ch["last_seen"] = t
        if k not in ch["videos"]:
            ch["videos"] = (ch["videos"] + [k])[-40:]
        if v.get("subs"):
            ch["subs"], ch["subs_reported_on"] = v["subs"], t
    store.setdefault("cycles", []).append({"date": t, "new_channels": new_ch, "new_videos": new_v})
    store["cycles"] = [c for i, c in enumerate(store["cycles"]) if c["date"] != t or i == len(store["cycles"]) - 1]
    gone = purge(page, store, today)
    _save(f, store)
    log.append(f"competitors: {len(new_ch)} new channel(s), {len(new_v)} new video(s) today; {len(store['channels'])} channels tracked; "
               f"{gone} video(s) not refreshed in {RETAIN_DAYS} days deleted")
    snap = snapshot(page, store, recipes or [], new_ch, new_v)
    _save(_dir(page) / "history" / f"{t}.json", snap)
    store["queries"] = learned_queries(page, snap)
    _save(f, store)
    log.append(f"competitors: {len(snap['youtube_reported'])} most-viewed recent niche videos listed (views as YouTube reported them); "
               f"{len(snap['improvements'])} improvements to test; 0 YouTube units used by this module")
    return log


def top(store: dict, today: date | None = None) -> list[dict]:
    """The most-viewed videos uploaded in the last RECENT_DAYS, by the view count YouTube reported - nothing computed."""
    today = today or date.today()
    cut = (today - timedelta(days=RECENT_DAYS)).isoformat()
    rows = [{**v, "id": k} for k, v in store["videos"].items() if (v.get("date") or "") >= cut and v.get("reported_on")]
    return sorted(rows, key=lambda v: -int(v.get("views") or 0))[:TOP_N]


def snapshot(page: str, store: dict, recipes: list[dict], new_ch: list[str], new_v: list[str]) -> dict:
    tops = top(store)
    counts = {k: sum(feats(v)[k] for v in tops) for k in FEATURES}
    topics = Counter(w for v in tops for w in set(words(v["title"])))
    snap = {"page": page, "date": date.today().isoformat(), "saved_at": now().isoformat(),
            "counts": {"channels": len(store["channels"]), "videos": len(store["videos"]), "new_channels": len(new_ch), "new_videos": len(new_v)},
            "new_channels": [store["channels"][c]["name"] for c in new_ch if c in store["channels"]][:20],
            "youtube_reported": [{k: v.get(k) for k in ("url", "title", "creator", "views", "likes", "comments", "reported_on", "date", "seconds")} for v in tops],
            "signals": {"what": f"counts of title/length features among the {len(tops)} videos above - metadata, not a YouTube metric",
                        "features": {k: n for k, n in counts.items() if n}, "n": len(tops),
                        "topics": {w: n for w, n in topics.most_common(10) if n >= 2},
                        "seconds": [v["seconds"] for v in tops if v.get("seconds")],
                        "title_words": [len(re.findall(r"[a-z0-9']+", v["title"].lower())) for v in tops]},
            "not_available": NOT_AVAILABLE, "recipes": [r.get("format", "") for r in recipes][:6]}
    snap["improvements"] = improvements(page, snap)
    snap["avoid"] = avoid(page)
    return snap


def history(page: str) -> list[dict]:
    return [s for s in (_load(f, None) for f in sorted((_dir(page) / "history").glob("*.json"))) if s]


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
    """Up to three changes to test, each with its evidence: how often a title/length feature appears among the most-viewed
    recent niche videos (views as YouTube reported them) next to how often our own recent videos use it. A signal to
    test, not proof. 'check' is how worker/learning/applied.py later tells whether one of our videos used it."""
    mine = ours(page)
    sig = snap["signals"]
    n = sig["n"]
    cands = []
    if n < 5:
        return []
    have = [v for v in mine if v["seconds"]]
    shorts_share = sum(v["seconds"] <= 60 for v in have) / len(have) if have else None
    fixed = "short" if shorts_share is not None and shorts_share >= 0.9 else "long" if shorts_share is not None and shorts_share <= 0.1 else None
    for k, c in sorted(sig["features"].items(), key=lambda x: -x[1]):
        if c / n < 0.5 or (k in ("short", "long") and fixed and fixed != k):
            continue                      # the channel's established format comes first: never push a Shorts channel long
        if k in ("short", "long"):
            our = sum((0 < v["seconds"] <= 60) if k == "short" else (v["seconds"] >= 480) for v in have) / len(have) if have else None
        else:
            our = sum(feats({"title": v["title"]})[k] for v in mine) / len(mine) if mine else None
        if our is not None and our >= c / n:
            continue
        cands.append({"id": k, "check": k, "text": f"Test {FEATURES[k]}",
                      "evidence": f"{c} of the {n} most-viewed recent niche videos (views as reported by YouTube on {snap['date']}) have {FEATURES[k]}"
                                  + (f"; ours: {our:.0%} of our last {len(mine)}" if our is not None else "") + " - a signal to test, not proof"})
    recent_titles = " ".join(v["title"].lower() + " " + v["topic"].lower() for v in mine)
    topics = [{"id": f"topic:{w}", "check": f"topic:{w}", "text": f"Test the word '{w}' in the title or topic, where it is true for the video (our own angle and facts)",
               "evidence": f"'{w}' is in {c} of the {n} most-viewed recent niche videos; in none of our last {len(mine)} videos"}
              for w, c in sig["topics"].items() if w not in recent_titles]
    cands += topics[:1]
    secs = [x for x in sig["seconds"] if (x <= 60) == (fixed != "long")] if fixed else []
    if len(secs) >= 4 and have:
        b, o = sorted(secs)[len(secs) // 2], sorted(v["seconds"] for v in have)[len(have) // 2]
        if abs(o - b) / b >= 0.3:
            cands.append({"id": "length", "check": f"len:{b:.0f}", "text": f"Test a length near {b:.0f} s",
                          "evidence": f"the middle length of the {len(secs)} most-viewed recent niche videos in our format is {b:.0f} s; ours: {o:.0f} s"})
    pace = _cc_pace(page)
    paced = [v["lines"] / v["seconds"] * 60 for v in mine if v.get("lines") and v.get("seconds")]
    if pace and paced:
        ours_pace = statistics.median(paced)
        if 0.3 <= abs(ours_pace - pace) / pace and max(ours_pace, pace) / min(ours_pace, pace) < 2:
            cands.append({"id": "pace", "check": f"pace:{pace}", "text": f"Test about {max(1, round(pace))} lines (shots) a minute",
                          "evidence": f"this channel's Creative Commons references (video understanding, not YouTube data) cut {pace:.1f} times a minute; ours: {ours_pace:.1f}"})
    seen, out = set(), []
    for c in cands + topics[1:2]:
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


def learned_queries(page: str, snap: dict) -> list[str]:
    """New search phrases: 2 words that recur in 3+ of the most-viewed recent niche titles, so each cycle reaches new channels."""
    from .breakouts import QUERIES
    pairs = Counter()
    for v in snap["youtube_reported"]:
        w = words(v["title"])
        pairs.update({f"{a} {b}" for a, b in zip(w, w[1:])})
    have = {q.lower() for q in QUERIES.get(page, [])}
    return [p for p, n in pairs.most_common(10) if n >= 3 and p not in have][:3]


# ------------------------------------------------------------------ what the writer gets, and the daily report
def latest(page: str) -> dict | None:
    h = history(page)
    return h[-1] if h else None


def text(page: str) -> str:
    """Appended to breakouts.text(page): this channel's competitor findings only. Empty until the first cycle."""
    s = latest(page)
    if not s or not (s.get("youtube_reported") or s.get("improvements")):
        return ""
    out = (f"\nMOST-VIEWED RECENT VIDEOS IN THIS CHANNEL'S NICHE (YouTube performance: public view counts exactly as YouTube reported them on "
           f"{s['date']}; retention, click-through and watch time are NOT available):")
    for v in s["youtube_reported"][:5]:
        out += f"\n- \"{v['title'][:80]}\" ({v['creator']}): {int(v['views'] or 0):,} views, uploaded {v.get('date') or '?'}, {v.get('seconds') or '?'} s"
    if s["improvements"]:
        try:
            from worker.learning import applied
            eff = applied.effect(page)
        except Exception:  # noqa: BLE001
            eff = {}
        out += "\nIMPROVEMENTS TO TEST (signals from titles and lengths, not proof; use one or two only where they fit this channel's own rules and style):"
        for i, c in enumerate(s["improvements"], 1):
            note = eff.get(c["id"], {}).get("note")
            out += f"\n{i}. {c['text']} - {c['evidence']}" + (f" [{note}]" if note else "")
    return out + "\nLearn the format only: never reuse their titles, words, characters, footage or music.\n"


def report(page: str, name: str = "") -> Path | None:
    s = latest(page)
    if not s:
        return None
    c = s["counts"]
    L = [f"# {name or page} - competitor research {s['date']}", "",
         "Three kinds of information, kept apart:",
         "- **YouTube performance (reported):** public view, like and comment counts exactly as the YouTube Data API returned them, with the date. "
         f"Nothing is computed from them (no ratios, averages or growth rates - YouTube's policies forbid derived metrics), and nothing is kept longer than {RETAIN_DAYS} days.",
         "- **Signals (metadata):** counts of title and length features among those videos. They suggest what to test; they prove nothing.",
         "- **Not available:** " + ", ".join(s.get("not_available", NOT_AVAILABLE)) + ".", "",
         "Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.", "",
         "## New channels discovered", f"{c['new_channels']} today ({c['channels']} tracked, each refreshed within {RETAIN_DAYS} days)" + (": " + ", ".join(s["new_channels"][:12]) if s["new_channels"] else ""), "",
         "## New videos discovered", f"{c['new_videos']} today ({c['videos']} tracked in total)", "",
         f"## YouTube performance: most-viewed videos uploaded in the last {RECENT_DAYS} days (as reported)"]
    for v in s["youtube_reported"][:8]:
        L.append(f"- [{v['title'][:80]}]({v['url']}) - {v['creator']}: {int(v['views'] or 0):,} views, {int(v.get('likes') or 0):,} likes, "
                 f"{int(v.get('comments') or 0):,} comments (reported {v.get('reported_on')}); uploaded {v.get('date') or '?'}, {v.get('seconds') or '?'} s")
    if not s["youtube_reported"]:
        L.append("- none yet")
    sig = s.get("signals") or {}
    L += ["", "## Signals (metadata, not performance)"]
    L += [f"- {n} of the {sig.get('n', 0)} have {FEATURES[k]}" for k, n in sorted((sig.get("features") or {}).items(), key=lambda x: -x[1])] or ["- not enough videos yet"]
    L += ["", "## Three practical improvements to test"]
    L += [f"{i}. {x['text']} - {x['evidence']}" for i, x in enumerate(s["improvements"], 1)] or ["- not enough data yet"]
    try:
        from worker.learning import applied
        eff = applied.effect(page)
    except Exception:  # noqa: BLE001
        eff = {}
    if eff:
        L += ["", "## Recommendations our videos used (our own channel's results)"] + [f"- {k}: {v['note']}" for k, v in eff.items()]
    a = s.get("avoid") or {}
    L += ["", "## Topics and formats to avoid repeating"] + [f"- {x}" for x in a.get("formats", [])] \
        + ([f"- recent titles: {' | '.join(t[:50] for t in a.get('recent_titles', [])[-6:])}"] if a.get("recent_titles") else [])
    if L[-1] == "## Topics and formats to avoid repeating":
        L.append("- nothing repeated in the last 14 days")
    f = _dir(page) / "reports" / f"{s['date']}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f

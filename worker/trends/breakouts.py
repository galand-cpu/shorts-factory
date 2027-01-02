"""What makes videos in our niche pass 1 MILLION views - learned from public YouTube data ($0, read-only).

Owner 2026-12-28: "copy a series of videos from anyone's page that get over 1 million views". Copying someone's videos or
music is copyright infringement (strikes, takedowns, no monetization) and breaks the owner's own rule, so this module
learns the FORMAT instead and the writers make originals:

1. Find: the free YouTube Data API's most-viewed search for the niche (any channel, not only pages we follow), last 2 years.
   Videos with 1,000,000+ views form the library (kept and refreshed); the same searches' videos under 1M are the contrast.
2. Measure (real numbers): length, Shorts share, title features (number, question, "you", "why/how", word count),
   and SERIES: a channel with 3+ million-view videos in the library has a repeatable format.
3. Explain (labelled AI ESTIMATE): the free AI turns the measured differences + titles into recipes. Each recipe must cite
   library videos; any recipe citing a video that is not in the library is dropped. No frames, audio or scripts are read,
   so the reasons are never about visuals or music.
4. Use: text(page) goes into the writers' prompts with a hard rule: use the format, never their titles, words,
   characters, footage or music.
Output: data/research/<page>/breakouts.json
"""
from __future__ import annotations

import json
import re
import statistics
from datetime import date, datetime, timedelta, timezone
from pathlib import Path



def _data() -> Path:
    """The same folder as the daily research (worker/trends/research.DATA), so tests that move it move this too."""
    from . import research
    return research.DATA
MILLION = 1_000_000
THRESHOLD = {"cpf": 250_000}      # industrial videos rarely pass 1M: CanPolymer's library starts at 250K views
EVERY_DAYS = 3          # a page is re-studied every 3 days (each search costs 100 of the project's free 10,000 daily units)
PER_RUN = 3             # searches per study; the page's queries are taken in turn so all of them get used
EXTRA_UNITS = 900       # on top of the daily research cap (worker/trends/research.py), still far below the free quota
QUERIES = {
    "mot": ["stick figure motivation animation", "motivational animation short", "never give up animation", "discipline motivation animation",
            "minimalist motivation short film", "self improvement animation"],
    "cpf": ["plastic injection molding process", "how plastic pellets are made", "plastic resin manufacturing", "plastic recycling factory",
            "blow molding machine", "polypropylene production", "plastic extrusion process"],
    "lab": ["science explained animation", "how the brain works animation", "weird science facts", "biology explained animation",
            "physics explained simply", "science experiment explained"],
    "tmrw": ["future technology explained", "how ai works explained", "future of space travel", "technology that will change the world",
             "future cities explained", "new energy technology explained"],
    "orbit": ["space cartoon for kids", "kids space adventure animation", "3d cartoon for kids learning", "solar system song for kids",
              "rocket cartoon for kids", "planets for kids animation"],
    "acorn": ["preschool cartoon animals", "toddler learning cartoon", "gentle cartoon for toddlers", "animal friends cartoon for kids",
              "learning videos for toddlers", "nursery cartoon episode"],
    "ntm": ["dark psychology", "dark psychology tricks", "manipulation tactics", "how to spot a manipulator", "psychology facts manipulation",
            "body language psychology", "social psychology experiment", "dark psychology animation"],
}


def _load(f: Path, default):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _save(f: Path, x) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


def features(title: str) -> dict:
    t = title.lower()
    w = re.findall(r"[a-z0-9']+", t)
    return {"number": bool(re.search(r"\d", title)), "question": "?" in title, "you": bool({"you", "your", "you're"} & set(w)),
            "why_how": bool({"why", "how"} & set(w[:3])), "words": len(w), "caps": sum(1 for x in title.split() if len(x) > 2 and x.isupper()) > 0}


def _share(vs: list[dict], k: str) -> float:
    return round(sum(1 for v in vs if features(v["title"])[k]) / len(vs), 2) if vs else 0.0


def measure(lib: list[dict], under: list[dict]) -> list[str]:
    """Plain measured differences between million-view videos and the same searches' videos under 1M."""
    if not lib:
        return []
    out = [f"{len(lib)} top videos (median {statistics.median(v['views'] for v in lib):,.0f}); compared with {len(under)} under 1M from the same searches"]
    secs = [v["seconds"] for v in lib if v.get("seconds")]
    if secs:
        out.append(f"length: median {statistics.median(secs):.0f} s on 1M+ videos; {sum(s <= 60 for s in secs)} of {len(secs)} are 60 s or shorter"
                   + (f" (under 1M: median {statistics.median(v['seconds'] for v in under if v.get('seconds')):.0f} s)" if any(v.get('seconds') for v in under) else ""))
    for k, label in (("number", "a number in the title"), ("question", "a question in the title"), ("you", '"you/your" in the title'),
                     ("why_how", 'the title starts with "why/how"'), ("caps", "a word in CAPITALS")):
        out.append(f"{label}: {_share(lib, k):.0%} of 1M+ vs {_share(under, k):.0%} under 1M")
    out.append(f"title words: median {statistics.median(features(v['title'])['words'] for v in lib):.0f} on 1M+"
               + (f" vs {statistics.median(features(v['title'])['words'] for v in under):.0f} under 1M" if under else ""))
    by = {}
    for v in lib:
        by.setdefault(v["creator"], []).append(v)
    series = sorted(((c, vs) for c, vs in by.items() if len(vs) >= 3), key=lambda x: -len(x[1]))
    for c, vs in series[:4]:
        out.append(f"SERIES: {c} has {len(vs)} million-view videos in the library (a repeatable format), e.g. " + " | ".join(v["title"][:60] for v in vs[:3]))
    return out


RECENT_DAYS = 30        # the last search of each study looks at the last 30 days only, so new breakouts are not missed


def ceiling(research) -> int:
    """All research YouTube calls together stay under this (unchanged since 2026-12-28); the rest of the project's free
    10,000 daily units is left for uploads (1,600 each)."""
    return research.YT_UNITS_PER_DAY + EXTRA_UNITS


def _search(yt, research, q: str, days: int = 730) -> list[dict]:
    if research._units() + 101 > ceiling(research):
        raise research.Skip("YouTube units for today are used up")
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    s = yt.search().list(part="snippet", q=q, type="video", order="viewCount", maxResults=25, publishedAfter=after, relevanceLanguage="en").execute()
    research._units(100)
    ids = [i["id"]["videoId"] for i in s.get("items", [])]
    if not ids:
        return []
    v = yt.videos().list(part="statistics,snippet,contentDetails", id=",".join(ids)).execute()
    research._units(1)
    out = []
    for x in v.get("items", []):
        st, sn = x.get("statistics", {}), x["snippet"]
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", x.get("contentDetails", {}).get("duration", ""))
        secs = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0
        out.append({"url": f"https://www.youtube.com/watch?v={x['id']}", "title": sn["title"], "creator": sn["channelTitle"], "channel_id": sn["channelId"],
                    "date": sn["publishedAt"][:10], "seconds": secs, "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                    "comments": int(st.get("commentCount", 0)), "query": q, "seen": date.today().isoformat(),
                    "window": "last 30 days" if days <= RECENT_DAYS else "2 years",
                    "thumb": ((sn.get("thumbnails") or {}).get("high") or (sn.get("thumbnails") or {}).get("medium") or {}).get("url")})
    return out


def recipes(page: str, prof: dict, lib: list[dict], measured: list[str], ask) -> list[dict]:
    if not lib or not ask:
        return []
    urls = {v["url"] for v in lib}
    lines = [f"{v['url']} | {v['views']:,} views | {v['seconds']} s | {v['creator']} | {v['title'][:110]}" for v in sorted(lib, key=lambda v: -v["views"])[:40]]
    STR = {"type": "STRING"}
    schema = {"type": "OBJECT", "required": ["recipes"], "properties": {"recipes": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["format", "why", "apply", "evidence"],
              "properties": {"format": STR, "why": STR, "apply": STR, "evidence": {"type": "ARRAY", "items": STR}}}}}}
    raw = ask({"contents": [{"parts": [{"text": f"""You study why videos pass 1 million views, for the page "{prof.get('name', page)}" ({prof.get('niche', '')}: {prof.get('sub_niche', '')}).
MEASURED (real numbers from the YouTube Data API):
- """ + "\n- ".join(measured) + """
MILLION-VIEW VIDEOS (url | views | length | channel | title):
""" + "\n".join(lines) + """

Write 3-6 RECIPES: repeatable FORMATS these videos share (structure, hook type, length, series idea, title pattern) that an ORIGINAL video could use.
Rules: only what the numbers and titles support (you cannot see the videos or hear the audio: never claim anything about visuals or music);
each recipe cites 2+ urls from the list as evidence; "apply" says how OUR page uses the format with its own ideas, words and characters.
Never suggest copying a title, script, character, footage or music."""}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json", "responseSchema": schema}})
    out = []
    for r in json.loads(raw).get("recipes", [])[:6]:
        ev = [u for u in r.get("evidence", []) if u in urls]
        if len(ev) >= 2:      # a recipe must rest on videos that are really in the library
            out.append({**{k: str(r[k]).strip() for k in ("format", "why", "apply")}, "evidence": ev[:5], "label": "AI ESTIMATE from titles + measured numbers"})
    return out


def refresh(yt, research, lib: list[dict]) -> dict:
    """Daily, cheap (1 unit per 50 videos/channels): new view counts for the library and the creators' subscriber counts."""
    today = date.today().isoformat()
    for i in range(0, min(len(lib), 100), 50):
        part = lib[i:i + 50]
        if research._units() + 1 > ceiling(research):
            break
        got = yt.videos().list(part="statistics", id=",".join(v["url"].split("v=")[1] for v in part)).execute()
        research._units(1)
        by = {x["id"]: x.get("statistics", {}) for x in got.get("items", [])}
        for v in part:
            st = by.get(v["url"].split("v=")[1])
            if st:
                v.update(views=int(st.get("viewCount", v["views"])), likes=int(st.get("likeCount", v.get("likes", 0))), comments=int(st.get("commentCount", v.get("comments", 0))))
                v["snaps"] = [x for x in v.get("snaps", []) if x["d"] != today][-29:] + [{"d": today, "v": v["views"]}]
    subs = {}
    ch = sorted({v["channel_id"] for v in lib})[:100]
    for i in range(0, len(ch), 50):
        if research._units() + 1 > ceiling(research):
            break
        r = yt.channels().list(part="statistics", id=",".join(ch[i:i + 50])).execute()
        research._units(1)
        for x in r.get("items", []):
            st = x.get("statistics", {})
            if not st.get("hiddenSubscriberCount"):
                subs[x["id"]] = int(st.get("subscriberCount", 0))
    return subs


def signals(v: dict, subs: dict) -> dict:
    age = max(1, (date.today() - date.fromisoformat(v["date"])).days)
    sn = v.get("snaps", [])
    recent = None
    if len(sn) >= 2:
        d = (date.fromisoformat(sn[-1]["d"]) - date.fromisoformat(sn[0]["d"])).days
        recent = round((sn[-1]["v"] - sn[0]["v"]) / d) if d else None
    s = subs.get(v["channel_id"]) or v.get("subs")
    return {"age_days": age, "views_per_day": round(v["views"] / age), "recent_per_day": recent,
            "engagement": round((v.get("likes", 0) + v.get("comments", 0)) / max(1, v["views"]), 4),
            "subs": s, "views_per_sub": round(v["views"] / s, 1) if s else None}


def rankings(lib: list[dict]) -> dict:
    """Separate lists, because the most-viewed video is not automatically the best evidence."""
    def top(key, rows, n=10):
        rows = [v for v in rows if v["sig"].get(key) is not None]
        return [{"url": v["url"], "title": v["title"], "creator": v["creator"], "value": v["sig"][key]} for v in sorted(rows, key=lambda v: -v["sig"][key])[:n]]
    return {"lifetime_views": [{"url": v["url"], "title": v["title"], "creator": v["creator"], "value": v["views"]} for v in lib[:10]],
            "fastest_now": top("recent_per_day", lib) or top("views_per_day", lib),
            "views_per_day": top("views_per_day", lib),
            "engagement": top("engagement", lib),
            "beats_audience_size": top("views_per_sub", lib),
            "small_creators": top("views_per_sub", [v for v in lib if (v["sig"].get("subs") or 10**9) < 100_000])}


def thumbs(lib: list[dict], n: int = 10) -> list[str]:
    """OpenCV numbers on the public thumbnails of the top videos (measured, nothing copied or kept)."""
    import cv2
    import numpy as np
    import requests
    rows = []
    for v in lib[:n]:
        if not v.get("thumb"):
            continue
        try:
            img = cv2.imdecode(np.frombuffer(requests.get(v["thumb"], timeout=15).content, np.uint8), cv2.IMREAD_COLOR)
        except Exception:  # noqa: BLE001
            continue
        if img is None:
            continue
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        b, gg, r = [img[..., k].astype("float32") for k in range(3)]
        rg, yb = np.abs(r - gg), np.abs(0.5 * (r + gg) - b)
        faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(g, 1.1, 5, minSize=(30, 30))
        rows.append({"bright": float(g.mean()), "colour": float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + .3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)),
                     "face": len(faces) > 0, "edges": float((cv2.Canny(g, 100, 200) > 0).mean())})
    if not rows:
        return []
    m = lambda k: sum(x[k] for x in rows) / len(rows)  # noqa: E731
    return [f"thumbnails of the top {len(rows)} videos (OpenCV): brightness {m('bright'):.0f}/255, colourfulness {m('colour'):.0f}, "
            f"a detectable face in {sum(x['face'] for x in rows)} of {len(rows)}, edge density {m('edges'):.2f} (higher = more text/detail)"]


def run(page: str, prof: dict, yt, ask=None, force: bool = False, search: bool = True) -> list[str]:
    """Every day: refresh the library's numbers and rankings (cheap). Every EVERY_DAYS: new searches + new recipes."""
    from . import research
    if page not in QUERIES:
        return []
    f = _data() / page / "breakouts.json"
    old = _load(f, {})
    bar = THRESHOLD.get(page, MILLION)
    due = search and (force or not old.get("date") or (date.today() - date.fromisoformat(old["date"])).days >= EVERY_DAYS)
    from . import competitors
    qs = QUERIES[page] + [q for q in competitors._load(_data() / page / "competitors.json", {}).get("queries", []) if q not in QUERIES[page]]
    start = int(old.get("next_query", 0)) % len(qs)
    lib = {v["url"]: v for v in old.get("library", [])}
    under = {v["url"]: v for v in old.get("under", [])}
    log = []
    if due:
        for i, q in enumerate([qs[(start + i) % len(qs)] for i in range(PER_RUN)]):
            try:
                got = _search(yt, research, q, days=RECENT_DAYS if i == PER_RUN - 1 else 730)
            except research.Skip as e:
                log.append(f"top-video study: {e}")
                break
            for v in got:
                v = {**lib.get(v["url"], {}), **under.get(v["url"], {}), **v}
                (lib if v["views"] >= bar else under)[v["url"]] = v
            log.append(f"top-video study '{q}'" + (f" (last {RECENT_DAYS} days)" if i == PER_RUN - 1 else "")
                       + f": {sum(v['views'] >= bar for v in got)} of {len(got)} videos have {bar:,}+ views")
    for e in _load(sorted((_data() / page / "evidence").glob("*.json"))[-1], []) if (_data() / page / "evidence").exists() and list((_data() / page / "evidence").glob("*.json")) else []:
        if e.get("source") == "youtube" and e.get("url") not in lib and e.get("metrics", {}).get("viewCount", bar) < bar:
            under[e["url"]] = {"url": e["url"], "title": e["title"], "creator": e.get("creator", ""), "channel_id": e.get("channel_id", ""), "date": e.get("date") or date.today().isoformat(),
                               "seconds": e.get("seconds", 0), "views": e["metrics"]["viewCount"], "likes": e["metrics"].get("likeCount", 0), "comments": e["metrics"].get("commentCount", 0)}
    lib_l = sorted(lib.values(), key=lambda v: -v["views"])[:80]
    under_l = sorted(under.values(), key=lambda v: -v["views"])[:120]
    try:
        subs = refresh(yt, research, lib_l)
    except Exception as e:  # noqa: BLE001 - yesterday's numbers stay
        subs = {}
        log.append(f"top-video refresh failed: {type(e).__name__}: {str(e)[:100]}")
    for v in lib_l:
        if subs.get(v["channel_id"]):
            v["subs"] = subs[v["channel_id"]]
        v["sig"] = signals(v, subs)
    ranks = rankings(lib_l)
    measured = measure(lib_l, under_l)
    if due:
        try:
            measured += thumbs(lib_l)
        except Exception as e:  # noqa: BLE001
            log.append(f"thumbnail check skipped: {type(e).__name__}")
    else:
        measured += [m for m in old.get("measured", []) if m.startswith("thumbnails")]
    rec = old.get("recipes", [])
    if due:
        try:
            rec = recipes(page, prof, lib_l, measured, ask) or rec
        except Exception as e:  # noqa: BLE001 - the measured numbers are still saved; last recipes stay
            log.append(f"top-video study: recipes not updated ({type(e).__name__}: {str(e)[:100]})")
    _save(f, {"date": date.today().isoformat() if due else old.get("date"), "refreshed": date.today().isoformat(), "threshold": bar,
              "next_query": (start + PER_RUN) % len(qs) if due else start, "measured": measured, "recipes": rec, "rankings": ranks,
              "library": lib_l, "under": under_l, "note": "public YouTube data; recipes are AI estimates; formats only, never copied content"})
    try:        # competitor discovery, reported figures (30-day retention), improvements, applied check, report - never breaks the study
        log.extend(competitors.update(page, yt, research, lib_l + under_l, ceiling(research), rec))
        from worker.learning import applied
        log.extend(applied.record(page))
        r = competitors.report(page, prof.get("name") or competitors.NAMES.get(page, page))
        if r:
            log.append(f"competitors: report {r.name} written")
    except Exception as e:  # noqa: BLE001
        log.append(f"competitors: skipped ({type(e).__name__}: {str(e)[:120]})")
    log.append(f"top-video study: {len(lib_l)} videos with {bar:,}+ views ranked 6 ways, {len(rec)} recipes" + ("" if due else " (numbers refreshed; new searches every 3 days)"))
    return log


def text(page: str) -> str:
    """The block the writers get. Empty when no study exists yet."""
    d = _load(_data() / page / "breakouts.json", {})
    if not d.get("measured"):
        return ""
    out = "\nFORMATS BEHIND 1M+ VIEW VIDEOS IN THIS NICHE (public YouTube data, measured " + d["date"] + "):\n- " + "\n- ".join(d["measured"][:9])
    for r in d.get("recipes", [])[:5]:
        out += f"\n* RECIPE ({r['label']}): {r['format']} WHY: {r['why']} HOW WE USE IT: {r['apply']}"
    try:
        from . import competitors
        comp = competitors.text(page)
    except Exception:  # noqa: BLE001 - the writer still gets the study above
        comp = ""
    return out + ("\nUse these FORMATS. Never reuse their titles, sentences, characters, footage or music; "
                  "a title almost the same as one of theirs is rejected.\n") + comp + follow_text(page)


FOLLOW_TOP = 12        # the model video is picked from the niche's 12 most-viewed


def model_video(page: str, today: str | None = None) -> dict | None:
    """Owner 2026-12-30: 'look at what videos with millions of views are doing and copy them but just not 100%'.
    Picks one of the niche's most-viewed videos (public YouTube data) for the next video to follow, in turn."""
    from datetime import date, timedelta
    d = _load(_data() / page / "breakouts.json", {})
    bar = THRESHOLD.get(page, MILLION)
    lib = sorted((v for v in d.get("library", []) if v.get("views", 0) >= bar and v.get("title")), key=lambda v: -v["views"])[:FOLLOW_TOP]
    if not lib:
        return None
    global _CALLS
    from datetime import datetime
    now = datetime.now()
    day = date.fromisoformat(today) if today else now.date()
    _CALLS += 1      # each video in a run gets the next one; the day and hour move the start, so runs differ too
    return lib[(day.toordinal() * 5 + now.hour + _CALLS) % len(lib)]


_CALLS = 0


def follow_text(page: str) -> str:
    v = model_video(page)
    if not v:
        return ""
    return (f"\nFOLLOW THIS MILLION-VIEW VIDEO CLOSELY (owner's instruction): \"{v['title']}\" - {v['views']:,} views, "
            f"{v.get('seconds') or '?'} s long, by {v.get('creator', 'another creator')}.\n"
            "Make our video on the SAME topic and the SAME angle, with the same kind of first-second hook, the same order of beats, "
            "the same kind of ending, and music in the same mood. Keep our own channel's length limits, style and quality rules. "
            "Facts, topics and formats are free to reuse; their exact words, characters, footage and music are not: research the facts "
            "again (never invent any), write every sentence yourself, use our own characters and pictures, and give it our own title.\n")


def too_close(page: str, title: str, limit: float = 0.8) -> str | None:
    """A library title our title is too close to (word overlap), so a copied title never goes out."""
    d = _load(_data() / page / "breakouts.json", {})
    a = set(re.findall(r"[a-z0-9']+", title.lower())) - {"the", "a", "an", "of", "to", "you", "your", "is", "and", "in", "how", "why", "what"}
    if len(a) < 2:
        return None
    for v in d.get("library", []):
        b = set(re.findall(r"[a-z0-9']+", v["title"].lower()))
        if len(a & b) / len(a) >= limit:
            return v["title"]
    return None

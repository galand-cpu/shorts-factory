"""Niche research: every day, for every page, collect evidence from free official sources and turn it into 5-10 content
ideas; ideas scoring 7+/10 that match a checked fact go to the writer automatically (owner, 2026-12-23). Nothing is invented: every idea must cite evidence items (link + date + the numbers the
source itself published); ideas without valid evidence are dropped. Numbers are VERIFIED only when a source returned them;
anything computed here is labelled ESTIMATE/COMPUTED. Scripts still pass the writer's own 7/10 editor before posting.

Sources (all free, all through net.py's allow-list):
  YouTube Data API   successful videos + their channels in the niche (views/likes/comments = verified), viewer questions
                     from comments. Capped at YT_UNITS_PER_DAY of the project's free 10,000-unit daily quota.
  Stack Exchange     popular recent questions (views/score = verified) - where a site fits the niche
  Wikipedia          daily pageviews of niche articles (verified); last 7 days vs the 21 before = computed trend
  Google News RSS    recent headlines (date + link; no metrics)
  GDELT              news articles (open data; often rate-limited, optional)
  Google Trends RSS  today's trending searches, kept only when they match the niche (often none - reported honestly)
Ideas are written by free Gemini from the evidence only.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlencode

from . import net
from .pages import DATA as TRENDS

DATA = TRENDS.parent / "research"
YT_UNITS_PER_DAY = 1200      # of the Google project's free 10,000/day (uploads need 1,600 each - keep plenty for them)
STOP = set("the a an and or of to in on for with is are was were be your you how why what this that it its from at by as about into than then can will not just more most new top best day days video shorts short".split())


def today() -> str:
    return date.today().isoformat()


def _load(f: Path, default):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


def _save(f: Path, x) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


def words(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z']{2,}", t.lower()) if w not in STOP}


def similar(a: str, b: str) -> float:
    A, B = words(a), words(b)
    return len(A & B) / max(len(A | B), 1)


class Skip(Exception):
    pass


# ------------------------------------------------------------------ sources
def _rss(url: str, source: str, n: int = 8) -> list[dict]:
    root = ET.fromstring(net.get(url, raw=True))
    out = []
    for it in list(root.iter("item"))[:n]:
        title, link, pub = it.findtext("title") or "", it.findtext("link") or "", it.findtext("pubDate") or ""
        try:
            d = datetime.strptime(pub[:25].strip(), "%a, %d %b %Y %H:%M:%S").date().isoformat()
        except ValueError:
            d = ""
        out.append({"source": source, "title": title.strip(), "url": link.strip(), "date": d, "metrics": {}, "kind": "headline"})
    return out


def google_news(q: str) -> list[dict]:
    return _rss(f"https://news.google.com/rss/search?q={quote(q + ' when:7d')}&hl=en-US&gl=US&ceid=US:en", "google_news")


def google_trends(prof: dict) -> list[dict]:
    """Today's trending searches (US) - only the ones that match this page's niche words."""
    rel = [w.lower() for w in prof.get("relevance", [])]
    items = _rss("https://trends.google.com/trending/rss?geo=US", "google_trends", 25)
    return [dict(i, kind="trending_search") for i in items if any(w in i["title"].lower() for w in rel)]


def gdelt(q: str) -> list[dict]:
    r = net.get("https://api.gdeltproject.org/api/v2/doc/doc?" + urlencode({"query": f'"{q}" sourcelang:english', "mode": "artlist", "format": "json", "maxrecords": 8, "timespan": "3d"}))
    return [{"source": "gdelt", "title": a.get("title", ""), "url": a.get("url", ""), "date": (a.get("seendate") or "")[:8] and
             f"{a['seendate'][:4]}-{a['seendate'][4:6]}-{a['seendate'][6:8]}", "metrics": {}, "kind": "headline", "outlet": a.get("domain", "")}
            for a in (r or {}).get("articles", [])]


def stackexchange(site: str, tagged: str = "") -> list[dict]:
    q = {"order": "desc", "sort": "votes", "site": site, "pagesize": 8, "fromdate": int((datetime.now() - timedelta(days=90)).timestamp()), "filter": "default"}
    if tagged:
        q["tagged"] = tagged
    r = net.get("https://api.stackexchange.com/2.3/questions?" + urlencode(q))
    return [{"source": f"stackexchange:{site}", "title": re.sub(r"&#39;|&quot;|&amp;", "'", x["title"]), "url": x["link"],
             "date": datetime.fromtimestamp(x["creation_date"], timezone.utc).date().isoformat(), "kind": "question",
             "metrics": {"views": x.get("view_count", 0), "score": x.get("score", 0), "answers": x.get("answer_count", 0)}} for x in r.get("items", [])]


def wikipedia(article: str) -> dict | None:
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=27)
    r = net.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{quote(article.replace(' ', '_'), safe='')}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
    v = [x["views"] for x in r.get("items", [])]
    if len(v) < 14:
        return None
    last7, before = sum(v[-7:]) / 7, sum(v[:-7]) / max(len(v[:-7]), 1)
    return {"source": "wikipedia_pageviews", "title": f"Wikipedia: {article}", "url": f"https://en.wikipedia.org/wiki/{article.replace(' ', '_')}",
            "date": end.isoformat(), "kind": "interest", "metrics": {"views_last_7_days": int(sum(v[-7:])), "daily_avg_before": int(before)},
            "computed": {"trend_ratio": round(last7 / max(before, 1), 2)}}


# ------------------------------------------------------------------ YouTube (quota-capped)
def _units(add: int = 0) -> int:
    f = DATA / "_youtube_units.json"
    u = _load(f, {})
    if add:
        u = {today(): u.get(today(), 0) + add}
        _save(f, u)
    return u.get(today(), 0)


def youtube_client():
    """Any channel's saved YouTube login works for read-only search (they all have the youtube scope)."""
    from worker import youtube
    for b in ("mot", "lab", "tmrw", "ntm", "cpf"):
        try:
            from googleapiclient.discovery import build
            return build("youtube", "v3", credentials=youtube._creds(b), cache_discovery=False)
        except Exception:  # noqa: BLE001 - try the next login
            continue
    raise Skip("no YouTube login available")


def youtube(yt, q: str, days: int = 30) -> list[dict]:
    if _units() + 105 > YT_UNITS_PER_DAY:
        raise Skip(f"YouTube research cap reached today ({YT_UNITS_PER_DAY} units)")
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    s = yt.search().list(part="snippet", q=q, type="video", order="viewCount", maxResults=15, publishedAfter=after, relevanceLanguage="en").execute()
    ids = [i["id"]["videoId"] for i in s.get("items", [])]
    _units(100)
    if not ids:
        return []
    v = yt.videos().list(part="statistics,snippet,contentDetails", id=",".join(ids)).execute()
    _units(1)
    out = []
    for x in v.get("items", []):
        st, sn = x.get("statistics", {}), x["snippet"]
        dur = x.get("contentDetails", {}).get("duration", "")
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur)
        secs = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0
        out.append({"source": "youtube", "title": sn["title"], "url": f"https://www.youtube.com/watch?v={x['id']}", "date": sn["publishedAt"][:10], "kind": "video",
                    "creator": sn["channelTitle"], "channel_id": sn["channelId"], "seconds": secs, "query": q,
                    "metrics": {k: int(st[k]) for k in ("viewCount", "likeCount", "commentCount") if k in st}})
    return out


def youtube_questions(yt, video_id: str) -> list[str]:
    if _units() + 1 > YT_UNITS_PER_DAY:
        return []
    try:
        r = yt.commentThreads().list(part="snippet", videoId=video_id, order="relevance", maxResults=40, textFormat="plainText").execute()
    except Exception:  # noqa: BLE001 - comments off
        return []
    _units(1)
    qs = []
    for c in r.get("items", []):
        t = c["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
        qs += [s.strip() for s in re.split(r"(?<=[?])\s+", t) if s.strip().endswith("?") and 4 <= len(s.split()) <= 25]
    return qs[:8]


def track_channels(yt, page: str, vids: list[dict]) -> dict:
    """Creators who keep appearing in the niche's most-viewed videos; their public stats over time (verified)."""
    f = DATA / page / "creators.json"
    cr = _load(f, {})
    for v in vids:
        c = cr.setdefault(v["channel_id"], {"name": v["creator"], "hits": [], "history": []})
        if v["url"] not in c["hits"]:
            c["hits"] = (c["hits"] + [v["url"]])[-30:]
    top = sorted(cr, key=lambda k: -len(cr[k]["hits"]))[:25]
    if top and _units() + 1 <= YT_UNITS_PER_DAY:
        r = yt.channels().list(part="statistics", id=",".join(top)).execute()
        _units(1)
        for x in r.get("items", []):
            st = x["statistics"]
            h = [e for e in cr[x["id"]]["history"] if e["date"] != today()]
            cr[x["id"]]["history"] = (h + [{"date": today(), "subscribers": int(st.get("subscriberCount", 0)), "views": int(st.get("viewCount", 0)), "videos": int(st.get("videoCount", 0))}])[-90:]
    _save(f, cr)
    return cr


# ------------------------------------------------------------------ what we already published (no repeats)
def published(page: str) -> list[str]:
    root = TRENDS.parents[1]
    titles = []
    for f in ("topics/story-log.json", "topics/explain-log.json"):
        for x in _load(root / f, []):
            if x.get("brand") == page and x.get("title"):
                titles.append(x["title"])
    for p in sorted((root / "output").glob("*/script.json"))[-200:]:
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if s.get("brand") == page and s.get("title"):
            titles.append(s["title"])
    return list(dict.fromkeys(titles))[-80:]


# ------------------------------------------------------------------ the daily research for one page
def collect(page: str, prof: dict, yt=None, n_day: int | None = None) -> tuple[list[dict], list[str]]:
    r = prof.get("research", {})
    day = date.today().toordinal() if n_day is None else n_day
    ev, log = [], []

    def take(label, fn):
        try:
            got = fn()
            ev.extend(got if isinstance(got, list) else [got] if got else [])
            log.append(f"{label}: {len(got) if isinstance(got, list) else int(bool(got))}")
        except (Skip, net.Blocked) as e:
            log.append(f"{label}: skipped ({e})")
        except Exception as e:  # noqa: BLE001 - one source failing never stops the others
            log.append(f"{label}: failed ({type(e).__name__}: {str(e)[:80]})")

    yq = r.get("youtube", [])
    if yq:
        if yt is None:
            try:
                yt = youtube_client()
            except Skip as e:
                log.append(f"youtube: skipped ({e})")
        if yt is not None:
            q = yq[day % len(yq)]
            take(f"youtube '{q}'", lambda: youtube(yt, q))
            vids = [e for e in ev if e["source"] == "youtube"]
            if vids:
                try:
                    track_channels(yt, page, vids)
                except Exception as e:  # noqa: BLE001
                    log.append(f"creators: failed ({type(e).__name__})")
                best = max(vids, key=lambda v: v["metrics"].get("viewCount", 0))
                qs = youtube_questions(yt, best["url"].split("v=")[1])
                if qs:
                    ev.append({"source": "youtube_comments", "title": f"Viewer questions under '{best['title'][:60]}'", "url": best["url"], "date": today(),
                               "kind": "questions", "metrics": {}, "questions": qs})
    for site in r.get("stackexchange", []):
        take(f"stackexchange {site}", lambda s=site: stackexchange(s))
    for a in r.get("wikipedia", []):
        take(f"wikipedia {a}", lambda a=a: wikipedia(a))
    news = r.get("news", [])
    for q in news[day % max(len(news), 1):][:2] if news else []:
        take(f"news '{q}'", lambda q=q: google_news(q))
    for q in r.get("gdelt", [])[:1]:
        take(f"gdelt '{q}'", lambda q=q: gdelt(q))
    take("google trends (niche matches only)", lambda: google_trends(prof))
    for i, e in enumerate(ev):
        e["id"] = f"E{i + 1}"
        e["fetched"] = today()
    return ev, log


def topic_history(page: str, ev: list[dict]) -> dict:
    """Daily counts of niche words across the evidence -> emerging terms (COMPUTED from verified items)."""
    f = DATA / page / "topics.json"
    h = _load(f, {})
    counts: dict[str, int] = {}
    for e in ev:
        if e["source"] == "wikipedia_pageviews":
            continue
        for w in words(e["title"] + " " + " ".join(e.get("questions", []))):
            counts[w] = counts.get(w, 0) + 1
    h[today()] = counts
    keep = sorted(h)[-60:]
    h = {k: h[k] for k in keep}
    _save(f, h)
    recent = [h[k] for k in keep[-3:]]
    older = [h[k] for k in keep[:-3]][-14:]
    out = []
    if len(older) < 3:
        return {"emerging_terms": [], "days_of_history": len(keep), "note": "needs at least 4 days of history"}
    for w in counts:
        r = sum(c.get(w, 0) for c in recent) / max(len(recent), 1)
        o = sum(c.get(w, 0) for c in older) / max(len(older), 1)
        if r >= 2 and r >= 2 * (o + .5):
            out.append({"term": w, "recent_per_day": round(r, 1), "before_per_day": round(o, 1)})
    return {"emerging_terms": sorted(out, key=lambda x: -x["recent_per_day"])[:10], "days_of_history": len(keep)}


def formats(ev: list[dict]) -> list[str]:
    """What the most-viewed niche videos have in common (COMPUTED from verified YouTube numbers)."""
    vids = sorted((e for e in ev if e["source"] == "youtube"), key=lambda e: -e["metrics"].get("viewCount", 0))[:10]
    if not vids:
        return []
    import statistics
    secs = [v["seconds"] for v in vids if v["seconds"]]
    t = [v["title"] for v in vids]
    q = sum("?" in x or x.lower().startswith(("why", "how", "what")) for x in t)
    num = sum(bool(re.search(r"\b\d+\b", x)) for x in t)
    you = sum(bool(re.search(r"\byou(r)?\b", x.lower())) for x in t)
    return [f"length: median {statistics.median(secs):.0f} s across the top {len(secs)} videos" if secs else "length: n/a",
            f"titles: {q}/{len(t)} questions, {num}/{len(t)} contain a number, {you}/{len(t)} speak to 'you'"]


def _working(page: str) -> str:
    from . import learn
    return learn.lessons_text(page)


def ideas(page: str, prof: dict, ev: list[dict], ask) -> list[dict]:
    """5-10 ideas written ONLY from the evidence; each must cite evidence ids that exist. Repeats are dropped."""
    if not ev:
        return []
    lines = []
    for e in ev[:60]:
        m = ", ".join(f"{k} {v:,}" for k, v in e.get("metrics", {}).items())
        extra = (" | questions: " + " / ".join(e["questions"][:5])) if e.get("questions") else ""
        lines.append(f"{e['id']} [{e['source']}, {e.get('date') or 'no date'}{', ' + m if m else ''}] {e['title'][:140]}{extra}")
    done = published(page)
    prev = [i["title"] for f in sorted((DATA / page / "ideas").glob("*.json"))[-30:] for i in _load(f, [])]
    STR, LIST = {"type": "STRING"}, {"type": "ARRAY", "items": {"type": "STRING"}}
    schema = {"type": "OBJECT", "required": ["ideas"], "properties": {"ideas": {"type": "ARRAY", "items": {"type": "OBJECT",
              "required": ["title", "angle", "why", "audience", "hooks", "story", "format", "evidence"],
              "properties": {"title": STR, "angle": STR, "why": STR, "audience": STR, "hooks": LIST, "story": STR, "format": STR, "evidence": LIST}}}}}
    raw = ask({"contents": [{"parts": [{"text": f"""You research content for the Instagram page "{prof['name']}" ({prof['niche']}: {prof['sub_niche']}).
Today's EVIDENCE (real items from free sources; ids in front):
""" + "\n".join(lines) + _working(page) + f"""

ALREADY PUBLISHED OR PROPOSED (do not repeat; a new idea on the same subject needs a clearly new angle):
""" + "\n".join(f"- {t}" for t in (done + prev)[-80:]) + """

Write 5 to 10 content ideas for short vertical videos. Rules:
- Every idea must come from the evidence: "evidence" lists the ids it is based on (at least one). Never invent facts, numbers or trends.
- "why": why it is relevant now, pointing at what the evidence shows (e.g. "E3 has 2.1M views in 2 weeks"). "audience": who finds it useful.
- "hooks": 2 strong opening lines (spoken in the first 2 seconds). "story": the storytelling approach in one sentence. "format": the video format.
- Original angles only: never copy a creator's title or script.
Return JSON."""}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .7, "responseSchema": schema}})
    got = json.loads(raw).get("ideas", [])
    ids = {e["id"]: e for e in ev}
    out = []
    for i in got:
        cite = [x for x in i.get("evidence", []) if x in ids]
        if not cite:
            continue      # no real evidence -> dropped, never shown
        if any(similar(i["title"], t) >= .5 for t in done + prev + [o["title"] for o in out]):
            continue
        views = sum(ids[c]["metrics"].get("viewCount", 0) for c in cite)
        i.update(evidence=[{"id": c, "source": ids[c]["source"], "title": ids[c]["title"][:120], "url": ids[c]["url"], "date": ids[c].get("date", ""),
                            "metrics_verified": ids[c].get("metrics", {})} for c in cite],
                 signal={"verified_views_in_cited_videos": views, "cited_sources": sorted({ids[c]["source"] for c in cite}),
                         "label": "VERIFIED numbers come from the sources above; relevance and audience are the AI's ESTIMATE"},
                 status="proposed", date=today(), page=page)
        out.append(i)
    return out[:10]


IDEA_MIN = 7          # every mark must be at least 7/10 (the same bar as the scripts)
QUEUE_DAYS = 10       # an approved idea waits at most this long for the writer
FIT = {"ntm": "a 35-50 s narrated stick-figure explainer that teaches ONE real psychology effect (name, everyday moment, why, how we know, what to do)",
       "mot": "an almost wordless 15-30 s stick-figure film: one person, one object, one quiet turn; the lesson is shown, not said",
       "cpf": "a 35-50 s factory explainer that teaches ONE true fact about plastics, FIBC bags or packaging, shown with simple people and machines"}


def lessons_of(page: str) -> list[dict]:
    f = TRENDS.parents[1] / "brand" / "story" / "lessons.json"
    out = (_load(f, {}) or {}).get(page, [])
    if page == "ntm":            # owner 2026-12-28: only the seven chosen areas (the same set as worker/writer.py NTM_CATS)
        out = [l for l in out if l.get("cat") in {"social", "body", "dark", "behavior", "interpersonal", "self-defense", "dominance"}]
    return out


COUNCIL_LOG: list[str] = []


def rate(page: str, prof: dict, ide: list[dict], ask) -> list[dict]:
    """The idea editor: scores each idea 1-10 and ties it to one of the page's CHECKED facts (brand/story/lessons.json).
    Approved = every mark >= IDEA_MIN and a checked fact fits. The writers only ever teach checked facts, so an idea
    with no matching fact is never used (nothing is made up)."""
    L = lessons_of(page)
    if not ide or not L:
        for i in ide:
            i.update(status="rejected", reason="no checked facts for this page" if not L else "")
        return ide
    STR, INT = {"type": "STRING"}, {"type": "INTEGER"}
    schema = {"type": "OBJECT", "required": ["ratings"], "properties": {"ratings": {"type": "ARRAY", "items": {"type": "OBJECT",
              "required": ["n", "relevance", "hook", "original", "evidence", "fit", "lesson", "why"],
              "properties": {"n": INT, "relevance": INT, "hook": INT, "original": INT, "evidence": INT, "fit": INT, "lesson": STR, "why": STR}}}}}
    lines = "\n".join(f"{n}. {i['title']} | angle: {i['angle']} | why: {i['why']} | hooks: {' / '.join(i.get('hooks', []))} | story: {i['story']} | "
                      f"evidence: {i['signal']['verified_views_in_cited_videos']:,} verified views, sources {', '.join(i['signal']['cited_sources'])}" for n, i in enumerate(ide, 1))
    facts = "\n".join(f"- {l['id']}: {l['name']}: {l['fact']}" for l in L)
    from worker import council
    text = f"""You are the strict content editor of the Instagram page "{prof['name']}" ({prof['niche']}). Rate these researched ideas.
The page makes: {FIT.get(page, 'short vertical videos')}.

IDEAS
{lines}

CHECKED FACTS THE PAGE MAY TEACH (id: name: fact)
{facts}

For each idea give 1-10 marks (be strict, 7 = good enough to publish, 9-10 = rare):
relevance (the page's audience cares now), hook (the first 2 seconds stop the scroll), original (a fresh angle, not a copy of a creator),
evidence (real demand shown by the cited sources; 0 verified views and only a headline = at most 6), fit (this page's format can make it well).
"lesson": the id of the ONE checked fact that the idea would teach truthfully, or "none" if no fact above fits closely. Never stretch a fact.
"why": one short sentence. Return JSON."""
    raw = council.judge(text, schema, ask, COUNCIL_LOG)      # several free models judge, a chairman decides (worker/council.py)
    got = {r["n"]: r for r in json.loads(raw).get("ratings", [])}
    ids = {l["id"]: l for l in L}
    for n, i in enumerate(ide, 1):
        r = got.get(n)
        if not r:
            i.update(status="rejected", reason="the editor gave no rating")
            continue
        marks = {k: int(r[k]) for k in ("relevance", "hook", "original", "evidence", "fit")}
        i["marks"], i["editor_note"] = marks, r.get("why", "")
        low = [k for k, v in marks.items() if v < IDEA_MIN]
        if low:
            i.update(status="rejected", reason="below 7: " + ", ".join(f"{k} {marks[k]}" for k in low))
        elif r.get("lesson") not in ids:
            i.update(status="rejected", reason="no checked fact fits it (the writers never make facts up)")
        else:
            i.update(status="auto_approved", lesson=r["lesson"], lesson_name=ids[r["lesson"]]["name"])
    return ide


def queue(page: str, approved: list[dict]) -> list[dict]:
    """Approved ideas wait here for the page's writer (worker/writer.py pick). Oldest first; dropped after QUEUE_DAYS."""
    import hashlib
    f = DATA / page / "queue.json"
    q = [x for x in _load(f, []) if (date.today() - date.fromisoformat(x["date"])).days <= QUEUE_DAYS]
    have = {x["title"].lower() for x in q}
    for i in approved:
        if i["title"].lower() in have:
            continue
        q.append({"id": "R" + hashlib.sha1(i["title"].encode()).hexdigest()[:8], "date": i["date"], "title": i["title"], "angle": i["angle"],
                  "hooks": i.get("hooks", []), "story": i["story"], "format": i["format"], "audience": i["audience"], "lesson": i["lesson"],
                  "marks": i["marks"], "sources": [e["url"] for e in i["evidence"]]})
    _save(f, q)
    return q


def run(page: str, prof: dict, ask=None, yt=None) -> dict:
    if yt is None and prof.get("research", {}).get("youtube"):
        try:
            yt = youtube_client()      # one login for the daily search and the 1M+ study
        except Exception:  # noqa: BLE001 - collect() reports the skip
            yt = None
    ev, log = collect(page, prof, yt)
    if yt is not None:      # the formats behind this niche's 1M+ view videos (worker/trends/breakouts.py), every few days
        try:
            from . import breakouts
            log.extend(breakouts.run(page, prof, yt, ask))
        except Exception as e:  # noqa: BLE001 - a bonus study; the daily research goes on
            log.append(f"1M+ study failed: {type(e).__name__}: {str(e)[:120]}")
    _save(DATA / page / "evidence" / f"{today()}.json", ev)
    hist = topic_history(page, ev)
    ide = []
    if ask:
        import time
        for attempt in (1, 2):          # the free AI route is sometimes busy: one more try after a pause
            try:
                ide = ideas(page, prof, ev, ask)
                break
            except Exception as e:  # noqa: BLE001
                log.append(f"ideas: try {attempt} failed ({type(e).__name__}: {str(e)[:100]})")
                if attempt == 1:
                    time.sleep(120)
    else:
        log.append("ideas: skipped (no AI route)")
    log.append(f"ideas: {len(ide)} kept after evidence and repeat checks" + (" (fewer than 5: not padded)" if 0 < len(ide) < 5 else ""))
    if ide:
        try:
            COUNCIL_LOG.clear()
            rate(page, prof, ide, ask)
            log.extend(COUNCIL_LOG)
            ok = [i for i in ide if i.get("status") == "auto_approved"]
            q = queue(page, ok)
            log.append(f"idea editor: {len(ok)} of {len(ide)} scored 7+/10 with a checked fact -> sent to the writer automatically ({len(q)} waiting)")
        except Exception as e:  # noqa: BLE001 - unrated ideas are simply not used
            log.append(f"idea editor: failed ({type(e).__name__}: {str(e)[:100]}); no idea sent today")
    _save(DATA / page / "ideas" / f"{today()}.json", ide)
    return {"evidence": len(ev), "ideas": ide, "topics": hist, "formats": formats(ev), "log": log,
            "top_videos": sorted((e for e in ev if e["source"] == "youtube"), key=lambda e: -e["metrics"].get("viewCount", 0))[:5],
            "questions": [q for e in ev if e.get("questions") for q in e["questions"]][:8] + [e["title"] for e in ev if e["kind"] == "question"][:5],
            "interest": sorted((e for e in ev if e["source"] == "wikipedia_pageviews"), key=lambda e: -e["computed"]["trend_ratio"])[:5],
            "news": [e for e in ev if e["kind"] in ("headline", "trending_search")][:8]}

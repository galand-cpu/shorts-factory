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
EVERY_DAYS = 3          # a page is re-studied every 3 days (each search costs 100 of the project's free 10,000 daily units)
PER_RUN = 3             # searches per study; the page's queries are taken in turn so all of them get used
EXTRA_UNITS = 400       # on top of the daily research cap (worker/trends/research.py), still far below the free quota
QUERIES = {
    "mot": ["stick figure motivation animation", "motivational animation short", "never give up animation", "discipline motivation animation",
            "minimalist motivation short film", "self improvement animation"],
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
    out = [f"{len(lib)} videos with 1M+ views (median {statistics.median(v['views'] for v in lib):,.0f}); compared with {len(under)} under 1M from the same searches"]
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


def _search(yt, research, q: str) -> list[dict]:
    if research._units() + 101 > research.YT_UNITS_PER_DAY + EXTRA_UNITS:
        raise research.Skip("YouTube units for today are used up")
    after = (datetime.now(timezone.utc) - timedelta(days=730)).strftime("%Y-%m-%dT%H:%M:%SZ")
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
                    "comments": int(st.get("commentCount", 0)), "query": q, "seen": date.today().isoformat()})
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


def run(page: str, prof: dict, yt, ask=None, force: bool = False) -> list[str]:
    """Study the page's million-view niche videos if the last study is EVERY_DAYS old. Returns log lines."""
    from . import research
    if page not in QUERIES:
        return []
    f = _data() / page / "breakouts.json"
    old = _load(f, {})
    if not force and old.get("date") and (date.today() - date.fromisoformat(old["date"])).days < EVERY_DAYS:
        return [f"1M+ study: last done {old['date']}, next in {EVERY_DAYS - (date.today() - date.fromisoformat(old['date'])).days} day(s)"]
    qs = QUERIES[page]
    start = int(old.get("next_query", 0)) % len(qs)
    lib = {v["url"]: v for v in old.get("library", [])}
    under = {v["url"]: v for v in old.get("under", [])}
    log = []
    for q in [qs[(start + i) % len(qs)] for i in range(PER_RUN)]:
        try:
            got = _search(yt, research, q)
        except research.Skip as e:
            log.append(f"1M+ study: {e}")
            break
        for v in got:
            (lib if v["views"] >= MILLION else under)[v["url"]] = v
        log.append(f"1M+ study '{q}': {sum(v['views'] >= MILLION for v in got)} of {len(got)} videos have 1M+ views")
    lib_l = sorted(lib.values(), key=lambda v: -v["views"])[:80]
    under_l = sorted(under.values(), key=lambda v: -v["views"])[:120]
    measured = measure(lib_l, under_l)
    rec = old.get("recipes", [])
    try:
        rec = recipes(page, prof, lib_l, measured, ask) or rec
    except Exception as e:  # noqa: BLE001 - the measured numbers are still saved; last recipes stay
        log.append(f"1M+ study: recipes not updated ({type(e).__name__}: {str(e)[:100]})")
    _save(f, {"date": date.today().isoformat(), "next_query": (start + PER_RUN) % len(qs), "measured": measured, "recipes": rec,
              "library": lib_l, "under": under_l, "note": "public YouTube data; recipes are AI estimates; formats only, never copied content"})
    log.append(f"1M+ study: {len(lib_l)} million-view videos in the library, {len(rec)} recipes")
    return log


def text(page: str) -> str:
    """The block the writers get. Empty when no study exists yet."""
    d = _load(_data() / page / "breakouts.json", {})
    if not d.get("measured"):
        return ""
    out = "\nFORMATS BEHIND 1M+ VIEW VIDEOS IN THIS NICHE (public YouTube data, measured " + d["date"] + "):\n- " + "\n- ".join(d["measured"][:9])
    for r in d.get("recipes", [])[:5]:
        out += f"\n* RECIPE ({r['label']}): {r['format']} WHY: {r['why']} HOW WE USE IT: {r['apply']}"
    return out + ("\nUse these FORMATS with your own idea and words. Never reuse their titles, sentences, characters, footage or music; "
                  "a title close to one of theirs is rejected.\n")


def too_close(page: str, title: str, limit: float = 0.6) -> str | None:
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

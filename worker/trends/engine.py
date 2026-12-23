"""Instagram Trend Intelligence Engine: one trend researcher per Instagram page.

Every day, for every page (worker/trends/pages.py):
  1. free:  Instagram's licensed + trending music for the page's moods (official Audio API)
  2. Apify, rotating so the $5/month free credit lasts (day 0 competitors, day 1 discovery, day 2 sounds):
     - competitors: recent Reels of the page's most consistent creators (views, likes, comments, date, audio)
     - discovery:   Reels for the page's niche keywords -> new creators, kept only when they are in THIS niche
     - sounds:      how many Reels use each sound now vs before -> emerging / oversaturated
  3. analyse -> data/trends/<page>/: reels.json, creators.json, sounds.json, latest.json, reports/<date>.md

Before a video posts, recommend(page, ...) ranks licensed tracks that fit it; it may return nothing (never force music).
Nothing here publishes anything.
"""
from __future__ import annotations

import json
import re
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import sources
from .pages import DATA, config, pages

KEEP_DAYS = 90
EMERGING_MAX = 300_000      # Reels using a sound: under this and growing fast = emerging
SATURATED = 1_500_000       # over this = everyone has heard it


def now() -> datetime:
    return datetime.now(timezone.utc)


def _load(f: Path, default):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


def _save(f: Path, x) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


def _num(x) -> int:
    try:
        return max(int(float(x)), 0)
    except (TypeError, ValueError):
        return 0


# ------------------------------------------------------------------ one shape for Reels from any source
def reel_from(x: dict, source: str) -> dict | None:
    """Normalise a Reel from apify/instagram-reel-scraper, data-slayer/instagram-search-reels or khadinakbar/instagram-audio-scraper."""
    if source == "reels":
        mi = x.get("musicInfo") or {}
        r = {"id": x.get("shortCode") or x.get("id"), "creator": x.get("ownerUsername"), "plays": _num(x.get("videoPlayCount")),
             "likes": _num(x.get("likesCount")), "comments": _num(x.get("commentsCount")), "posted": x.get("timestamp"),
             "caption": x.get("caption") or "", "hashtags": x.get("hashtags") or [], "seconds": x.get("videoDuration"),
             "audio_id": str(mi.get("audio_id") or ""), "audio_title": mi.get("song_name") or "", "audio_artist": mi.get("artist_name") or "",
             "original": bool(mi.get("uses_original_audio"))}
    elif source == "search":
        cm, cap = x.get("clips_metadata") or {}, x.get("caption") or {}
        osi = cm.get("original_sound_info") or {}
        mus = (cm.get("music_info") or {}).get("music_asset_info") or {}
        r = {"id": x.get("code") or x.get("id"), "creator": (x.get("user") or {}).get("username"), "plays": _num(x.get("ig_play_count") or x.get("play_count")),
             "likes": _num(x.get("like_count")), "comments": _num(x.get("comment_count")), "posted": x.get("taken_at_date"),
             "caption": cap.get("text", "") if isinstance(cap, dict) else str(cap), "hashtags": (cap.get("hashtags") if isinstance(cap, dict) else None) or [],
             "seconds": x.get("video_duration"), "audio_id": str(osi.get("audio_id") or mus.get("audio_cluster_id") or mus.get("audio_asset_id") or x.get("audio_id") or ""),
             "audio_title": osi.get("original_audio_title") or mus.get("title") or "", "audio_artist": mus.get("display_artist") or "",
             "original": (cm.get("audio_type") or "").lower().startswith("original") or bool(osi)}
    else:      # audio scraper reel rows
        if x.get("record_type") != "reel":
            return None
        r = {"id": x.get("shortcode") or x.get("reel_id"), "creator": x.get("author_username"), "plays": _num(x.get("play_count")), "likes": _num(x.get("like_count")),
             "comments": _num(x.get("comment_count")), "posted": x.get("posted_at"), "caption": x.get("caption") or "", "hashtags": x.get("caption_hashtags") or [],
             "seconds": x.get("video_duration_secs"), "audio_id": str(x.get("audio_id") or ""), "audio_title": x.get("audio_title") or "",
             "audio_artist": x.get("audio_artist") or "", "original": bool(x.get("uses_original_audio"))}
    if not r["id"] or not r["creator"]:
        return None
    r.update(url=f"https://www.instagram.com/reel/{r['id']}/", source=source, seen=now().date().isoformat())
    return r


def sound_from(x: dict) -> dict | None:
    """A sound row from khadinakbar/instagram-audio-scraper (record_type audio_summary)."""
    if x.get("record_type") != "audio_summary" or not x.get("audio_id"):
        return None
    return {"audio_id": str(x["audio_id"]), "title": x.get("audio_title") or "", "artist": x.get("audio_artist") or "",
            "original": bool(x.get("uses_original_audio")) or (x.get("audio_type") or "").startswith("original"),
            "reels": _num(x.get("audio_total_reel_count")), "rank": x.get("audio_trend_rank"), "prev_rank": x.get("audio_previous_trend_rank"),
            "trending": bool(x.get("audio_is_trending")), "seconds": x.get("audio_duration_secs"), "url": x.get("audio_url") or f"https://www.instagram.com/reels/audio/{x['audio_id']}/"}


# ------------------------------------------------------------------ niche guard: never learn from unrelated niches
def relevance(text: str, prof: dict) -> float:
    words = [w.lower() for w in prof.get("relevance", [])]
    t = text.lower()
    return sum(1 for w in words if w in t) / max(len(words), 1)


def in_niche(creator_reels: list[dict], prof: dict) -> bool:
    """A creator belongs to the page's niche when most of their captions use the niche's words."""
    hits = [relevance(r["caption"] + " " + " ".join(r.get("hashtags") or []), prof) > 0 for r in creator_reels]
    return bool(hits) and sum(hits) / len(hits) >= .5


# ------------------------------------------------------------------ analysis
def creators_from(reels: list[dict], prof: dict, seeds: list[str]) -> dict:
    """Consistency beats one viral video: median views, share of hits, sample size."""
    by: dict[str, list] = {}
    for r in reels:
        by.setdefault(r["creator"], []).append(r)
    allplays = [r["plays"] for r in reels if r["plays"]] or [0]
    page_median = statistics.median(allplays)
    out = {}
    for c, rs in by.items():
        plays = sorted((r["plays"] for r in rs), reverse=True)
        med = statistics.median(plays) if plays else 0
        hits = sum(p >= page_median for p in plays)
        eng = statistics.median([(r["likes"] + 3 * r["comments"]) / r["plays"] for r in rs if r["plays"]] or [0])
        niche = c in seeds or in_niche(rs, prof)
        score = med * min(1, len(rs) / 5) * (.5 + hits / max(len(rs), 1)) if niche else 0
        out[c] = {"reels": len(rs), "median_plays": int(med), "best_plays": plays[0] if plays else 0, "hit_rate": round(hits / max(len(rs), 1), 2),
                  "engagement": round(eng, 4), "in_niche": niche, "score": round(score), "seed": c in seeds}
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["score"]))


def competitors(creators: dict, seeds: list[str], n: int = 6) -> list[str]:
    good = [c for c, v in creators.items() if v["in_niche"] and v["reels"] >= 3 and v["hit_rate"] >= .4]
    return list(dict.fromkeys(seeds + good))[:n]


def sound_stats(reels: list[dict], creators: dict, sounds: dict) -> dict:
    """Join sounds with the Reels that use them: who uses each sound in their above-median Reels, growth over time."""
    top = {c for c, v in creators.items() if v["in_niche"]}
    use: dict[str, dict] = {}
    for r in reels:
        if not r["audio_id"] or r["creator"] not in top:
            continue
        med = creators[r["creator"]]["median_plays"]
        u = use.setdefault(r["audio_id"], {"title": r["audio_title"], "artist": r["audio_artist"], "original": r["original"], "reels": [], "creators": set(), "hit_creators": set()})
        u["reels"].append(r["id"])
        u["creators"].add(r["creator"])
        if r["plays"] >= med:
            u["hit_creators"].add(r["creator"])
    out = {}
    for aid in set(use) | set(sounds):
        s, u = sounds.get(aid, {}), use.get(aid, {})
        hist = s.get("history", [])
        growth = 0.0
        if len(hist) >= 2 and hist[0]["reels"]:
            days = max((datetime.fromisoformat(hist[-1]["date"]) - datetime.fromisoformat(hist[0]["date"])).days, 1)
            growth = (hist[-1]["reels"] / hist[0]["reels"]) ** (1 / days) - 1      # daily growth
        total = hist[-1]["reels"] if hist else 0
        rank, prev = s.get("rank"), s.get("prev_rank")
        rising = bool(rank and prev and int(rank) < int(prev))
        out[aid] = {"title": s.get("title") or u.get("title", ""), "artist": s.get("artist") or u.get("artist", ""), "original": s.get("original", u.get("original", False)),
                    "url": s.get("url") or f"https://www.instagram.com/reels/audio/{aid}/", "total_reels": total, "daily_growth": round(growth, 4),
                    "competitors_using": len(u.get("creators", ())), "competitor_hits": len(u.get("hit_creators", ())), "rank": rank, "rising": rising,
                    "emerging": bool((growth >= .03 or rising) and 0 < total < EMERGING_MAX),
                    "saturated": total >= SATURATED or (len(top) >= 4 and len(u.get("creators", ())) / len(top) >= .6)}
    return out


# ------------------------------------------------------------------ the daily run for one page
def research(brand: str, prof: dict, budget: dict, day: int | None = None, force: bool = False) -> dict:
    d = DATA / brand
    reels = _load(d / "reels.json", [])
    sounds = _load(d / "sounds.json", {})
    lic = _load(d / "licensed.json", {})
    log, day = [], (now().toordinal() if day is None else day)
    seeds = [s.lstrip("@") for s in prof.get("seed_competitors", [])]
    creators = _load(d / "creators.json", {})
    comp = competitors(creators, seeds) if creators else seeds

    # 1. free: licensed music for the page's moods + what is trending right now
    for q in [""] + prof.get("music_queries", []):
        try:
            for t in sources.licensed(brand, q):
                old = lic.get(t["audio_id"], {})
                lic[t["audio_id"]] = {**t, "first_seen": old.get("first_seen", now().date().isoformat()), "last_seen": now().date().isoformat(),
                                      "queries": sorted(set(old.get("queries", [])) | {q or "trending"}), "trending_days": old.get("trending_days", 0) + (q == "")}
        except sources.Skip as e:
            log.append(f"licensed music '{q or 'trending'}': {e}")
            break

    # 2. Apify, one job per day per page in rotation (keeps the free credit)
    job = ["competitors", "discovery", "sounds"][day % 3]
    if job == "competitors" and not comp:
        job = "discovery"
    got = []
    state = _load(d / "state.json", {})
    today = now().date().isoformat()
    try:
        if state.get("apify_day") == today and not force:      # one paid Apify job per page per day, however often this runs
            raise sources.Skip(f"already researched today ({state.get('apify_job')})")
        if job == "competitors":
            got = [reel_from(x, "reels") for x in sources.apify("reels", {"username": comp[:4], "resultsLimit": 8, "onlyPostsNewerThan": "60 days",
                                                                            "skipPinnedPosts": True, "skipTrialReels": True}, 32, budget, f"{brand} competitors")]
        elif job == "discovery":
            kw = prof["keywords"][(day // 3) % len(prof["keywords"])]
            got = [reel_from(x, "search") for x in sources.apify("search", {"query": kw, "maxResults": 30}, 30, budget, f"{brand} discovery '{kw}'")]
        else:
            known = [a for a, s in sorted(sound_stats(reels, creators, sounds).items(), key=lambda kv: -kv[1]["competitors_using"]) if not s["original"]][:10]
            rows = sources.apify("audio", {"audioInputs": known, "soundSearchQueries": prof.get("music_queries", [])[:2] if len(known) < 10 else [],
                                           "maxSoundsPerQuery": 5, "includeReelsUsingAudio": False, "soundType": "any", "maxResults": 20}, 20, budget, f"{brand} sounds")
            for x in rows:
                s = sound_from(x)
                if s:
                    old = sounds.get(s["audio_id"], {"history": []})
                    hist = [h for h in old["history"] if h["date"] != now().date().isoformat()] + ([{"date": now().date().isoformat(), "reels": s["reels"]}] if s["reels"] else [])
                    sounds[s["audio_id"]] = {**old, **{k: v for k, v in s.items() if k != "reels"}, "history": hist[-60:]}
                elif (r := reel_from(x, "audio")):
                    got.append(r)
        log.append(f"apify {job}: {len([g for g in got if g])} Reels")
        _save(d / "state.json", {**state, "apify_day": today, "apify_job": job})
    except sources.Skip as e:
        log.append(f"apify {job} skipped: {e}")

    # 3. merge, keep 90 days, analyse
    have = {r["id"]: r for r in reels}
    for r in filter(None, got):
        have[r["id"]] = {**have.get(r["id"], {}), **r}
    cut = (now() - timedelta(days=KEEP_DAYS)).date().isoformat()
    reels = sorted((r for r in have.values() if (r.get("posted") or r["seen"])[:10] >= cut), key=lambda r: -r["plays"])[:3000]
    creators = creators_from(reels, prof, seeds)
    stats = sound_stats(reels, creators, sounds)
    for aid, s in stats.items():      # can this sound be attached legally? only when Instagram lists it as licensed for third parties
        s["licensed"] = aid in lic or any(_same(s, t) for t in lic.values())
    latest = {"page": brand, "date": now().date().isoformat(), "profile": {k: prof.get(k) for k in ("niche", "sub_niche", "mood", "has_voice")},
              "competitors": competitors(creators, seeds), "log": log, "apify_spent_this_month": round(sources.spent(), 2),
              "top_audio": top_audio(stats, lic, prof)[:10], "emerging": [dict(audio_id=a, **s) for a, s in stats.items() if s["emerging"]][:10],
              "competitor_sounds": sorted(({"audio_id": a, **s} for a, s in stats.items() if s["competitors_using"]), key=lambda s: (-s["competitor_hits"], -s["competitors_using"]))[:10],
              "avoid": [dict(audio_id=a, **s) for a, s in stats.items() if s["saturated"]][:10],
              "best_reels": [r for r in reels if creators.get(r["creator"], {}).get("in_niche")][:10]}
    latest["formats"] = formats(latest["best_reels"])
    _save(d / "reels.json", reels)
    _save(d / "creators.json", creators)
    _save(d / "sounds.json", sounds)
    _save(d / "licensed.json", lic)
    _save(d / "latest.json", latest)
    (d / "reports").mkdir(parents=True, exist_ok=True)
    (d / "reports" / f"{latest['date']}.md").write_text(report(prof, latest), encoding="utf-8")
    return latest


def _same(s: dict, t: dict) -> bool:
    norm = lambda x: re.sub(r"[^a-z0-9]", "", str(x).lower())
    return bool(norm(s.get("title"))) and norm(s.get("title")) == norm(t.get("title")) and norm(s.get("artist"))[:6] == norm(t.get("artist"))[:6]


def top_audio(stats: dict, lic: dict, prof: dict) -> list[dict]:
    """Ranked audio opportunities: used by successful competitors, rising, not oversaturated, preferably attachable."""
    rows = []
    for aid, s in stats.items():
        if s["original"] or s["saturated"]:
            continue
        sc = 3 * s["competitor_hits"] + s["competitors_using"] + (4 if s["emerging"] else 0) + (2 if s["rising"] else 0) + (2 if s.get("licensed") else 0)
        rows.append({"audio_id": aid, "score": sc, **s})
    for aid, t in lic.items():      # licensed music the page's moods search for, ranked by how often it is trending
        if aid not in stats:
            sc = 1 + min(t.get("trending_days", 0), 5) * .6 + (1 if set(t.get("queries", [])) & set(prof.get("music_queries", [])) else 0)
            rows.append({"audio_id": aid, "score": round(sc, 1), "title": t["title"], "artist": t["artist"], "licensed": True, "url": t.get("link") or "",
                         "competitors_using": 0, "emerging": False, "saturated": False, "moods": t.get("queries", [])})
    return sorted(rows, key=lambda r: -r["score"])


def formats(best: list[dict]) -> list[str]:
    """Plain patterns from the best Reels (length, hook style) - patterns only, never their words."""
    if not best:
        return []
    secs = [float(r["seconds"]) for r in best if r.get("seconds")]
    first = [re.split(r"[.!?\n]", r["caption"].strip())[0] for r in best if r.get("caption")]
    q = sum(f.strip().endswith("?") or f.lower().startswith(("why", "how", "what", "did you")) for f in first)
    num = sum(bool(re.match(r"^\d", f.strip())) for f in first)
    out = []
    if secs:
        out.append(f"length: median {statistics.median(secs):.0f} s (range {min(secs):.0f}-{max(secs):.0f} s) among the best {len(secs)} Reels")
    if first:
        out.append(f"hooks: {q} of {len(first)} open with a question, {num} with a number")
    orig = sum(r["original"] for r in best)
    out.append(f"sound: {orig} of {len(best)} use original audio (voice/own sound), {len(best) - orig} use music")
    return out


def report(prof: dict, L: dict) -> str:
    def line(s):
        tag = " · licensed (can be attached)" if s.get("licensed") else " · add manually in the app"
        extra = f" · used by {s.get('competitors_using', 0)} competitors" if s.get("competitors_using") else ""
        return f"- **{s.get('title') or 'Original audio'}** — {s.get('artist') or ''}{extra}{tag} · {s.get('url') or ''}"
    out = [f"# {prof['name']} — Instagram trend report {L['date']}", f"Niche: {prof['niche']} ({prof['sub_niche']}). Mood: {prof.get('mood')}.", "",
           f"Competitors studied: {', '.join('@' + c for c in L['competitors']) or 'none yet (discovery runs first)'}", "",
           "## Top 10 audio opportunities"] + ([line(s) for s in L["top_audio"]] or ["- none yet"]) + [
           "", "## Emerging sounds"] + ([line(s) for s in L["emerging"]] or ["- none detected yet (needs 2+ days of sound history)"]) + [
           "", "## Most-used sounds among successful competitors"] + ([line(s) for s in L["competitor_sounds"]] or ["- none yet"]) + [
           "", "## Oversaturated - avoid"] + ([line(s) for s in L["avoid"]] or ["- none"]) + [
           "", "## Best competitor Reels"] + ([f"- @{r['creator']}: {r['plays']:,} views, {r['likes']:,} likes · {r['url']} · sound: {r['audio_title'] or '-'}" for r in L["best_reels"]] or ["- none yet"]) + [
           "", "## Formats and hooks"] + ([f"- {f}" for f in L["formats"]] or ["- not enough data yet"]) + [
           "", "## Run log"] + [f"- {x}" for x in L["log"]] + [f"- Apify spent this month: ${L['apify_spent_this_month']}"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ before a video posts
def recommend(brand: str, topic: str = "", mood: str = "", seconds: float = 30, has_voice: bool | None = None, n: int = 3, live: bool = True) -> dict:
    """Ranked audio for one video. Only licensed tracks are 'attach'; the rest come as name + link to add by hand.
    Returns {"options": [], "why": ...} when nothing fits (never force music)."""
    prof = config()["pages"].get(brand)
    if not prof:
        return {"options": [], "why": f"no trend profile for {brand}"}
    voice = prof.get("has_voice", True) if has_voice is None else has_voice
    d = DATA / brand
    L, lic = _load(d / "latest.json", {}), _load(d / "licensed.json", {})
    pool = list(L.get("top_audio", []))
    if live:
        for q in [mood] if mood else prof.get("music_queries", [])[:1]:
            try:
                for t in sources.licensed(brand, q):
                    if t["audio_id"] not in {p["audio_id"] for p in pool}:
                        pool.append({"audio_id": t["audio_id"], "title": t["title"], "artist": t["artist"], "licensed": True, "score": 1.5, "seconds": t["seconds"], "url": t.get("link", "")})
            except sources.Skip:
                pass
    recent = set(_load(d / "used.json", [])[-10:])      # no song twice within 10 posts
    opts = []
    for p in pool:
        if p.get("saturated") or p.get("original") or p["audio_id"] in recent:
            continue
        secs = p.get("seconds") or (lic.get(p["audio_id"]) or {}).get("seconds") or 0
        if secs and secs < seconds * .8:      # too short to cover the video
            continue
        role = "background" if voice else "primary"
        vol = {"audio_volume": 18, "video_volume": 100} if voice else {"audio_volume": 45, "video_volume": 85}
        opts.append({**{k: p.get(k) for k in ("audio_id", "title", "artist", "url", "score", "emerging", "competitors_using")},
                     "role": role, "attach": bool(p.get("licensed")), **vol,
                     "how": "attached automatically when this page's attach_music is on" if p.get("licensed") else
                            f"add by hand in the Instagram app: search '{p.get('title')}' by {p.get('artist') or 'unknown'} ({p.get('url')})",
                     "timing": "starts at the track's beginning (the API has no start offset); the video's own sound stays underneath"})
    opts.sort(key=lambda o: -(o["score"] or 0))
    if not opts or (opts[0]["score"] or 0) < 1:
        return {"options": [], "why": "no track in the page's trend data fits this video well enough"}
    return {"options": opts[:n], "why": f"{len(opts)} fitting tracks for a {seconds:.0f} s {'voice' if voice else 'wordless'} video, mood '{mood or prof.get('mood')}'"}


def remember_used(brand: str, audio_id: str) -> None:
    f = DATA / brand / "used.json"
    _save(f, (_load(f, []) + [audio_id])[-50:])


def run_all(ask=None) -> dict:
    """The daily job: every connected page gets its own research and report."""
    cfg = config()
    out = {}
    for brand, prof in pages(ask=ask).items():
        try:
            out[brand] = research(brand, prof, cfg.get("budget", {}))
            print(f"trends {brand}: {len(out[brand]['top_audio'])} audio options, competitors {out[brand]['competitors']}; " + " | ".join(out[brand]["log"]), flush=True)
        except Exception as e:  # noqa: BLE001 - one page failing never stops the others
            print(f"trends {brand} failed: {type(e).__name__}: {str(e)[:300]}", flush=True)
    return out

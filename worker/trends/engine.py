"""Instagram Trend Intelligence Engine: one trend researcher per Instagram page. Budget $0 (docs/TRENDS.md).

Every day, for every page (worker/trends/pages.py):
  AUTOMATIC  1. licensed + trending music for the page's moods (Instagram Audio API)
             2. competitors' recent Reels: views, likes, comments, caption, date, link (Business Discovery)
             3. once a week: new competitor candidates suggested by free Gemini, each verified by Business Discovery
                (real account, posts Reels in THIS niche, performs consistently) before it is used
             4. hooks and formats from the best competitor Reels (patterns only, never their words)
  MANUAL     5. data/trends/inbox.csv: sounds a person noted in Instagram Edits / the app, TikTok Creative Center,
                Snaplytics, or under a competitor Reel. Each is matched to Instagram's licensed library when possible.
  OUTPUT     data/trends/<page>/: reels.json, creators.json, sounds.json, licensed.json, latest.json, reports/<date>.md

recommend() ranks tracks for one video before it posts and may return nothing (never forces music). Nothing here publishes.
"""
from __future__ import annotations

import json
import re
import statistics
from datetime import date, timedelta
from pathlib import Path

from . import learn, sources
from .pages import DATA, config, pages

KEEP_DAYS = 90
SATURATED_USES = 1_500_000      # Reels using a sound: over this, everyone has heard it
SATURATED_DAYS = 14             # on the charts this many days = worn out
MIN_MEDIAN_VIEWS = 10_000       # a competitor must be successful most of the time, not once
MANUAL_LINKS = {
    "edits": "Instagram Edits app > Audio > Trending (phone)",
    "instagram_app": "Instagram app > Reels > camera > Audio > Trending (phone)",
    "tiktok_cc": "https://ads.tiktok.com/business/creativecenter/inspiration/popular/music/pc/en (filter: Approved for business use)",
    "snaplytics": "https://instagram-trending.snaplytics.io/",
}


def today() -> str:
    return date.today().isoformat()


def _load(f: Path, default):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


def _save(f: Path, x) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


def _norm(x) -> str:
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


# ------------------------------------------------------------------ niche guard: never learn from unrelated niches
def relevance(text: str, prof: dict) -> float:
    words = [w.lower() for w in prof.get("relevance", [])]
    t = text.lower()
    return sum(1 for w in words if w in t) / max(len(words), 1)


def in_niche(captions: list[str], prof: dict) -> bool:
    hits = [relevance(c, prof) > 0 for c in captions if c]
    return bool(hits) and sum(hits) / len(hits) >= .5


# ------------------------------------------------------------------ competitors (Business Discovery)
def reels_of(acc: dict) -> list[dict]:
    out = []
    for m in acc.get("media", []):
        if m.get("media_product_type") != "REELS" and m.get("media_type") != "VIDEO":
            continue
        out.append({"id": m["id"], "creator": acc["username"], "plays": int(m.get("view_count") or 0), "likes": int(m.get("like_count") or 0),
                    "comments": int(m.get("comments_count") or 0), "posted": m.get("timestamp", ""), "caption": m.get("caption") or "",
                    "url": m.get("permalink", ""), "audio": None, "source": "business_discovery", "seen": today()})
    return out


def creator_stats(rs: list[dict], prof: dict, followers: int = 0, seed: bool = False) -> dict:
    """Consistency beats one viral video: median views, sample size, and the top quarter not far above the median."""
    plays = sorted((r["plays"] for r in rs), reverse=True)
    med = statistics.median(plays) if plays else 0
    eng = statistics.median([(r["likes"] + 3 * r["comments"]) / r["plays"] for r in rs if r["plays"]] or [0])
    niche = seed or in_niche([r["caption"] for r in rs], prof)
    consistent = len(rs) >= 5 and med >= MIN_MEDIAN_VIEWS and plays[len(plays) // 4] <= med * 6      # successful most of the time, not carried by one outlier
    score = med * min(1, len(rs) / 8) * (1 if consistent else .4) if niche else 0
    return {"reels": len(rs), "median_views": int(med), "best_views": plays[0] if plays else 0, "engagement": round(eng, 4),
            "followers": followers, "in_niche": niche, "consistent": consistent, "score": round(score), "seed": seed, "checked": today()}


def suggest_candidates(prof: dict, known: list[str], ask) -> list[str]:
    STR = {"type": "STRING"}
    r = json.loads(ask({"contents": [{"parts": [{"text": f"""List 12 real Instagram usernames of creators or brands that consistently get high views on Reels in this exact niche:
{prof['niche']} - {prof['sub_niche']}. Only accounts you are confident exist, posting this niche regularly (not one viral video). Exclude: {', '.join(known) or 'none'}.
Usernames only, without @."""}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .4,
        "responseSchema": {"type": "OBJECT", "required": ["usernames"], "properties": {"usernames": {"type": "ARRAY", "items": STR}}}}}))
    return [u.lstrip("@").strip().lower() for u in r.get("usernames", []) if re.fullmatch(r"@?[A-Za-z0-9._]{2,30}", u.strip())]


# ------------------------------------------------------------------ manual sounds (inbox.csv)
def sound_key(row: dict) -> str:
    return row.get("audio_id") or f"m:{_norm(row['sound'])[:40]}|{_norm(row.get('artist'))[:20]}"


def merge_inbox(brand: str, sounds: dict) -> int:
    n = 0
    for r in sources.inbox():
        if r["page"] not in (brand, "all", ""):
            continue
        k = sound_key(r)
        s = sounds.setdefault(k, {"title": r["sound"], "artist": r["artist"], "audio_id": r["audio_id"], "link": r["link"], "sightings": []})
        sig = {"date": r["date"] or today(), "source": r["source"], "rank": r["rank"], "uses": sources.uses_number(r["uses"]), "note": r["note"]}
        if sig not in s["sightings"]:
            s["sightings"].append(sig)
            n += 1
        s["link"] = s.get("link") or r["link"]
        s["original"] = bool(s.get("original")) or "original audio" in (r["sound"] + " " + r["note"]).lower() or "voice" in r["note"].lower()
    return n


def match_licensed(brand: str, sounds: dict, lic: dict, max_lookups: int = 15) -> None:
    """Is a manually noted sound in Instagram's licensed library? Then it can be attached; else it stays 'add by hand'."""
    done = 0
    for s in sounds.values():
        if s.get("licensed_id") or s.get("original") or s.get("checked_licensed") == today():
            continue
        if s.get("audio_id") and s["audio_id"] in lic:
            s["licensed_id"] = s["audio_id"]
            continue
        if done >= max_lookups:
            break
        done += 1
        s["checked_licensed"] = today()
        try:
            for t in sources.licensed(brand, f"{s['title']} {s.get('artist', '')}".strip(), hours=24 * 7):
                if _norm(t["title"]) == _norm(s["title"]) and (not s.get("artist") or _norm(t["artist"])[:5] == _norm(s["artist"])[:5]):
                    s["licensed_id"] = t["audio_id"]
                    lic.setdefault(t["audio_id"], {**t, "first_seen": today(), "last_seen": today(), "queries": ["matched"], "trending_days": 0})
                    break
        except sources.Skip:
            break


def sound_stats(sounds: dict) -> dict:
    out = {}
    for k, s in sounds.items():
        sig = s.get("sightings", [])
        days = sorted({x["date"] for x in sig})
        srcs = sorted({x["source"] for x in sig})
        uses = max([x["uses"] for x in sig] or [0])
        ranks = sorted((x["date"], int(x["rank"])) for x in sig if str(x["rank"]).isdigit())
        rising = len(ranks) >= 2 and ranks[-1][1] < ranks[0][1]
        first = days[0] if days else today()
        fresh = (date.today() - date.fromisoformat(first)).days <= 7
        comp = sum(x["source"] == "competitor_reel" for x in sig)
        out[k] = {"title": s["title"], "artist": s.get("artist", ""), "link": s.get("link") or "", "original": bool(s.get("original")),
                  "licensed_id": s.get("licensed_id", ""), "sources": srcs, "days_seen": len(days), "first_seen": first, "uses": uses, "rising": rising,
                  "competitor_reels": comp, "recurring": len(srcs) >= 2 or len(days) >= 2 or comp >= 2,
                  "emerging": fresh and (rising or len(srcs) >= 2) and uses < SATURATED_USES,
                  "saturated": uses >= SATURATED_USES or len(days) >= SATURATED_DAYS}
    return out


# ------------------------------------------------------------------ hooks and formats (patterns only)
def formats(best: list[dict], ask=None) -> list[str]:
    if not best:
        return []
    first = [re.split(r"[.!?\n]", r["caption"].strip())[0] for r in best if r.get("caption")]
    q = sum(f.strip().endswith("?") or f.lower().startswith(("why", "how", "what", "did you", "ever")) for f in first)
    num = sum(bool(re.match(r"^\d", f.strip())) for f in first)
    you = sum(bool(re.search(r"\byou(r)?\b", f.lower())) for f in first)
    out = [f"caption hooks of the best {len(first)} Reels: {q} open with a question, {num} with a number, {you} speak to 'you'"]
    if ask and len(first) >= 4:
        try:
            r = json.loads(ask({"contents": [{"parts": [{"text": "These are the first lines of the most-viewed Reels in one niche:\n" + "\n".join(f"- {f[:140]}" for f in first[:15]) +
                "\nDescribe 4 reusable hook PATTERNS (structure only, never copying their words), each max 18 words."}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": .3, "responseSchema": {"type": "OBJECT", "required": ["patterns"],
                    "properties": {"patterns": {"type": "ARRAY", "items": {"type": "STRING"}}}}}}))
            out += [f"pattern: {p}" for p in r.get("patterns", [])[:4]]
        except Exception:  # noqa: BLE001 - the counts above still stand
            pass
    out.append("editing style and audio: no free API gives these - open the best Reels' links (manual)")
    return out


# ------------------------------------------------------------------ the daily run for one page
def research(brand: str, prof: dict, ask=None, week_day: int | None = None) -> dict:
    d = DATA / brand
    reels, sounds, lic = _load(d / "reels.json", []), _load(d / "sounds.json", {}), _load(d / "licensed.json", {})
    creators, cands = _load(d / "creators.json", {}), _load(d / "candidates.json", {})
    log = []
    seeds = [s.lstrip("@").lower() for s in prof.get("seed_competitors", [])]
    watch = bool(prof.get("watch_only"))
    if watch:
        sources.KEYS_FROM[brand] = prof.get("keys_from", "ntm")

    # 1. licensed + trending music (automatic; not for research-only pages)
    for q in ([] if watch else [""] + prof.get("music_queries", [])):
        try:
            got_l = sources.licensed(brand, q)
            if q == "":
                trend_positions(brand, [t["audio_id"] for t in got_l])
            for t in got_l:
                old = lic.get(t["audio_id"], {})
                lic[t["audio_id"]] = {**t, "first_seen": old.get("first_seen", today()), "last_seen": today(),
                                      "queries": sorted(set(old.get("queries", [])) | {q or "trending"}),
                                      "trending_days": old.get("trending_days", 0) + (q == "" and old.get("last_seen") != today())}
        except sources.Skip as e:
            log.append(f"licensed music: {e}")
            break
    log.append(f"licensed music: {len(lic)} tracks known")

    # 2. competitors' Reels (automatic, Business Discovery)
    comp = list(dict.fromkeys(seeds + [c for c, v in creators.items() if v.get("in_niche") and v.get("consistent")]))[:8]
    got, bd_ok = 0, True
    for u in comp:
        try:
            acc = sources.discover(brand, u)
        except sources.Skip as e:
            log.append(f"competitors: {e}")
            bd_ok = "business discovery needs" not in str(e)
            if not bd_ok:
                break
            continue
        rs = reels_of(acc)
        creators[u] = creator_stats(rs, prof, acc.get("followers", 0), u in seeds)
        have = {r["id"]: r for r in reels}
        for r in rs:
            have[r["id"]] = {**have.get(r["id"], {}), **r, "audio": (have.get(r["id"]) or {}).get("audio")}
        reels = list(have.values())
        got += len(rs)
    if comp and bd_ok:
        log.append(f"competitors: {got} Reels from {len(comp)} accounts")

    # 3. weekly: new candidates (free Gemini suggests, Business Discovery verifies)
    wd = date.today().weekday() if week_day is None else week_day
    if ask and bd_ok and not watch and (wd == 0 or len(creators) < 3):
        try:
            checked = 0
            for u in suggest_candidates(prof, list(creators) + list(cands), ask)[:8]:
                checked += 1
                try:
                    acc = sources.discover(brand, u)
                except sources.Skip as e:
                    cands[u] = {"checked": today(), "rejected": str(e)[:120]}
                    continue
                st = creator_stats(reels_of(acc), prof, acc.get("followers", 0))
                cands[u] = st
                if st["in_niche"] and st["consistent"]:
                    creators[u] = st
                    ids = {x["id"] for x in reels}
                    reels += [r for r in reels_of(acc) if r["id"] not in ids]
            ok = sum(1 for v in cands.values() if v.get("checked") == today() and v.get("consistent") and v.get("in_niche"))
            log.append(f"candidates: {checked} suggested by AI and checked, {ok} verified in niche and consistent")
        except Exception as e:  # noqa: BLE001
            log.append(f"candidates skipped: {type(e).__name__}")

    # 4. manual sounds (inbox.csv) and their licensed matches
    log.append(f"manual inbox: {merge_inbox(brand, sounds)} new sightings")
    match_licensed(brand, sounds, lic)

    # 5. analyse
    _BRAND["current"] = brand
    cut = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
    reels = sorted((r for r in reels if (r.get("posted") or r["seen"])[:10] >= cut), key=lambda r: -r["plays"])[:3000]
    stats = sound_stats(sounds)
    good = {c for c, v in creators.items() if v.get("in_niche")}
    best = [r for r in reels if r["creator"] in good][:10]
    latest = {"page": brand, "date": today(), "profile": {k: prof.get(k) for k in ("niche", "sub_niche", "mood", "has_voice")},
              "competitors": sorted(good, key=lambda c: -creators[c]["score"]), "log": log,
              "top_audio": top_audio(stats, lic, prof)[:10],
              "emerging": [dict(key=k, **s) for k, s in stats.items() if s["emerging"]][:10],
              "recurring": sorted((dict(key=k, **s) for k, s in stats.items() if s["recurring"]), key=lambda s: (-s["competitor_reels"], -len(s["sources"])))[:10],
              "avoid": [dict(key=k, **s) for k, s in stats.items() if s["saturated"]][:10],
              "best_reels": best, "formats": formats(best, ask),
              "learned": learn.learn(brand, reels, list(dict.fromkeys(seeds + sorted(good))), prof, ask),
              "rising": [dict(audio_id=a, title=t["title"], artist=t["artist"], url=t.get("link", ""), licensed=True) for a, t in lic.items() if movement(brand, a) == "rising"][:10],
              "declining": [dict(audio_id=a, title=t["title"], artist=t["artist"], url=t.get("link", ""), licensed=True) for a, t in lic.items() if movement(brand, a) in ("declining", "dropped")][:10]}
    for f, x in (("reels", reels), ("creators", creators), ("candidates", cands), ("sounds", sounds), ("licensed", lic), ("latest", latest)):
        _save(d / f"{f}.json", x)
    (d / "reports").mkdir(parents=True, exist_ok=True)
    (d / "reports" / f"{today()}.md").write_text(report(brand, prof, latest), encoding="utf-8")
    return latest


_BRAND = {"current": ""}


def brand_of(_lic) -> str:
    return _BRAND["current"]


def trend_positions(brand: str, ids: list[str]) -> None:
    """Keep each day's order of Instagram's trending list for this page: the history behind rising / declining."""
    f = DATA / brand / "trending_history.json"
    h = _load(f, {})
    h[today()] = ids[:50]
    _save(f, {k: h[k] for k in sorted(h)[-60:]})


def movement(brand: str, aid: str) -> str:
    """rising / declining / steady / new, comparing today's trending position with 3+ days ago (COMPUTED from the API's order)."""
    h = _load(DATA / brand / "trending_history.json", {})
    days = sorted(h)
    if not days or aid not in h[days[-1]]:
        return "dropped" if any(aid in h[d] for d in days[-4:-1]) else ""
    now = h[days[-1]].index(aid)
    older = [h[d].index(aid) for d in days[:-1][-7:-2] if aid in h[d]]
    if not older:
        return "new" if len(days) > 1 else ""
    then = sum(older) / len(older)
    return "rising" if now < then - 2 else "declining" if now > then + 2 else "steady"


def top_audio(stats: dict, lic: dict, prof: dict) -> list[dict]:
    """Ranked opportunities: seen across sources and competitor Reels, rising, not worn out; licensed ones can be attached."""
    rows = []
    for k, s in stats.items():
        if s["original"] or s["saturated"]:
            continue
        sc = 2 * len(s["sources"]) + 3 * s["competitor_reels"] + (4 if s["emerging"] else 0) + (2 if s["rising"] else 0) + (2 if s["licensed_id"] else 0)
        rows.append({"audio_id": s["licensed_id"], "key": k, "score": sc, "title": s["title"], "artist": s["artist"], "licensed": bool(s["licensed_id"]),
                     "url": s["link"], "sources": s["sources"], "emerging": s["emerging"], "competitor_reels": s["competitor_reels"]})
    taken = {r["audio_id"] for r in rows if r["audio_id"]}
    for aid, t in lic.items():
        if aid in taken:
            continue
        mood = bool(set(t.get("queries", [])) & set(prof.get("music_queries", [])))
        sc = 1 + min(t.get("trending_days", 0), 5) * .6 + (1 if mood else 0)
        mv = movement(brand_of(lic), aid)
        sc += {"rising": 1.5, "declining": -1.5}.get(mv, 0)
        rows.append({"audio_id": aid, "key": aid, "score": round(sc, 1), "title": t["title"], "artist": t["artist"], "licensed": True, "url": t.get("link", ""),
                     "sources": ["instagram_audio_api"], "emerging": False, "competitor_reels": 0, "seconds": t.get("seconds"),
                     "ads_eligible": t.get("ads_eligible"), "movement": mv})
    return sorted(rows, key=lambda r: -r["score"])


def report(brand: str, prof: dict, L: dict) -> str:
    def line(s):
        tag = (f"returned by Instagram's Audio API as authorized for third-party use{'' if s.get('ads_eligible') is None else (', ads-eligible' if s.get('ads_eligible') else ', NOT ads-eligible')}"
               if s.get("licensed") or s.get("licensed_id") else "not found in what the Audio API returns to us - add by hand in the app if the app allows it")
        return f"- **{s.get('title')}** — {s.get('artist') or '?'} · {tag} · sources: {', '.join(s.get('sources') or []) or '-'} · {s.get('url') or s.get('link') or ''}"
    need = [r for r in L["best_reels"] if not r.get("audio")][:5]
    out = [f"# {prof['name']} — Instagram trend report {L['date']}", f"Niche: {prof['niche']} — {prof['sub_niche']}. Mood: {prof.get('mood')}.", "",
           f"Competitors studied (automatic, Business Discovery): {', '.join('@' + c for c in L['competitors']) or 'none yet'}", "",
           "## Top 10 audio opportunities"] + ([line(s) for s in L["top_audio"]] or ["- none yet"]) + [
           "", "## Emerging sounds (from the manual inbox)"] + ([line(s) for s in L["emerging"]] or ["- none yet: needs sounds noted in data/trends/inbox.csv"]) + [
           "", "## Recurring sounds (several sources or competitor Reels)"] + ([line(s) for s in L["recurring"]] or ["- none yet"]) + [
           "", "## Oversaturated - avoid"] + ([line(s) for s in L["avoid"]] or ["- none"]) + [
           "", "## Best competitor Reels (automatic)"] + ([f"- @{r['creator']}: {r['plays']:,} views, {r['likes']:,} likes, {r['posted'][:10]} · {r['url']}" for r in L["best_reels"]]
                                                       or ["- none yet (Business Discovery not connected yet, or no verified competitors)"]) + [
           "", "## What is working for the pages we learn from, and why (fed to the writers)"] + (
               [f"- MEASURED: {m}" for m in (L.get("learned") or {}).get("measured", [])] +
               [f"- {w['what']} - why: {w['why']} - for us: {w['apply']} ({w['label']})" for w in (L.get("learned") or {}).get("why", [])] +
               [f"- breakout: @{b['creator']} {b['views']:,} views = {b['ratio']}x its usual · {b['url']}" for b in (L.get("learned") or {}).get("breakouts", [])[:6]]
               or ["- not enough Reels yet"]) + [
           "", "## Hooks and formats"] + ([f"- {f}" for f in L["formats"]] or ["- not enough data yet"]) + [
           "", "## Manual research today (about 5 minutes, optional)",
           f"Add what you see to data/trends/inbox.csv (or tell Claude and it adds them). Page = {brand} or all."] + [f"- {k}: {v}" for k, v in MANUAL_LINKS.items()] + (
           ["- Which sound do these top competitor Reels use? (source competitor_reel)"] + [f"  - {r['url']}" for r in need] if need else []) + [
           "", "## Run log"] + [f"- {x}" for x in L["log"]] + ["- cost: $0 (free official APIs and manual notes only)"]
    return "\n".join(out[:2] + research_section(L) + out[2:] + health_section(L)) + "\n"


def research_section(L: dict) -> list[str]:
    R = L.get("research")
    if not R:
        return []
    out = ["", "## Content ideas (ideas scoring 7+/10 with a checked fact go to the writer automatically)",
           "Each idea cites real evidence. VERIFIED = numbers published by the source; relevance and audience are the AI's ESTIMATE."]
    for n, i in enumerate(R.get("ideas", []), 1):
        st = {"auto_approved": f"✅ SENT TO THE WRITER (teaches the checked fact: {i.get('lesson_name', '')})"}.get(i.get("status"), f"✖ not used: {i.get('reason', 'not rated')}")
        out += [f"### {n}. {i['title']}", f"- {st}" + (f" · marks {i['marks']}" if i.get("marks") else ""), f"- angle: {i['angle']}", f"- why now: {i['why']}", f"- who it helps: {i['audience']}",
                f"- hooks: " + " | ".join(i.get("hooks", [])), f"- story: {i['story']} · format: {i['format']}",
                f"- verified signal: {i['signal']['verified_views_in_cited_videos']:,} views in the cited videos ({', '.join(i['signal']['cited_sources'])})"] + [
                f"  - {e['id']} {e['source']} {e['date']}: {e['title']} · {e['url']}" + (f" · {', '.join(f'{k} {v:,}' for k, v in e['metrics_verified'].items())}" if e["metrics_verified"] else "")
                for e in i["evidence"]]
    if not R.get("ideas"):
        out.append("- no ideas today (no evidence, or the AI route was unavailable) - nothing is made up to fill the gap")
    out += ["", "## Most-viewed niche videos (YouTube, verified)"] + ([f"- {v['creator']}: {v['metrics'].get('viewCount', 0):,} views, {v['date']} · {v['title'][:90]} · {v['url']}" for v in R.get("top_videos", [])] or ["- none today"])
    out += ["", "## Questions people ask (verified quotes / titles)"] + ([f"- {q[:160]}" for q in R.get("questions", [])] or ["- none today"])
    out += ["", "## Interest (Wikipedia pageviews: verified counts, computed trend)"] + ([f"- {e['title']}: {e['metrics']['views_last_7_days']:,} views in 7 days, trend x{e['computed']['trend_ratio']} vs the 3 weeks before" for e in R.get("interest", [])] or ["- none"])
    out += ["", "## News and trending searches (headlines with dates and links; no metrics)"] + ([f"- {e.get('date') or '?'} {e['source']}: {e['title'][:120]} · {e['url']}" for e in R.get("news", [])] or ["- none today"])
    t = R.get("topics", {})
    out += ["", f"## Emerging terms (computed from {t.get('days_of_history', 0)} day(s) of evidence history)"] + ([f"- {x['term']}: {x['recent_per_day']}/day lately vs {x['before_per_day']}/day before" for x in t.get("emerging_terms", [])] or ["- needs more days of history"])
    out += ["", "## Formats of the most-viewed niche videos (computed from verified numbers)"] + [f"- {x}" for x in R.get("formats", []) or ["- none"]]
    out += ["", "## Research log"] + [f"- {x}" for x in R.get("log", [])]
    return out


def health_section(L: dict) -> list[str]:
    H = L.get("health") or {}
    if not H:
        return []
    return ["", "## Keys and permissions (checked today)"] + ([f"- ⚠ {x}" for x in H.get("problems", [])] or ["- all keys answer; nothing expires within 14 days"])


# ------------------------------------------------------------------ before a video posts
def recommend(brand: str, topic: str = "", mood: str = "", seconds: float = 30, has_voice: bool | None = None, n: int = 3, live: bool = True) -> dict:
    """Ranked audio for one video. Licensed tracks may be attached; others come as name + link to add by hand.
    Returns no options when nothing fits (never force music)."""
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
                    if t["audio_id"] not in {p.get("audio_id") for p in pool}:
                        pool.append({"audio_id": t["audio_id"], "key": t["audio_id"], "title": t["title"], "artist": t["artist"], "licensed": True,
                                     "score": 1.5, "seconds": t["seconds"], "url": t.get("link", ""), "sources": ["instagram_audio_api"]})
            except sources.Skip:
                pass
    recent = set(_load(d / "used.json", [])[-10:])      # no song twice within 10 posts
    opts = []
    for p in pool:
        if p.get("saturated") or p.get("original") or (p.get("audio_id") or p.get("key")) in recent:
            continue
        secs = p.get("seconds") or (lic.get(p.get("audio_id") or "") or {}).get("seconds") or 0
        if secs and secs < seconds * .8:      # too short to cover the video
            continue
        vol = {"audio_volume": 18, "video_volume": 100} if voice else {"audio_volume": 45, "video_volume": 85}
        commercial_ok = not prof.get("commercial") or p.get("ads_eligible") is True      # a business page needs tracks cleared for commercial (ads) use
        opts.append({**{k: p.get(k) for k in ("audio_id", "title", "artist", "url", "score", "emerging", "sources", "ads_eligible")}, "role": "background" if voice else "primary",
                     "attach": bool(p.get("licensed") and p.get("audio_id") and commercial_ok), **vol,
                     "rights": "returned by Instagram's Audio API to this account as authorized for third-party use; not a legal copyright clearance"
                               + ("" if commercial_ok else "; NOT marked ads-eligible, so not attached on this business page"),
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


def run_all(ask=None, with_research: bool = True, only: list[str] | None = None) -> dict:
    import os
    from . import health, research as R
    out = {}
    allp = pages(ask=ask)
    if only:
        allp = {k: v for k, v in allp.items() if k in only}
    try:
        H = health.check(list(allp), notify=bool(os.environ.get("GITHUB_ACTIONS")))
    except Exception as e:  # noqa: BLE001
        H = {"problems": [f"key check failed: {type(e).__name__}"]}
    for brand, prof in allp.items():
        try:
            out[brand] = research(brand, prof, ask)
            if with_research and prof.get("research"):
                out[brand]["research"] = R.run(brand, prof, ask)
            out[brand]["health"] = {"problems": [x for x in H.get("problems", []) if x.startswith(brand + ":") or x.startswith("YouTube")]}
            (DATA / brand / "reports" / f"{today()}.md").write_text(report(brand, prof, out[brand]), encoding="utf-8")
            print(f"trends {brand}: {len(out[brand]['top_audio'])} audio options; " + " | ".join(out[brand]["log"]), flush=True)
        except Exception as e:  # noqa: BLE001 - one page failing never stops the others
            print(f"trends {brand} failed: {type(e).__name__}: {str(e)[:300]}", flush=True)
    return out

"""Which research recommendations each of our videos really used - measured after production ($0, no API calls).

Owner 2026-12-31: "After production, record which recommendations were actually implemented." and "I want a research
system that measurably improves the quality of our actual videos."

For every published video of a channel (factory jobs on main; Little Orbit / Acorn Lane Pals from their history.json):
1. Find the competitor snapshot the writer saw: the latest data/research/<page>/history/<date>.json saved before the
   video's 'created' time (research changes once a day, so this is the block that was in the writer's prompt).
2. Check each of that snapshot's "improvements to test" against the finished video: title features from the title,
   length from the real duration, pace from script lines / duration, topic from title + summary. A check that cannot be
   measured for this video (no duration, no script) is stored as null, never guessed.
3. effect(page): once 72-hour views exist (data/learning/<page>/views.json, filled by the daily learning run),
   videos that used a recommendation are compared with those that did not. Too few videos = "not enough data yet".
Output: data/research/<page>/applied.json (one record per video, saved after each one). One file per channel.
"""
from __future__ import annotations

import statistics
from pathlib import Path

MIN_EACH = 4          # videos needed on each side before an effect is claimed


def _file(page: str) -> Path:
    from worker.trends import competitors
    return competitors._dir(page) / "applied.json"


def snapshot_for(page: str, created: str) -> dict | None:
    from worker.trends import competitors
    best = None
    for s in competitors.history(page):
        if s.get("saved_at", "") <= created:
            best = s
    return best


def check(c: dict, v: dict) -> bool | None:
    """True/False when measurable for this video, None when not (never guessed)."""
    from worker.trends import competitors
    k = c.get("check", "")
    if k in ("question", "number", "you", "why_how"):
        return bool(competitors.feats({"title": v.get("title", "")})[k]) if v.get("title") else None
    if k in ("short", "long"):
        s = v.get("seconds")
        return None if not s else (s <= 60 if k == "short" else s >= 480)
    if k.startswith("topic:"):
        w = k.split(":", 1)[1]
        return w in (v.get("title", "") + " " + v.get("topic", "")).lower()
    if k.startswith("len:"):
        s, target = v.get("seconds"), float(k.split(":", 1)[1])
        return None if not s else abs(s - target) / target <= 0.3
    if k.startswith("words:"):
        import re
        return abs(len(re.findall(r"[a-z0-9']+", v.get("title", "").lower())) - float(k.split(":", 1)[1])) <= 2 if v.get("title") else None
    if k.startswith("pace:"):
        if not v.get("lines") or not v.get("seconds"):
            return None
        target = float(k.split(":", 1)[1])
        return abs(v["lines"] / v["seconds"] * 60 - target) / target <= 0.3
    return None


def record(page: str) -> list[str]:
    from worker.trends import competitors
    f = _file(page)
    done = competitors._load(f, {})
    log, added = [], 0
    for v in competitors.ours(page, days=60):
        if v["job"] in done:
            continue
        snap = snapshot_for(page, v.get("created", ""))
        if not snap:
            continue                                  # written before competitor research existed: nothing to record
        recs = [{"id": c["id"], "text": c["text"], "applied": check(c, v)} for c in snap.get("improvements", [])]
        done[v["job"]] = {"title": v["title"], "created": v["created"], "youtube_id": v.get("youtube_id"), "research_date": snap["date"],
                          "recommendations": recs, "measured": {"seconds": v.get("seconds"), "lines": v.get("lines")}}
        competitors._save(f, done)                    # saved after each video
        added += 1
    if added:
        log.append(f"applied: {added} new video(s) checked against the research their writer saw")
    return log


def effect(page: str) -> dict:
    """Per recommendation: how many of our videos used it, and (with enough 72-hour views) whether they did better."""
    from worker.trends import competitors
    done = competitors._load(_file(page), {})
    views = competitors._load(Path(__file__).resolve().parents[2] / "data" / "learning" / page / "views.json", {})
    by: dict[str, dict] = {}
    for r in done.values():
        vw = (views.get(r.get("youtube_id") or "") or {}).get("views_72h")
        for x in r["recommendations"]:
            if x["applied"] is None:
                continue
            e = by.setdefault(x["id"], {"used": [], "not": [], "n_used": 0, "n_given": 0})
            e["n_given"] += 1
            e["n_used"] += bool(x["applied"])
            if isinstance(vw, int):
                e["used" if x["applied"] else "not"].append(vw)
    out = {}
    for k, e in by.items():
        note = f"used in {e['n_used']} of {e['n_given']} videos it was suggested for"
        if len(e["used"]) >= MIN_EACH and len(e["not"]) >= MIN_EACH:
            a, b = statistics.median(e["used"]), statistics.median(e["not"])
            note += f"; median 72-hour views {a:,.0f} with it vs {b:,.0f} without"
            if a < b * 0.8:
                note += " - has NOT helped our videos so far, lower priority"
            elif a > b * 1.2:
                note += " - helped our videos so far"
        else:
            note += "; not enough 72-hour views yet to judge"
        out[k] = {"note": note, "used": e["n_used"], "given": e["n_given"]}
    return out

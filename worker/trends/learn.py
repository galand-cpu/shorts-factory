"""What works for the pages we model, and WHY - learned daily from their public Reels (Business Discovery, $0).

1. What does well: each account's BREAKOUT Reels = views far above that account's own median (so a 35K-follower page and
   a 1.6M page are compared fairly), ranked by that ratio, with engagement (likes + 3 x comments per view).
2. Why: the breakouts are compared with the same accounts' ordinary Reels. MEASURED differences (hook type, caption
   length, hashtags, posting hour/day, engagement) are computed from the API's numbers; the free AI then explains the
   pattern (labelled an ESTIMATE). The API gives no video frames, audio or length, so visual reasons are never claimed.
3. Use: lessons_text(page) goes into the writers' prompts - learn the pattern, never copy words, characters or footage.
Output: data/trends/<page>/learned.json
"""
from __future__ import annotations

import json
import re
import statistics
from datetime import date, datetime
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "trends"
BREAKOUT = 1.5        # views >= 1.5 x the account's median = a breakout
TYPICAL = (0.6, 1.4)  # the account's ordinary Reels
MIN_REELS = 5         # an account needs this many Reels before its median means anything


def _first(c: str) -> str:
    return (re.split(r"[.!?\n]", (c or "").strip())[0] or "").strip()


def _feat(r: dict) -> dict:
    f, c = _first(r.get("caption", "")), r.get("caption") or ""
    t = r.get("posted") or ""
    try:
        dt = datetime.fromisoformat(t.replace("Z", "+00:00").replace("+0000", "+00:00"))
        hour, day = dt.hour, dt.strftime("%a")
    except ValueError:
        hour, day = None, ""
    return {"question": f.endswith("?") or f.lower().startswith(("why", "how", "what", "did you", "ever", "when")),
            "number": bool(re.search(r"\d", f)), "you": bool(re.search(r"\byou(r)?\b", f.lower())),
            "words": len(re.findall(r"\w+", re.sub(r"#\w+", "", c))), "hashtags": len(re.findall(r"#\w+", c)),
            "hour_utc": hour, "day": day, "eng": (r["likes"] + 3 * r["comments"]) / r["plays"] if r.get("plays") else 0}


def split(reels: list[dict], accounts: list[str]) -> tuple[list[dict], list[dict]]:
    """(breakouts, typical) across the given accounts; each item gets 'ratio' = views / the account's median."""
    wins, typ = [], []
    for a in accounts:
        rs = [r for r in reels if r.get("creator") == a and r.get("plays")]
        if len(rs) < MIN_REELS:
            continue
        med = statistics.median(r["plays"] for r in rs) or 1
        for r in rs:
            x = {**r, "ratio": round(r["plays"] / med, 2), "account_median": int(med)}
            if x["ratio"] >= BREAKOUT:
                wins.append(x)
            elif TYPICAL[0] <= x["ratio"] <= TYPICAL[1]:
                typ.append(x)
    wins.sort(key=lambda r: -r["ratio"])
    per = {}
    wins = [w for w in wins if per.setdefault(w["creator"], []).append(1) or len(per[w["creator"]]) <= 4][:12]     # max 4 per account
    return wins, typ


def measured(wins: list[dict], typ: list[dict]) -> list[str]:
    """Plain, verifiable differences between breakouts and ordinary Reels (computed, not AI)."""
    if not wins or not typ:
        return []
    W, T = [_feat(r) for r in wins], [_feat(r) for r in typ]
    pct = lambda xs, k: round(100 * sum(x[k] for x in xs) / len(xs))
    med = lambda xs, k: statistics.median([x[k] for x in xs if x[k] is not None] or [0])
    out = [f"breakouts: {len(wins)} Reels at {min(w['ratio'] for w in wins)}-{max(w['ratio'] for w in wins)}x their account's usual views; compared with {len(typ)} ordinary Reels"]
    for k, label in (("question", "open with a question"), ("number", "have a number in the first line"), ("you", "speak to 'you' in the first line")):
        a, b = pct(W, k), pct(T, k)
        if abs(a - b) >= 15:
            out.append(f"{a}% of breakouts {label} vs {b}% of ordinary Reels")
    for k, label in (("words", "caption words"), ("hashtags", "hashtags")):
        a, b = med(W, k), med(T, k)
        if a != b:
            out.append(f"median {label}: {a:g} on breakouts vs {b:g} on ordinary Reels")
    a, b = med(W, "eng"), med(T, "eng")
    if b:
        out.append(f"engagement per view: {a:.3f} on breakouts vs {b:.3f} ({a / b:.1f}x)")
    days = [x["day"] for x in W if x["day"]]
    if days:
        top = max(set(days), key=days.count)
        out.append(f"most breakouts were posted on {top} ({days.count(top)} of {len(days)})")
    return out


def why(wins: list[dict], typ: list[dict], facts: list[str], prof: dict, ask) -> list[dict]:
    """The free AI explains what the breakouts share (an ESTIMATE from captions + numbers, never from the video itself)."""
    if not ask or len(wins) < 2:
        return []
    show = lambda rs: "\n".join(f"- @{r['creator']}: {r['plays']:,} views ({r['ratio']}x usual) | first line: {_first(r.get('caption', ''))[:140]!r}" for r in rs)
    STR = {"type": "STRING"}
    schema = {"type": "OBJECT", "required": ["lessons"], "properties": {"lessons": {"type": "ARRAY", "items": {"type": "OBJECT",
              "required": ["what", "why", "apply", "kind"], "properties": {"what": STR, "why": STR, "apply": STR,
                                                                        "kind": {"type": "STRING", "enum": ["hook", "topic", "emotion", "story", "timing", "format"]}}}}}}
    text = f"""You study why some short videos do far better than usual for animated pages we learn from (our page: {prof.get('niche', '')}: {prof.get('sub_niche', '')}).
BREAKOUT Reels (views far above that account's own median):
{show(wins)}

ORDINARY Reels from the same accounts:
{show(typ[:12])}

MEASURED differences (computed from the numbers):
""" + "\n".join(f"- {f}" for f in facts) + """

Give 4-6 lessons on what the breakouts share and WHY viewers respond to it (curiosity, emotion, relatability, surprise, timing...).
"what": the pattern in one sentence. "why": the viewer psychology behind it. "apply": how OUR page uses the pattern in its own way.
Only use what the captions and numbers show; you cannot see the videos, so never claim anything about visuals, music or length.
Never copy their words, characters or ideas: describe structures. Return JSON."""
    try:
        r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": .3, "responseSchema": schema}}))
        return [dict(x, label="AI ESTIMATE from captions + numbers") for x in r.get("lessons", [])[:6]]
    except Exception:  # noqa: BLE001 - the measured facts still stand
        return []


def learn(page: str, reels: list[dict], accounts: list[str], prof: dict, ask=None) -> dict:
    wins, typ = split(reels, accounts)
    facts = measured(wins, typ)
    out = {"date": date.today().isoformat(), "accounts": accounts, "measured": facts, "why": why(wins, typ, facts, prof, ask),
           "breakouts": [{"creator": w["creator"], "views": w["plays"], "ratio": w["ratio"], "account_median": w["account_median"],
                          "likes": w["likes"], "comments": w["comments"], "posted": (w.get("posted") or "")[:10], "url": w.get("url", ""),
                          "first_line": _first(w.get("caption", ""))[:160]} for w in wins],
           "note": "MEASURED = computed from Instagram's numbers; 'why' = AI ESTIMATE (it cannot see the videos)."}
    (DATA / page).mkdir(parents=True, exist_ok=True)
    (DATA / page / "learned.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def lessons_text(page: str, max_age_days: int = 7) -> str:
    """For the writers' prompts. Empty when nothing was learned recently."""
    f = DATA / page / "learned.json"
    try:
        L = json.loads(f.read_text(encoding="utf-8"))
        if (date.today() - date.fromisoformat(L["date"])).days > max_age_days or not (L.get("measured") or L.get("why")):
            return ""
    except (OSError, ValueError, KeyError):
        return ""
    lines = [f"- measured: {m}" for m in L.get("measured", [])[1:]] + [f"- {w['what']} WHY: {w['why']} FOR US: {w['apply']}" for w in L.get("why", [])]
    return ("\n\nWHAT IS WORKING FOR TOP PAGES WE LEARN FROM (" + ", ".join("@" + a for a in L.get("accounts", [])[:5]) +
            "). Use the PATTERNS in your own way; never copy their words, characters, ideas or look:\n" + "\n".join(lines[:9]))

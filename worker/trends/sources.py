"""Where trend data comes from.

1. Apify (paid per result, from the Free plan's $5/month credit): competitor Reels, keyword discovery, sound trends.
   Every run is capped (maxTotalChargeUsd), the account's real monthly usage is checked first, and this engine
   stops itself at the budget in brand/trends/pages.json. No APIFY_TOKEN = Apify is skipped (never an error).
2. Instagram's own Audio API (free, official): licensed music that may be attached to our Reels, and what is trending.

Every result is cached for a day so the same request is never paid for twice.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .pages import DATA

APIFY = "https://api.apify.com/v2"
ACTORS = {      # chosen 2026-12-23 after comparing the Apify Store (see docs/TRENDS.md)
    "reels": "apify~instagram-reel-scraper",            # a creator's recent Reels with views, likes, audio (Apify's own actor)
    "search": "data-slayer~instagram-search-reels",      # Reels for a keyword: finds creators in the niche
    "audio": "khadinakbar~instagram-audio-scraper",      # sounds: total Reels using them, trend rank now and before
}
PRICE = {"reels": .0026, "search": .0025, "audio": .004}      # USD per item on the Free plan (upper estimates, plus a small start fee)
CACHE = DATA / "_cache"
LEDGER = DATA / "_spend.json"


class Skip(Exception):
    """Apify is not used for this request (no token, over budget, cached failure). The engine carries on without it."""


def _http(method: str, url: str, body: dict | None = None, timeout: int = 120) -> dict | list:
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"null")


def _cached(kind: str, payload: dict, hours: float):
    f = CACHE / f"{kind}-{hashlib.md5(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]}.json"
    if f.exists() and time.time() - f.stat().st_mtime < hours * 3600:
        return f, json.loads(f.read_text(encoding="utf-8"))
    return f, None


# ------------------------------------------------------------------ money: never more than the budget
def month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def spent() -> float:
    led = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}
    return float(led.get(month(), {}).get("usd", 0))


def _book(usd: float, what: str) -> None:
    led = json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}
    m = led.setdefault(month(), {"usd": 0.0, "runs": []})
    m["usd"] = round(m["usd"] + usd, 4)
    m["runs"] = (m["runs"] + [{"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "usd": round(usd, 4), "what": what}])[-200:]
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(led, indent=1), encoding="utf-8")


def account(token: str) -> dict:
    """The Apify account's plan and this month's real usage (read-only)."""
    me = _http("GET", f"{APIFY}/users/me?token={urllib.parse.quote(token)}")["data"]
    lim = _http("GET", f"{APIFY}/users/me/limits?token={urllib.parse.quote(token)}")["data"]
    cur, cap = lim.get("current", {}), lim.get("limits", {})
    return {"plan": str((me.get("plan") or {}).get("id", "")), "used_usd": float(cur.get("monthlyUsageUsd") or 0),
            "limit_usd": float(cap.get("maxMonthlyUsageUsd") or 0)}


def apify(kind: str, actor_input: dict, items: int, budget: dict, what: str, hours: float = 20) -> list[dict]:
    """Run one Apify actor with a hard cost cap. Raises Skip when Apify should not or cannot be used."""
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise Skip("no APIFY_TOKEN (Apify not connected)")
    f, hit = _cached(kind, {"input": actor_input, "items": items}, hours)
    if hit is not None:
        return hit
    cost = round(.01 + PRICE[kind] * items, 4)      # the most this run may charge
    cap = min(float(budget.get("run_cap_usd", .25)), float(budget.get("monthly_usd", 4)) - spent())
    if cost > cap:
        raise Skip(f"{what}: would cost up to ${cost}, only ${max(cap, 0):.2f} left in this month's budget")
    acc = account(token)
    if acc["plan"].upper() != "FREE" and not os.environ.get("APIFY_PAID_OK"):
        raise Skip(f"the Apify account is on the {acc['plan']} plan (can bill overage); the engine only runs on Free unless APIFY_PAID_OK is set")
    if acc["limit_usd"] and acc["used_usd"] + cost > acc["limit_usd"] * .95:
        raise Skip(f"the Apify account has used ${acc['used_usd']:.2f} of ${acc['limit_usd']:.2f} this month")
    q = urllib.parse.urlencode({"token": token, "maxTotalChargeUsd": cost, "maxItems": items, "timeout": 300})
    try:
        run = _http("POST", f"{APIFY}/acts/{ACTORS[kind]}/runs?{q}", actor_input)["data"]
        for _ in range(66):      # up to ~11 minutes
            if run.get("status") in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                break
            time.sleep(10)
            run = _http("GET", f"{APIFY}/actor-runs/{run['id']}?token={urllib.parse.quote(token)}")["data"]
        used = float(run.get("usageTotalUsd") or 0) or cost
        _book(min(used, cost), f"{what} ({ACTORS[kind]}, {run.get('status')})")
        if run.get("status") != "SUCCEEDED" and not run.get("defaultDatasetId"):
            raise Skip(f"{what}: Apify run {run.get('status')}")
        out = _http("GET", f"{APIFY}/datasets/{run['defaultDatasetId']}/items?clean=1&limit={items}&token={urllib.parse.quote(token)}")
    except urllib.error.HTTPError as e:
        raise Skip(f"{what}: Apify HTTP {e.code} {e.read()[:200]!r}") from None
    except (urllib.error.URLError, TimeoutError, KeyError) as e:
        raise Skip(f"{what}: Apify unreachable ({type(e).__name__})") from None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


# ------------------------------------------------------------------ Instagram's official Audio API (free)
def _ig_keys(brand: str) -> tuple[str, str]:
    sfx = "" if brand == "ntm" else f"_{brand.upper()}"
    tok = os.environ.get(f"FB_PAGE_TOKEN{sfx}", "").strip() or os.environ.get(f"IG_TOKEN{sfx}", "").strip()
    return tok, os.environ.get(f"IG_USER_ID{sfx}", "").strip()


def licensed(brand: str, query: str = "", audio_type: str = "music", hours: float = 6) -> list[dict]:
    """Instagram's Audio API: tracks authorised for third-party use (attachable to our Reels). Empty query = trending."""
    tok, uid = _ig_keys(brand)
    if not (tok and uid):
        raise Skip(f"{brand}: Instagram keys missing")
    f, hit = _cached(f"igaudio-{brand}", {"q": query, "t": audio_type}, hours)
    if hit is not None:
        return hit
    q = urllib.parse.urlencode({"audio_type": audio_type, "user_id": uid, "access_token": tok, **({"search_query": query} if query else {})})
    try:
        r = _http("GET", f"https://graph.facebook.com/v22.0/ig_audio?{q}", timeout=40)
    except urllib.error.HTTPError as e:
        raise Skip(f"{brand}: Instagram Audio API {e.code}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise Skip(f"{brand}: Instagram Audio API unreachable ({type(e).__name__})") from None
    out = [{"audio_id": str(x.get("audio_id", "")), "title": x.get("title", ""), "artist": x.get("display_artist") or x.get("ig_username") or "",
            "seconds": round((x.get("duration_in_ms") or 0) / 1000), "type": audio_type, "query": query, "ads_ok": x.get("is_ads_eligible"),
            "link": x.get("on_platform_audio_preview_link") or ""} for x in (r.get("audio") or r.get("data") or []) if x.get("audio_id")]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out), encoding="utf-8")
    return out

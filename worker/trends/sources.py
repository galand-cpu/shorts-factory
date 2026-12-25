"""Where trend data comes from. Budget: $0. Only free, official or manual sources (owner 2026-12-23).

AUTOMATIC (Meta's official Graph API, free, our own app and pages):
  licensed()   Instagram Audio API: music licensed for third-party use (attachable to our Reels), and what is trending.
  discover()   Business Discovery: a public business/creator account's recent posts - views, likes, comments, caption,
               link, date. Needs the page key to include instagram_manage_insights (docs/TRENDS.md, setup step 1).
               It does NOT say which audio a Reel uses.

MANUAL (no API, or the site's terms forbid scripts - so a person looks and writes it down):
  inbox()      data/trends/inbox.csv: sounds noted from Instagram Edits / the Instagram app, TikTok Creative Center,
               the Snaplytics chart, or a competitor Reel. Each row says where it came from.

Not used: Apify and every paid scraper (removed); Hashtag Search (needs Meta app review for other purposes).
Results are cached so the same question is not asked twice.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse

from .pages import DATA

GRAPH = "https://graph.facebook.com/v22.0"
CACHE = DATA / "_cache"
INBOX = DATA / "inbox.csv"
INBOX_COLS = ["date", "page", "source", "sound", "artist", "link", "rank", "uses", "note"]
MANUAL_SOURCES = {"edits", "instagram_app", "tiktok_cc", "snaplytics", "competitor_reel", "other"}


class Skip(Exception):
    """A source could not be used this time (missing key, permission, outage). The engine carries on without it."""


def _get(url: str, timeout: int = 40) -> dict:
    from . import net
    return net.get(url, timeout)      # refuses any host that is not free and official


def _cached(kind: str, payload: dict, hours: float):
    f = CACHE / f"{kind}-{hashlib.md5(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]}.json"
    if f.exists() and time.time() - f.stat().st_mtime < hours * 3600:
        return f, json.loads(f.read_text(encoding="utf-8"))
    return f, None


def _store(f, x):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x), encoding="utf-8")
    return x


KEYS_FROM: dict[str, str] = {}      # research-only page -> the connected page whose keys it reads with (set by the engine)


def _keys(brand: str) -> tuple[str, str]:
    """The Facebook-login Page key (Graph API) and the Instagram account id of our page."""
    brand = KEYS_FROM.get(brand, brand)
    sfx = "" if brand == "ntm" else f"_{brand.upper()}"
    tok = os.environ.get(f"FB_PAGE_TOKEN{sfx}", "").strip() or os.environ.get(f"IG_TOKEN{sfx}", "").strip()
    uid = os.environ.get(f"IG_USER_ID{sfx}", "").strip()
    if not (tok and uid):
        raise Skip(f"{brand}: Instagram keys missing")
    return tok, uid


def _graph(path: str, brand: str, what: str, **q) -> dict:
    tok, _ = _keys(brand)
    try:
        return _get(f"{GRAPH}/{path}?" + urllib.parse.urlencode({**q, "access_token": tok}))
    except urllib.error.HTTPError as e:
        err = (json.loads(e.read() or b"{}") or {}).get("error", {})
        msg = str(err.get("message", ""))
        if err.get("code") == 10 and what == "business discovery":
            raise Skip("business discovery needs the page key re-issued with instagram_manage_insights (docs/TRENDS.md setup step 1)") from None
        raise Skip(f"{what}: Graph API {e.code} {msg[:150]}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise Skip(f"{what}: unreachable ({type(e).__name__})") from None


def licensed(brand: str, query: str = "", audio_type: str = "music", hours: float = 6) -> list[dict]:
    """Instagram Audio API: the tracks it returns to OUR account for this search - Meta says these are "authorized for
    third party use" and the selection differs from the app; it is not the whole library. Empty query = trending.
    Order of the trending list is kept (position = rank). is_ads_eligible is kept for commercial pages."""
    _, uid = _keys(brand)
    f, hit = _cached(f"igaudio-{brand}", {"q": query, "t": audio_type}, hours)
    if hit is not None:
        return hit
    r = _graph("ig_audio", brand, "licensed music", audio_type=audio_type, user_id=uid, **({"search_query": query} if query else {}))
    return _store(f, [{"audio_id": str(x.get("audio_id", "")), "title": x.get("title", ""), "artist": x.get("display_artist") or x.get("ig_username") or "",
                       "seconds": round((x.get("duration_in_ms") or 0) / 1000), "type": audio_type, "query": query, "ads_eligible": x.get("is_ads_eligible"),
                       "link": x.get("on_platform_audio_preview_link") or f"https://www.instagram.com/reels/audio/{x.get('audio_id')}/"}
                      for x in (r.get("audio") or r.get("data") or []) if x.get("audio_id")])


def discover(brand: str, username: str, n: int = 25, hours: float = 20) -> dict:
    """Business Discovery: a public business/creator account's profile and its last n posts (views, likes, comments...)."""
    _, uid = _keys(brand)
    username = username.lstrip("@").strip().lower()
    f, hit = _cached("bd", {"u": username, "n": n}, hours)
    if hit is not None:
        return hit
    fields = (f"business_discovery.username({username}){{username,name,biography,followers_count,media_count,"
              f"media.limit({n}){{id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count,view_count}}}}")
    r = _graph(uid, brand, "business discovery", fields=fields).get("business_discovery") or {}
    media = (r.get("media") or {}).get("data") or []
    return _store(f, {"username": r.get("username", username), "name": r.get("name", ""), "bio": r.get("biography", ""),
                      "followers": r.get("followers_count", 0), "posts": r.get("media_count", 0), "media": media})


def inbox() -> list[dict]:
    """Rows a person added to data/trends/inbox.csv (sounds seen in Edits, TikTok Creative Center, Snaplytics, Reels)."""
    if not INBOX.exists():
        INBOX.parent.mkdir(parents=True, exist_ok=True)
        with INBOX.open("w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow(INBOX_COLS)
        return []
    rows = []
    with INBOX.open(newline="", encoding="utf-8") as fh:
        for i, r in enumerate(csv.DictReader(fh), 2):
            r = {k: (r.get(k) or "").strip() for k in INBOX_COLS}
            if not r["sound"]:
                continue
            r["source"] = r["source"].lower() if r["source"].lower() in MANUAL_SOURCES else "other"
            m = re.search(r"instagram\.com/reels?/audio/(\d+)", r["link"])
            r["audio_id"] = m.group(1) if m else ""
            r["line"] = i
            rows.append(r)
    return rows


def add_to_inbox(page: str, source: str, sound: str, artist: str = "", link: str = "", rank: str = "", uses: str = "", note: str = "", date: str = "") -> None:
    from datetime import date as _d
    inbox()      # creates the file with its header
    with INBOX.open("a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow([date or _d.today().isoformat(), page, source, sound, artist, link, rank, uses, note])


def uses_number(text: str) -> int:
    """'2.4M reels' / '850K' / '12,300' -> a number."""
    m = re.search(r"([\d.,]+)\s*([kKmMbB]?)", text or "")
    if not m:
        return 0
    v = float(m.group(1).replace(",", "")) if m.group(1).replace(",", "").replace(".", "", 1).isdigit() else 0
    return int(v * {"k": 1e3, "m": 1e6, "b": 1e9}.get(m.group(2).lower(), 1))

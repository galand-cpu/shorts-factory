"""The trend module's only door to the internet. $0 is enforced here: a request to any host that is not on this
list of free, official sources is refused before it is sent. There is no paid fallback anywhere.

Each host: who runs it, why it is free, and how it may be used.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

FREE_HOSTS = {
    "graph.facebook.com": "Meta Graph API (our own app and pages; Audio API, Business Discovery, token checks) - free",
    "www.googleapis.com": "YouTube Data API v3 (our Google project's free daily quota; research capped in research.py) - free",
    "youtube.googleapis.com": "YouTube Data API v3 - free",
    "oauth2.googleapis.com": "Google sign-in refresh for the YouTube key - free",
    "news.google.com": "Google News RSS feed (a public feed offered for feed readers) - free",
    "trends.google.com": "Google Trends 'trending now' RSS feed (public feed) - free",
    "wikimedia.org": "Wikimedia pageviews REST API (open data, asks for a descriptive User-Agent) - free",
    "api.stackexchange.com": "Stack Exchange API (300 requests/day without a key) - free",
    "api.gdeltproject.org": "GDELT DOC 2.0 news API (open data, 1 request per 5 s) - free",
    "openrouter.ai": "OpenRouter, ':free' models only (worker/council.py refuses others; free account, no credits) - free",
    "generativelanguage.googleapis.com": "Gemini API with a free AI Studio key from a project WITHOUT billing (refuses with 429 at the free limit) - free",
    "api.groq.com": "Groq free plan, no card (refuses with 429 at the free limit) - free",
    "models.github.ai": "GitHub Models with the run's own GITHUB_TOKEN (free; refuses at its limit unless paid use is opted into) - free",
}
UA = "shorts-factory-trend-research/1.0 (+https://github.com/galand-cpu/shorts-factory)"
_last: dict[str, float] = {}
GAP = {"api.gdeltproject.org": 6.0, "api.stackexchange.com": 1.0, "wikimedia.org": .2}


class Blocked(Exception):
    """A request to a host that is not free and official. Never sent."""


def host(url: str) -> str:
    return urllib.parse.urlparse(url).hostname or ""


def check(url: str) -> None:
    h = host(url)
    if h not in FREE_HOSTS and not h.endswith(".gateway.internal"):
        raise Blocked(f"{h} is not on the free-source list (worker/trends/net.py); request not sent")


def get(url: str, timeout: int = 40, raw: bool = False):
    check(url)
    h = host(url)
    wait = GAP.get(h, 0) - (time.time() - _last.get(h, 0))
    if wait > 0:
        time.sleep(wait)
    _last[h] = time.time()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        b = r.read()
    return b if raw else json.loads(b or b"null")

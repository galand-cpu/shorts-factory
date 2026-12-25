"""Which Instagram pages we run, and each page's niche profile.

A page exists when its Instagram keys exist (IG_USER_ID for Notice the Mind, IG_USER_ID_<BRAND> for the others),
so a new page gets its own trend research the first day its keys are saved. A page without a profile in
brand/trends/pages.json gets one written from its brand description (free Gemini when available, else a plain one).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "brand" / "trends" / "pages.json"
DATA = ROOT / "data" / "trends"

# what each brand is about, for pages that have no profile yet (kept short; the AI turns it into a profile)
ABOUT = {
    "lab": "The Mind Lab: psychology explainers for teens and adults about habits, emotions, attraction, confidence, relationships and decisions",
    "tmrw": "Tomorrow Explained: cinematic 3D explainers about future technology, space and science breakthroughs",
    "orbit": "Little Orbit: a 3D cartoon for kids aged 3-10 with a space crew, songs and simple science",
}


def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def ig_brands(env: dict | None = None) -> list[str]:
    """Every brand with an Instagram account connected (from the IG_USER_ID keys, never their values)."""
    env = env if env is not None else os.environ
    out = []
    for k, v in env.items():
        m = re.fullmatch(r"IG_USER_ID(?:_([A-Z0-9]+))?", k)
        if m and str(v).strip():
            out.append((m.group(1) or "NTM").lower())
    return sorted(set(out))


def _plain_profile(brand: str) -> dict:
    about = ABOUT.get(brand, brand)
    words = [w for w in re.findall(r"[a-z]{5,}", about.lower()) if w not in {"about", "their", "other", "explainers"}]
    return {"name": about.split(":")[0], "handle": "", "niche": words[0] if words else brand, "sub_niche": about,
            "keywords": words[:5], "relevance": words[:12], "music_queries": ["cinematic", "ambient"], "mood": "neutral",
            "has_voice": True, "seed_competitors": [], "attach_music": False, "auto": True}


def profile_for(brand: str, ask=None) -> dict:
    """The page's profile; writes a new one into pages.json for a page that has none."""
    cfg = config()
    if brand in cfg["pages"]:
        return cfg["pages"][brand]
    prof = _plain_profile(brand)
    if ask:
        try:
            STR = {"type": "STRING"}
            LIST = {"type": "ARRAY", "items": STR}
            r = json.loads(ask({"contents": [{"parts": [{"text": f"""An Instagram page: {ABOUT.get(brand, brand)}.
Write its research profile: "niche" (one or two words), "sub_niche" (one sentence), "keywords" (5 Instagram search phrases that find the most successful Reels in exactly this niche),
"relevance" (12 single words that appear in captions of this niche and NOT in unrelated niches), "music_queries" (4 music moods/genres that fit), "mood" (3 words)."""}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": .3, "responseSchema": {"type": "OBJECT",
                    "required": ["niche", "sub_niche", "keywords", "relevance", "music_queries", "mood"],
                    "properties": {"niche": STR, "sub_niche": STR, "keywords": LIST, "relevance": LIST, "music_queries": LIST, "mood": STR}}}}))
            prof.update({k: r[k] for k in ("niche", "sub_niche", "keywords", "relevance", "music_queries", "mood") if r.get(k)})
        except Exception as e:  # noqa: BLE001 - the plain profile still works
            print(f"trends: profile for {brand} written without AI ({type(e).__name__})", flush=True)
    cfg["pages"][brand] = prof
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return prof


def pages(env: dict | None = None, ask=None) -> dict[str, dict]:
    """brand -> profile, for every connected Instagram page, plus research-only pages (watch_only: they learn from
    model accounts through another page's keys and never post) when that page's keys exist."""
    have = ig_brands(env)
    out = {b: profile_for(b, ask) for b in have}
    for b, prof in config()["pages"].items():
        if prof.get("watch_only") and b not in out and prof.get("keys_from") in have:
            out[b] = prof
    return out

"""Versioned creative profile per channel: the instructions the writers get, updated by the daily learning cycle.

data/learning/<brand>/profile.json      the current version (rules, each with its evidence and the date it was added)
data/learning/<brand>/history/vN.json   every earlier version, so an unsuccessful change can be reversed:
                                        python -m worker.learning.daily revert <brand> <N>
Channel rules the owner set are FIXED: the daily cycle can add or retire learned rules, never the fixed ones.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "learning"
MAX_LEARNED = 8
FIXED = {
    "ntm": ["Teach one real, sourced psychology fact per video; mainly dark psychology (at least 3 of every 5), across the owner's seven areas.",
            "Open with a strong statement or question about the viewer in the first second; suspenseful music under a calm narrator.",
            "Black-and-white stick people; never fabricate studies, numbers or quotes."],
    "mot": ["STRICT: one person only, no dialogue, no spoken narration, no voice of any kind.",
            "Cinematic wordless short film: camera movement, light and one visual symbol carry the story; emotional music; a visual payoff at the end.",
            "Short on-screen captions only, following the owner's three caption rules."],
    "lab": ["Explain one real, checkable piece of science per video, simply and correctly; warm friendly narrator (the owner's chosen voice).",
            "A strong curiosity hook in the first second; never invent studies, numbers or quotes."],
    "tmrw": ["Explain one real future technology or trend per video: what exists today vs what is still a forecast, clearly labelled.",
             "Curious, optimistic narrator (the owner's chosen voice); never present predictions as facts."],
    "orbit": ["Original 3D kids show for ages 3-10 with the fixed crew; every character keeps their own voice and look (crew bible).",
              "One TRUE simple fact per episode; gentle and funny; YouTube Made for Kids rules; nothing scary or unsafe to copy."],
    "acorn": ["Original gentle 2D animal friends show for ages 2-5; each friend keeps their own voice and look.",
              "One real, simple lesson repeated 3+ times; no danger, no meanness, no scary moments; YouTube Made for Kids rules."],
    "cpf": ["Answer real buyer questions with useful, accurate industry information; professional narration; industrial music.",
            "Show resin, products and processes clearly; never invent prices, specs or certifications."],
}


def _f(brand: str) -> Path:
    return DATA / brand / "profile.json"


def load(brand: str) -> dict:
    f = _f(brand)
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    return {"brand": brand, "version": 0, "date": None, "fixed": FIXED.get(brand, []), "learned": [], "changes": []}


def _save(brand: str, p: dict) -> None:
    _f(brand).parent.mkdir(parents=True, exist_ok=True)
    _f(brand).write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")


def update(brand: str, learned: list[dict], reason: str) -> tuple[dict, list[str]]:
    """learned = [{"rule", "evidence", "kind"}]. Keeps earlier rules that are still supported, adds new ones, records
    what changed. Returns (profile, change lines). Nothing changes -> no new version."""
    old = load(brand)
    have = {r["rule"]: r for r in old["learned"]}
    new_rules, changes = [], []
    for r in learned:
        if r["rule"] in have:
            new_rules.append({**have[r["rule"]], "evidence": r["evidence"], "confirmed": date.today().isoformat()})
        else:
            new_rules.append({**r, "added": date.today().isoformat(), "confirmed": date.today().isoformat()})
            changes.append(f"added: {r['rule']} (because {r['evidence']})")
    for r in old["learned"]:
        if r["rule"] not in {x["rule"] for x in new_rules}:
            changes.append(f"retired: {r['rule']} (no longer supported by the data)")
    new_rules = new_rules[:MAX_LEARNED]
    if not changes:
        return old, []
    hist = DATA / brand / "history" / f"v{old['version']}.json"
    if old["version"]:
        hist.parent.mkdir(parents=True, exist_ok=True)
        hist.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
    p = {"brand": brand, "version": old["version"] + 1, "date": date.today().isoformat(), "fixed": FIXED.get(brand, []), "learned": new_rules,
         "changes": changes, "reason": reason}
    _save(brand, p)
    return p, changes


def revert(brand: str, version: int) -> dict:
    f = DATA / brand / "history" / f"v{version}.json"
    if not f.exists():
        raise ValueError(f"no saved version {version} for {brand}")
    cur = load(brand)
    back = json.loads(f.read_text(encoding="utf-8"))
    (DATA / brand / "history" / f"v{cur['version']}.json").write_text(json.dumps(cur, indent=1, ensure_ascii=False), encoding="utf-8")
    p = {**back, "version": cur["version"] + 1, "date": date.today().isoformat(), "changes": [f"reverted to version {version}"], "reason": "manual revert"}
    _save(brand, p)
    return p


AIM = ("\nQUALITY BARS (checked automatically on every video): the SCRIPT, the VISUALS and the SOUND must each score at "
       "least 7/10 or the video is thrown away and remade. Visuals = a clear, full picture that changes with every line; "
       "sound = clean, even loudness, music under the whole video, a voice at a natural pace.\n"
       "QUALITY TARGET: 7/10 is only the floor. Do not aim for 7. "
       "Aim for 11/10: the most surprising, clearest, best-looking and best-sounding video in this niche, one a viewer "
       "sends to a friend. Every line earns its place; every picture shows exactly what is said.\n")      # owner 2026-12-30: "strive to make 11/10 videos"


def text(brand: str) -> str:
    """The block the writers get: the quality target, then the rules learned daily."""
    p = load(brand)
    if not p["learned"]:
        return AIM
    return AIM + (f"\nCHANNEL PRODUCTION PROFILE v{p['version']} (learned daily from the niche's best videos and our own results):\n"
            + "\n".join(f"- {r['rule']}" for r in p["learned"]) + "\n")

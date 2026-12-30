"""One fixed voice per channel (owner 2026-12-29: "do not randomly change voices between videos").

data/learning/<brand>/voice.json holds a PRIMARY and a BACKUP voice (free, licence noted). Every video uses the primary;
the backup is only used when the primary engine is unavailable (that already happens on its own and gives real
comparison data). The primary is replaced ONLY on evidence from our own public view counts:
  - at least MIN_EACH videos on each voice with their 72-hour views recorded, and
  - the backup's median 72-hour views >= SWITCH_RATIO x the primary's, and
  - the backup's measured voice score (worker/learning/av.py) is not lower.
Every change is written to the history with the numbers, and revert() puts the previous primary back.
Voices of other creators are never cloned: preferred characteristics are matched with free voices of a similar style.
"""
from __future__ import annotations

import json
import statistics
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "learning"
MIN_EACH, SWITCH_RATIO = 10, 1.3
KOKORO = "Kokoro-82M voices, Apache-2.0 (free for commercial use)"
DEFAULTS = {
    "ntm": {"primary": {"engine": "qwen", "id": "ntm_narrator", "style": "dry, calm British man, measured pace (owner's chosen audition no. 4, 2026-12-19)",
                        "licence": "Qwen3-TTS-12Hz-1.7B; licence NOT yet verified here - check its Hugging Face model card before relying on it commercially. Voice designed for this channel from a text description, not cloned from anyone"},
            "backup": {"engine": "kokoro", "id": "bm_george", "speed": 1.04, "style": "British man, clear and even", "licence": KOKORO}},
    "cpf": {"primary": {"engine": "kokoro", "id": "am_onyx", "speed": 0.98, "style": "deep, steady American man; professional industrial narration", "licence": KOKORO},
            "backup": {"engine": "kokoro", "id": "bm_george", "speed": 1.0, "style": "British man, clear and even", "licence": KOKORO}},
    "mot": {"primary": None, "backup": None, "rule": "no voice, no dialogue, no narration (owner's strict rule)"},
    "lab": {"primary": {"engine": "qwen", "id": "lab_narr_a", "style": "warm, friendly woman (owner's pick 2026-12-23, sample 30)",
                        "licence": "Qwen3-TTS-12Hz-1.7B; licence NOT yet verified here - check its Hugging Face model card. Designed voice, not cloned"},
            "backup": {"engine": "kokoro", "id": "af_heart", "speed": 1.0, "style": "warm American woman", "licence": KOKORO}},
    "tmrw": {"primary": {"engine": "qwen", "id": "tmrw_narr_a", "style": "curious, optimistic man (owner's pick 2026-12-23, sample 37)",
                         "licence": "Qwen3-TTS-12Hz-1.7B; licence NOT yet verified here - check its Hugging Face model card. Designed voice, not cloned"},
             "backup": {"engine": "kokoro", "id": "am_michael", "speed": 1.0, "style": "clear American man", "licence": KOKORO}},
    "orbit": {"primary": None, "backup": None, "rule": "fixed character voices from the crew bible; never switched by the learning engine"},
    "acorn": {"primary": None, "backup": None, "rule": "fixed character voices for each animal friend; never switched by the learning engine"},
}


def _f(brand: str) -> Path:
    return DATA / brand / "voice.json"


def load(brand: str) -> dict:
    f = _f(brand)
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    d = {**DEFAULTS.get(brand, {"primary": None, "backup": None}), "since": date.today().isoformat(), "history": []}
    save(brand, d)
    return d


def save(brand: str, d: dict) -> None:
    _f(brand).parent.mkdir(parents=True, exist_ok=True)
    _f(brand).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def engine(brand: str, default: str = "qwen") -> str:
    p = load(brand).get("primary")
    return (p or {}).get("engine", default)


def kokoro(brand: str, default: tuple) -> tuple:
    """(voice id, speed) for Kokoro when this channel's primary (or backup, if the primary is not Kokoro) is Kokoro."""
    d = load(brand)
    for k in ("primary", "backup"):
        v = d.get(k)
        if v and v.get("engine") == "kokoro":
            return (v["id"], v.get("speed", default[1]))
    return default


def used(job: dict, brand: str) -> str | None:
    """Which of the registry's voices a finished job actually used (from its recorded engine)."""
    d = load(brand)
    e = job.get("voice_engine")
    for k in ("primary", "backup"):
        v = d.get(k)
        if v and e in (v.get("engine"), f"{v.get('engine')}:{v.get('id')}"):
            return k
    return None


def evaluate(brand: str, jobs: list[dict]) -> dict:
    """Compare primary vs backup on our own results; switch only on the evidence rule above."""
    d = load(brand)
    if not d.get("primary"):
        return {"brand": brand, "decision": d.get("rule") and f"kept by rule: {d['rule']}" or "no voice on this channel by rule", "changed": False}
    views = {"primary": [], "backup": []}
    vscore = {"primary": [], "backup": []}
    for j in jobs:
        k = used(j, brand)
        if k and isinstance(j.get("views_72h"), int):
            views[k].append(j["views_72h"])
            s = ((j.get("av") or {}).get("scores") or {}).get("voice")
            if s is not None:
                vscore[k].append(s)
    med = {k: (statistics.median(v) if v else None) for k, v in views.items()}
    sc = {k: (statistics.mean(v) if v else None) for k, v in vscore.items()}
    out = {"brand": brand, "primary": d["primary"]["id"], "backup": (d.get("backup") or {}).get("id"), "videos": {k: len(v) for k, v in views.items()},
           "median_views_72h": med, "voice_score": sc, "changed": False}
    if len(views["primary"]) < MIN_EACH or len(views["backup"]) < MIN_EACH:
        out["decision"] = f"keep {d['primary']['id']}: not enough evidence yet (need {MIN_EACH} videos with 72-hour views on each voice)"
        return out
    better = med["backup"] >= SWITCH_RATIO * max(1, med["primary"]) and (sc["backup"] is None or sc["primary"] is None or sc["backup"] >= sc["primary"])
    if not better:
        out["decision"] = f"keep {d['primary']['id']}: the backup did not beat it by {SWITCH_RATIO}x on median 72-hour views"
        return out
    d["history"].append({"date": date.today().isoformat(), "from": d["primary"], "to": d["backup"], "evidence": out})
    d["primary"], d["backup"] = d["backup"], d["primary"]
    d["since"] = date.today().isoformat()
    save(brand, d)
    out.update(changed=True, decision=f"switched to {d['primary']['id']}: median 72-hour views {med['backup']} vs {med['primary']} over {MIN_EACH}+ videos each")
    return out


def revert(brand: str) -> dict:
    d = load(brand)
    if not d.get("history"):
        raise ValueError("no earlier voice to go back to")
    last = d["history"].pop()
    d["primary"], d["backup"] = last["from"], last["to"]
    d["since"] = date.today().isoformat()
    save(brand, d)
    return d

"""The cinematographer: picks a camera move, a transition and an effect for every line of a story.

Techniques come from the four cinematic skills installed in ~/.claude/skills (all MIT / Apache-2.0):
  - CineCode (sarpstar/cinecode): the named camera vocabulary and its rules - one primary move per shot with a reason
    (push = tension, pull = release or reveal, track = travel, crane = scale, handheld = presence), designed transitions
    never twice in a row, the big ones (smash cut, flash) spent once, a seeded low-frequency handheld, J-cut sound.
  - Every Frame Is Code (kiselas/every-frame-is-code): every frame a pure function of time, cheap effects only
    (one pre-made grain tile, gradients, no per-frame blur), transitions drawn from two off-screen frames.
  - Video Shotcraft (Vincentwei1021/video-shotcraft): shot recipes - crash-zoom punch, crane-rise reveal, circle
    match iris, whip and wipe transitions, white-flash cut, spotlight sweep, impact feedback on the beat.
  - Cinematic Video Skill (mylxsw/cinematic-video-skill): pacing that escalates toward the payoff, a continuous
    backdrop that reacts, sound locked to the picture's cues.
The renderer side lives in brand/story/kit.js (CINE). Nothing here costs money or needs a key.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "topics" / "cine-log.json"

# what each beat is for -> the moves that serve it (CineCode "reasons first")
MOVES = {
    "hook": ["crash", "dolly_in", "pull_reveal", "crane_down"],
    "fact": ["push_detail", "dolly_in", "truck", "zoom_in", "orbit", "crane_up"],
    "study": ["push_detail", "truck", "dolly_in", "orbit"],
    "turn": ["handheld", "crash", "push_detail", "zoom_in"],
    "question": ["tilt_up", "zoom_in", "truck", "dolly_out"],
    "scene": ["truck", "pan", "dolly_in", "handheld", "drift", "orbit"],
    "payoff": ["pull_reveal", "crane_up", "dolly_out"],
}
TRANS = {      # into a line of this beat, when the picture changes
    "hook": ["cut"],
    "fact": ["whip", "iris", "wipe", "cut", "zoom", "slide"],
    "study": ["iris", "wipe", "whip", "zoom"],
    "turn": ["smash", "flash", "whip"],
    "question": ["iris", "zoom", "cut", "slide"],
    "scene": ["cut", "slide", "whip", "dissolve", "zoom"],
    "payoff": ["dissolve", "iris", "zoom"],
}
SOURCE = {      # which installed skill each technique comes from
    "dolly_in": "CineCode", "dolly_out": "CineCode", "pull_reveal": "CineCode", "push_detail": "CineCode", "zoom_in": "CineCode",
    "truck": "CineCode", "pan": "CineCode", "orbit": "CineCode", "handheld": "CineCode", "tilt_up": "CineCode", "drift": "Every Frame Is Code",
    "crash": "Video Shotcraft", "crane_up": "Video Shotcraft", "crane_down": "Video Shotcraft",
    "whip": "CineCode", "dissolve": "CineCode", "smash": "CineCode", "iris": "Video Shotcraft", "wipe": "Video Shotcraft", "flash": "Video Shotcraft",
    "zoom": "Cinematic Video Skill", "slide": "Cinematic Video Skill", "cut": "CineCode", "none": "-",
    "pulse": "Video Shotcraft", "leak": "Cinematic Video Skill", "bars": "Every Frame Is Code"}
MOVES_ALL = {m for v in MOVES.values() for m in v}
ONCE = {"flash", "smash", "crash", "pull_reveal"}      # spent once per film so they land
TURN = re.compile(r"^(but|yet|except|here'?s the (twist|catch|thing)|actually|turns out|the twist|wrong|nope|not quite|plot twist)\b", re.I)
STUDY = re.compile(r"\b(study|studies|researchers?|scientists?|experiment|psychologists?|percent|%|university|participants|found that)\b", re.I)


BRAND_TRANS = {      # transitions that suit each look
    "lab": {"whip", "wipe", "slide", "iris", "dissolve", "cut", "zoom", "smash", "flash"},
    "tmrw": {"whip", "iris", "zoom", "cut", "flash", "smash", "dissolve", "wipe"},
    "cpf": {"wipe", "slide", "dissolve", "cut", "zoom", "iris"},      # calm, professional: no flashes or smashes for buyers
}
BRAND_MOVES = {"lab": {"dolly_in", "dolly_out", "push_detail", "zoom_in", "truck", "pan", "crane_up", "crane_down", "tilt_up", "drift", "pull_reveal", "crash"}}


def role(l: dict, i: int, n: int) -> str:
    text = l.get("text", "")
    if i == 0:
        return "hook"
    if i >= n - 2 and l.get("who") == "narr":
        return "payoff"
    if TURN.search(text.strip()):
        return "turn"
    if STUDY.search(text) or re.search(r"\d", text):
        return "study"
    if text.rstrip().endswith("?"):
        return "question"
    return "fact" if l.get("who") == "narr" else "scene"


def _recent(brand: str) -> list[dict]:
    try:
        return [x for x in json.loads(LOG.read_text(encoding="utf-8")) if x.get("brand") == brand][-8:]
    except (OSError, ValueError):
        return []


def plan(s: dict, brand: str) -> list[dict]:
    """One entry per line: {"role", "cam", "tr", "fx"}. Deterministic for a story (seeded by its slug)."""
    lines, rng = s["lines"], random.Random(s.get("slug", "") + brand)
    used: dict[str, float] = {}
    for age, old in enumerate(reversed(_recent(brand))):      # moves the last videos leaned on weigh less now
        for k in old.get("cam", []) + old.get("tr", []):
            used[k] = used.get(k, 0) + 1 / (1 + age * .5)
    out, spent, last_cam, last_tr = [], set(), "", ""
    for i, l in enumerate(lines):
        r = role(l, i, len(lines))
        prev = lines[i - 1] if i else None
        same = bool(prev) and prev.get("view") == l.get("view") and prev.get("place") == l.get("place")

        def pick(menu, last):
            menu = [m for m in menu if m in BRAND_TRANS.get(brand, menu) or m in BRAND_MOVES.get(brand, MOVES_ALL)] or menu
            opts = [m for m in menu if m != last and m not in spent] or [m for m in menu if m != last] or menu
            return min(opts, key=lambda m: (used.get(m, 0) + rng.random() * 1.6, m))
        tr = "none" if not prev or same else pick(TRANS[r], last_tr if last_tr != "cut" else "")
        if same and out:      # one continuous shot: the camera keeps its move across the run
            cam = out[-1]["cam"]
        else:
            cam = pick(MOVES[r], last_cam)
        fx = []
        if r == "payoff" and "leak" not in spent:
            fx.append("leak")
        if r == "study" and "bars" not in spent and l.get("who") == "narr":
            fx.append("bars")
        if tr == "flash" or (r == "turn" and "flash" not in spent and tr != "smash"):
            fx.append("pulse")
        for k in (cam, tr, *fx):
            if k in ONCE or k in ("leak", "bars"):
                spent.add(k)
        last_cam, last_tr = cam, (tr if tr != "none" else last_tr)
        out.append({"role": r, "cam": cam, "tr": tr, "fx": fx, "from": sorted({SOURCE[k] for k in (cam, tr, *fx)} - {"-"})})
    return out


def remember(s: dict, brand: str) -> None:
    c = s.get("cine") or []
    try:
        log = json.loads(LOG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log = []
    log.append({"brand": brand, "slug": s.get("slug", ""), "cam": [x["cam"] for x in c], "tr": [x["tr"] for x in c if x["tr"] != "none"]})
    LOG.write_text(json.dumps(log[-200:], indent=0), encoding="utf-8")


def sounds(c: list[dict]) -> list[tuple[int, str, float, float]]:
    """(line, effect, offset s, volume): sound locked to the picture's cues; a J-cut riser leads into the payoff light."""
    fx = []
    for i, x in enumerate(c):
        if x["tr"] in ("whip", "wipe", "slide", "zoom", "iris"):
            fx.append((i, "whoosh", -.12, .3 if x["tr"] != "iris" else .22))
        elif x["tr"] in ("smash", "flash"):
            fx.append((i, "impact", -.02, .38))
        if x["cam"] == "crash" and i:
            fx.append((i, "impact", .0, .22))
        if "leak" in x["fx"]:
            fx.append((i, "riser", -1.1, .3))
    return fx

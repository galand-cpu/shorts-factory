"""Shot-level video understanding -> verified, actionable directions per channel (owner 2027-01-02: use shot-level
observations, not whole-video summaries).

Input: data/learning/shots/<channel>-*.json - one licensed reference video each, analysed on a free GitHub runner
(Qwen2.5-VL-7B per shot, Whisper words, FFmpeg cuts; see tests/live/vlm_pilot.py). Each channel reads ONLY its own files.

An observation becomes a direction only when an independent measurement backs it:
  - words on screen  -> VERIFIED when the same words are spoken within 3 s of that shot (Whisper transcript)
  - a cut            -> VERIFIED when FFmpeg found a cut there; a model "hard cut" with no FFmpeg cut is dropped
  - shot length      -> MEASURED (FFmpeg cuts / duration)
Camera, style and movement have no second measurement yet: reported as "seen by the model only", never as directions.
The whole-video summary in those files is ignored. check() measures whether a finished script used the direction.
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "learning" / "shots"
STOP = {"the", "and", "you", "are", "for", "that", "this", "with", "was", "visible", "image", "images", "text", "word", "words", "appears",
        "none", "last", "first", "third", "second", "shows", "reads", "paper", "screen", "changes", "from", "suggesting", "shift", "topic",
        "context", "classroom", "present", "question", "marks", "party", "hat"}


def load(brand: str, where: Path | None = None) -> list[dict]:
    out = []
    for f in sorted((where or DIR).glob(f"{brand}-*.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def _words(rec: dict) -> list[tuple[float, str]]:
    """Whisper's transcript with a time every ~8 words; times in between are spread evenly."""
    out, marks = [], list(re.finditer(r"\[(\d+(?:\.\d+)?)\]", rec.get("transcript_timed") or ""))
    text = rec.get("transcript_timed") or ""
    for i, m in enumerate(marks):
        t0 = float(m.group(1))
        t1 = float(marks[i + 1].group(1)) if i + 1 < len(marks) else t0 + 3
        chunk = re.findall(r"[a-z0-9']+", text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)].lower())
        for j, w in enumerate(chunk):
            out.append((t0 + (t1 - t0) * j / max(1, len(chunk)), w))
    return out


def _phrases(seen_text: str) -> list[str]:
    t = str(seen_text or "").strip()
    if not t or t.lower() in ("none", "none visible", "n/a"):
        return []
    q = re.findall(r"['\"‘’“”]([^'\"‘’“”]{2,40})['\"‘’“”]", t)
    return q or ([t] if len(t.split()) <= 4 else [])


INTRO = 8.0      # the first seconds are usually the channel's own titles, not a technique


def observations(rec: dict) -> list[dict]:
    """Every shot-level claim with its evidence status."""
    words, out = _words(rec), []
    for s in rec.get("shots") or []:
        seen = s.get("seen") or {}
        a, b = float(s.get("start", 0)), float(s.get("end", 0))
        near = {w for t, w in words if a - 3 <= t <= b + 3}
        for ph in _phrases(seen.get("on_screen_text")):
            keys = [w for w in re.findall(r"[a-z0-9']+", ph.lower()) if len(w) >= 3 and w not in STOP]
            if keys:
                ok = all(k in near or (k.endswith("s") and k[:-1] in near) for k in keys)
                status = ("opening titles/branding - not counted" if b <= INTRO else
                          "verified (spoken within 3 s)" if ok else "not confirmed (not in the narration)")
                out.append({"shot": f"{a:.0f}-{b:.0f} s", "kind": "spoken words shown on screen", "what": ph, "status": status})
        tr = str(seen.get("transition_in") or "").lower()
        if "hard cut" in tr or "cut" == tr.strip():
            out.append({"shot": f"{a:.0f}-{b:.0f} s", "kind": "hard cut", "what": tr[:40],
                        "status": "verified (FFmpeg cut)" if s.get("cut_at_start") else "contradicted (no FFmpeg cut) - dropped"})
        for k in ("camera", "style", "characters_and_movement"):
            if seen.get(k):
                out.append({"shot": f"{a:.0f}-{b:.0f} s", "kind": k, "what": str(seen[k])[:90], "status": "seen by the model only"})
    return out


def features(rec: dict) -> dict:
    obs = observations(rec)
    dur = float(rec.get("analysed_seconds") or 0) or 1
    txt = [o for o in obs if o["kind"] == "spoken words shown on screen"]
    cam = [o["what"].lower() for o in obs if o["kind"] == "camera"]
    return {"video": rec.get("file"), "creator": rec.get("creator"), "licence": rec.get("licence"),
            "shot_seconds": round(dur / (int(rec.get("cuts_found") or 0) + 1), 1),
            "terms_on_screen_verified": sorted({o["what"].lower() for o in txt if o["status"].startswith("verified")}),
            "cuts_found": int(rec.get("cuts_found") or 0),
            "terms_on_screen_unconfirmed": [o["what"] for o in txt if not o["status"].startswith("verified")],
            "cuts_contradicted": sum(o["kind"] == "hard cut" and o["status"].startswith("contradicted") for o in obs),
            "static_camera_share_model_only": round(sum("static" in c for c in cam) / len(cam), 2) if cam else None,
            "words_per_minute": (rec.get("narration_measured") or {}).get("words_per_minute")}


def directions(brand: str, where: Path | None = None) -> list[str]:
    """Specific directions for THIS channel's writer, from verified or measured shot evidence only."""
    fs = [features(r) for r in load(brand, where)]
    if not fs:
        return []
    src = "; ".join(f"\"{f['video']}\" by {f['creator']} ({f['licence']})" for f in fs)
    out = []
    shown = sum(len(f["terms_on_screen_verified"]) for f in fs)
    if shown >= 2:
        if brand == "ntm":
            out.append(f"NAME IT ON SCREEN ({shown} verified moments): when a line names a concept (\"that is called ...\"), that line's card "
                       "'items' must contain the term itself, so the viewer reads the name while hearing it.")
        elif brand in ("cpf", "lab", "tmrw"):
            out.append(f"SHOW WHAT IS SAID ({shown} verified moments): when a line says a key term or a number, put that exact term or number "
                       "in the line's items (numbers -> the stat view).")
        elif brand in ("acorn", "orbit"):
            out.append(f"WORDS ON SCREEN ({shown} verified moments): the studied kids' video shows the key word as it is said; "
                       "repeat the lesson word in a line and show it.")
    agree = [f for f in fs if f["cuts_contradicted"] <= f["cuts_found"]]      # FFmpeg and the vision model must agree on the cuts
    if agree:
        sl = statistics.median(f["shot_seconds"] for f in agree)
        out.append(f"SHOT LENGTH (FFmpeg cuts, agreeing with the vision model): about {sl:.0f} s per shot in the studied video - "
                   + ("hold each picture for the whole line; do not add extra picture changes" if sl >= 8 else "change the picture with each line"))
    cam = [f["static_camera_share_model_only"] for f in fs if f["static_camera_share_model_only"] is not None]
    if cam:
        out.append(f"(seen by the vision model only, not verified: the camera is static in {statistics.median(cam):.0%} of shots - a hint, not a rule)")
    return [f"{d} [from {src}]" for d in out]


def text(brand: str, where: Path | None = None) -> str:
    d = directions(brand, where)
    return ("\nSHOT-LEVEL RESEARCH (licensed videos studied shot by shot; verified or measured only; techniques, never their content):\n- "
            + "\n- ".join(d) + "\n") if d else ""


NAMED = re.compile(r"\b(?:is|are)\s+(?:called|known as|named)\s+(?:the\s+|a\s+|an\s+)?([a-z][a-z' -]{2,40}?)(?:[.,!?]|$)", re.I)


def check(brand: str, s: dict) -> dict:
    """Did the finished script apply the shot directions? Measured on the script."""
    lines = s.get("lines") or []
    named, shown = 0, 0
    for l in lines:
        m = NAMED.search(str(l.get("text", "")))
        if m:
            named += 1
            term = [w for w in re.findall(r"[a-z]+", m.group(1).lower()) if len(w) > 3]
            items = " ".join(map(str, l.get("items") or [])).lower() + " " + str(l.get("big") or "").lower()
            shown += bool(term) and all(w in items for w in term)
    nums = [l for l in lines if re.search(r"\d", str(l.get("text", "")))]
    num_ok = [l for l in nums if l.get("view") in ("stat", "chart") or re.search(r"\d", " ".join(map(str, l.get("items") or [])))]
    return {"named_terms": named, "named_terms_on_screen": shown, "number_lines": len(nums), "numbers_on_screen": len(num_ok)}

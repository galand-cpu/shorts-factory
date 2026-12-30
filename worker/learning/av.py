"""Deep audio + visual measurement of OUR OWN finished videos, and an honest production score.

Only our own files are analysed: other creators' videos are not downloaded (YouTube and Instagram forbid it, and the
owner's rule is "do not bypass platform restrictions"). Each tool is optional: what could not run is listed in
"missing" and the scores it would feed stay empty (None) - a score is never guessed or padded.

measure(video, brand)  -> numbers (loudness, silence, cuts, shot length, brightness, contrast, colourfulness, motion,
                          speech rate, the first spoken words = the hook as heard)
score(m, script)       -> 0-10 per dimension with the reason for each; None when there is no evidence for it
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

VOICED = {"ntm", "cpf", "lab", "tmrw", "orbit", "acorn"}          # Unstoppable Steps has no voice by rule (one person, no narration)
_ASR = None


def _ff(args: list[str]) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, timeout=600).stderr


def audio(video: Path) -> dict:
    out = {}
    e = _ff(["-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    if m:
        out["lufs"] = float(m[-1])
    m = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    if m:
        out["true_peak"] = float(m[-1])
    m = re.findall(r"LRA:\s+([\d.]+) LU", e)
    if m:
        out["loudness_range"] = float(m[-1])
    e = _ff(["-i", str(video), "-af", "silencedetect=n=-45dB:d=0.6", "-f", "null", "-"])
    out["silence_s"] = round(sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)), 2)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    if d:
        out["duration"] = round(int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), 2)
    return out


def scenes(video: Path) -> dict:
    from scenedetect import ContentDetector, detect
    sl = detect(str(video), ContentDetector())
    lens = [b.get_seconds() - a.get_seconds() for a, b in sl]
    return {"shots": max(1, len(sl)), "avg_shot_s": round(sum(lens) / len(lens), 2) if lens else None}


CHANGE_AT = 12      # mean pixel change (0-255) that makes a new picture. Checked 2026-12-30 against contact sheets: the Mind
                    # Lab Short changes picture every ~3 s on one paper background - 0 hard cuts, 18.7 changes/min at 12 (the
                    # strictest of 4/6/8/12 tried, so the score is not inflated)


def frames(video: Path, every_s: float = 0.5) -> dict:
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(fps * every_s))
    bright, contrast, colour, motion, black, prev, i = [], [], [], [], 0, None, 0
    ref, changes = None, 0      # new pictures, including ones animated in on the same background (no hard cut)
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            ok, f = cap.retrieve()
            if not ok:
                break
            f = cv2.resize(f, (270, 480))
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype("float32")
            bright.append(g.mean())
            contrast.append(g.std())
            b, gg, r = [f[..., k].astype("float32") for k in range(3)]
            rg, yb = np.abs(r - gg), np.abs(0.5 * (r + gg) - b)
            colour.append(float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)))      # Hasler & Suesstrunk
            black += g.mean() < 8
            if prev is not None:
                motion.append(float(np.abs(g - prev).mean()))
            prev = g
            if ref is None:
                ref = g
            elif float(np.abs(g - ref).mean()) > CHANGE_AT:
                changes, ref = changes + 1, g
        i += 1
    cap.release()
    if not bright:
        raise ValueError("no picture frames could be read")
    n = len(bright)
    return {"brightness": round(float(np.mean(bright)), 1) if bright else None, "contrast": round(float(np.mean(contrast)), 1) if contrast else None,
            "colourfulness": round(float(np.mean(colour)), 1) if colour else None, "motion": round(float(np.mean(motion)), 2) if motion else None,
            "still_share": round(sum(m < 0.4 for m in motion) / max(1, len(motion)), 2) if motion else None, "black_share": round(black / n, 2),
            "changes_per_min": round(changes / (n * every_s) * 60, 1)}


def speech(video: Path) -> dict:
    global _ASR
    if _ASR is None:
        from faster_whisper import WhisperModel
        _ASR = WhisperModel("base.en", device="cpu", compute_type="int8")
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, timeout=600).stdout
    pcm = np.frombuffer(raw, dtype="float32")      # decoded by FFmpeg: no dependence on the PyAV version
    if not len(pcm):
        raise ValueError("no audio track")
    segs, _ = _ASR.transcribe(pcm, language="en", beam_size=1, vad_filter=True)
    segs = list(segs)
    if not segs:
        return {"words": 0}
    text = " ".join(s.text.strip() for s in segs)
    words = len(text.split())
    talk = sum(s.end - s.start for s in segs)
    first = segs[0]
    hook = " ".join(s.text.strip() for s in segs if s.start < first.start + 3.0)
    return {"words": words, "wpm": round(words / max(1e-6, talk) * 60, 1), "first_word_s": round(first.start, 2),
            "hook_heard": hook[:160], "talk_share": None}


def measure(video: Path, brand: str) -> dict:
    video = Path(video)
    m, missing = {"brand": brand}, []
    for name, fn in (("audio", audio), ("scenes", scenes), ("frames", frames)) + ((("speech", speech),) if brand in VOICED else ()):
        try:
            m.update(fn(video))
        except Exception as e:  # noqa: BLE001 - a tool that is not installed is reported, never guessed
            missing.append(f"{name}: {type(e).__name__}: {str(e)[:80]}")
    if m.get("duration") and m.get("shots"):
        m["cuts_per_min"] = round((m["shots"] - 1) / m["duration"] * 60, 1)
    if brand in VOICED and m.get("duration") and m.get("words"):
        m["talk_share"] = round(min(1.0, m["words"] / max(1e-6, m.get("wpm") or 1) * 60 / m["duration"]), 2)
    m["missing"] = missing
    return m


def _band(x, good: tuple, ok: tuple) -> int:
    """10 inside the good range, 7 inside the acceptable range, 4 outside it."""
    return 10 if good[0] <= x <= good[1] else 7 if ok[0] <= x <= ok[1] else 4


def score(m: dict, script: dict | None = None, brand: str = "") -> dict:
    """0-10 per dimension, each with its reason. Editor marks come from the 7/10 editors that already approved the
    script (they are not re-invented here); a dimension with no evidence stays None and is left out of the average."""
    s, why = {}, {}
    ed = (script or {}).get("editor")
    ed = ed if isinstance(ed, dict) else {}      # the explainers store one number here (bug 2026-12-30: 'int' object has no attribute 'get')
    long = (m.get("duration") or 0) > 90
    if "lufs" in m:
        s["audio"] = min(_band(m["lufs"], (-16, -13), (-19, -11)), 10 if m.get("true_peak", -2) <= -1.0 else 6)
        why["audio"] = f"{m['lufs']} LUFS, peak {m.get('true_peak')} dBFS (target -16..-13 LUFS, peak <= -1)"
    if brand == "mot" and m.get("still_share") is not None:      # one continuous camera by design: pacing = movement, not cuts
        s["pacing"] = 10 if m["still_share"] < .25 else 7 if m["still_share"] < .45 else 4
        why["pacing"] = f"continuous camera; {m['still_share']:.0%} of moments are nearly still (motion {m.get('motion')})"
    elif m.get("cuts_per_min") is not None or m.get("changes_per_min") is not None:
        rate = max(m.get("cuts_per_min") or 0, m.get("changes_per_min") or 0)      # hard cuts or pictures animated in
        s["pacing"] = _band(rate, (4, 14) if long else (6, 30), (2, 20) if long else (3, 40))
        why["pacing"] = f"{rate} new pictures/min ({m.get('cuts_per_min')} hard cuts/min, {m.get('changes_per_min')} picture changes/min)"
    if m.get("contrast") is not None:
        vis = min(_band(m["contrast"], (35, 90), (22, 110)), 10 if (m.get("black_share") or 0) < .15 else 5,
                  10 if (m.get("still_share") or 0) < .5 else 6)
        s["visual"] = vis
        why["visual"] = f"contrast {m['contrast']}, colourfulness {m.get('colourfulness')}, still frames {m.get('still_share')}, black frames {m.get('black_share')}"
    if brand in VOICED and m.get("wpm"):
        good, ok = ((100, 150), (80, 170)) if brand in ("orbit", "acorn") else ((140, 185), (120, 205))      # kids shows speak slower
        s["voice"] = min(_band(m["wpm"], good, ok), 10 if (m.get("first_word_s") or 0) <= (15.0 if brand in ("orbit", "acorn") else 1.0) else 6)
        why["voice"] = f"{m['wpm']} words/min, first word at {m.get('first_word_s')} s"
    if m.get("silence_s") is not None and m.get("duration"):
        share = m["silence_s"] / m["duration"]
        s["music"] = 10 if share < .05 else 7 if share < .15 else 4
        why["music"] = f"{share:.0%} of the video is near-silent (music/sound bed coverage)"
    for dim, keys in (("hook", ("hook", "send", "fun")), ("story", ("turn", "story", "fits", "teaches", "learn")), ("originality", ("fresh", "characters"))):
        vals = [ed[k] for k in keys if isinstance(ed.get(k), (int, float))]
        if vals:
            s[dim] = round(sum(vals) / len(vals), 1)
            why[dim] = "from the 7/10 editor's marks: " + ", ".join(f"{k} {ed[k]}" for k in keys if k in ed)
    got = [v for v in s.values() if v is not None]
    return {"scores": s, "why": why, "overall": round(sum(got) / len(got), 1) if got else None,
            "no_evidence": sorted(({"audio", "pacing", "visual", "music", "hook", "story", "originality"} | ({"voice"} if brand in VOICED else set())) - set(s))}


LOOK_SOUND = ("audio", "visual", "pacing", "music", "voice")      # measured from the finished file; the editor marks are left out
PASS_MARK = 7.0                                                    # the same 7/10 bar as the editors (owner)
FAULT_AT = {"audio": 4, "visual": 5, "music": 4, "voice": 4}       # at or below = a real fault, whatever the average


VISUALS, SOUND = ("visual", "pacing"), ("audio", "music", "voice")      # the owner's three bars: script, visuals, sound


def script_mark(script: dict | None) -> float | None:
    """The script's mark from the 7/10 editor that approved it: its LOWEST mark (a single number for the explainers)."""
    ed = (script or {}).get("editor")
    if isinstance(ed, (int, float)):
        return float(ed)
    vals = [v for v in (ed or {}).values() if isinstance(v, (int, float))] if isinstance(ed, dict) else []
    return float(min(vals)) if vals else None


def grade(r: dict) -> dict:
    """Owner 2026-12-30: "i also what the videos to be grade on how they look and sound". Pass = the look-and-sound
    average is 7/10 or more AND none of: sound far too quiet/loud or clipping, black or washed-out picture, long
    silent gaps, a voice far too fast or slow. Pacing counts in the average but never fails a video alone (a style
    choice; the learning engine tunes it). A check that could not run (a tool broke) is a FAIL, never a pass: no
    video goes out without every one of its checks (owner 2026-12-30: "make it impossible ... worse than 7/10")."""
    s, why = r.get("scores") or {}, r.get("why") or {}
    brand = (r.get("measured") or {}).get("brand", "")
    need = [k for k in LOOK_SOUND if k != "voice" or brand in VOICED]
    got = {k: s[k] for k in LOOK_SOUND if isinstance(s.get(k), (int, float))}
    unmeasured = [k for k in need if k not in got]      # owner 2026-12-30: "make it impossible" - a video that cannot be fully checked is not posted
    if not got:
        miss = ", ".join((r.get("measured") or {}).get("missing") or []) or "no measurement"
        return {"grade": None, "passed": False, "faults": [f"could not be measured: {miss[:200]}"], "parts": {},
                "summary": f"look and sound NOT GRADED - FAILED: could not be measured ({miss[:200]})"}
    faults = [f"{k} {got[k]}/10: {why.get(k, '')}" for k, lim in FAULT_AT.items() if k in got and got[k] <= lim]
    faults += [f"{k} could not be measured" for k in unmeasured]
    # owner 2026-12-30: "i need both scripted and visuals and sound to be at least a 7/10" - three bars, each on its own
    bars = {"visuals": [got[k] for k in VISUALS if k in got], "sound": [got[k] for k in SOUND if k in got]}
    bars = {k: round(sum(v) / len(v), 1) for k, v in bars.items() if v}
    if r.get("script") is not None:
        bars = {"script": round(float(r["script"]), 1), **bars}
    elif "script" in r:      # every channel's editor marks its scripts: no mark means it was never checked
        faults.append("script has no editor mark")
    faults += [f"{k} could not be measured" for k in ("visuals", "sound") if k not in bars]
    faults += [f"{k} {v}/10 is below {PASS_MARK}/10" for k, v in bars.items() if v < PASS_MARK]
    g = round(sum(bars.values()) / len(bars), 1) if bars else round(sum(got.values()) / len(got), 1)
    ok = not faults
    detail = ", ".join(f"{k} {v}" for k, v in got.items())
    return {"grade": g, "passed": ok, "faults": faults, "parts": got, "bars": bars,
            "summary": " | ".join(f"{k} {v}/10" for k, v in bars.items()) + f" ({detail})" + ("" if ok else " - FAILED: " + "; ".join(faults))}


def passed_file(f: Path) -> tuple[bool, str]:
    """For the uploaders: was this video's saved grade a pass? No grade file = not graded = not uploaded."""
    try:
        ls = json.loads(Path(f).read_text(encoding="utf-8")).get("look_sound") or {}
    except Exception:  # noqa: BLE001
        return False, f"no look-and-sound grade found ({Path(f).name})"
    return bool(ls.get("passed")), ls.get("summary", "")


def inspect(video: Path, script_path: Path | None, brand: str, out: Path) -> dict:
    """Measure + score one finished video and save av.json beside it."""
    m = measure(video, brand)
    sc = json.loads(script_path.read_text(encoding="utf-8")) if script_path and script_path.exists() else {}
    r = {"measured": m, **score(m, sc, brand), "script": script_mark(sc)}
    r["look_sound"] = grade(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r, indent=1), encoding="utf-8")
    return r


if __name__ == "__main__":      # python -m worker.learning.av <video> <script.json> <brand> <out av.json>  -> exit 1 if the video fails its grade
    import sys
    v, sp, b, o = sys.argv[1:5]
    res = inspect(Path(v), Path(sp), b, Path(o))
    print(f"GRADE {b}: {res['look_sound']['summary']}", flush=True)
    sys.exit(0 if res["look_sound"]["passed"] else 1)

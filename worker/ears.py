"""earshot (github.com/Leonxlnx/earshot, MIT) listens to finished videos in the cloud: open listening models (CLAP + an
AudioSet tagger) on the CPU, no API key, no cost. It reports what it hears; it never stops a video from posting.

listen(video) -> {"summary", "voice", "text"}:
  timeline  - a second-by-second account of the soundtrack (events, sections, loudness, sync of sounds to picture cuts)
  voice     - how a 20 s stretch of narration matches "clear voice over quiet music" against common problems
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

GOOD = "a clear narrator voice speaking over quiet background music"
BAD = ["a muffled or distorted voice", "loud music drowning out the speech", "a robotic monotone synthesized voice", "clipping, harsh crackling audio"]


def ready() -> bool:
    try:
        import earshot  # noqa: F401
        import torch  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def ensure() -> bool:
    """On the cloud runner only: install earshot with its listening extra the first time it is needed (CPU torch, a few
    minutes once per run; the models are about 1.1 GB from Hugging Face). Never on the laptop."""
    if ready():
        return True
    if not os.environ.get("GITHUB_ACTIONS"):
        return False
    os.environ.setdefault("EARSHOT_THREADS", "4")
    pip = [sys.executable, "-m", "pip", "install", "-q"]
    try:
        subprocess.run(pip + ["torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True, timeout=900)
        subprocess.run(pip + ["earshot[listen] @ git+https://github.com/Leonxlnx/earshot"], check=True, timeout=900)
        subprocess.run([sys.executable, "-m", "earshot", "doctor", "--fetch"], check=True, timeout=1200, stdout=subprocess.DEVNULL)
    except Exception as e:  # noqa: BLE001
        print("earshot install failed:", type(e).__name__, str(e)[:200], flush=True)
        return False
    import importlib
    importlib.invalidate_caches()
    return ready()


def _dur(video: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def listen(video: Path, out: Path | None = None) -> dict:
    if not ensure():
        return {"summary": "earshot is not installed here"}
    import earshot
    from earshot.match import match
    video, dur = Path(video), _dur(Path(video))
    res: dict = {}
    try:
        t = earshot.timeline(str(video), video=str(video), detail="low" if dur > 120 else "normal")
        res["summary"], res["text"] = t.get("summary", ""), t.get("text", "")
    except Exception as e:  # noqa: BLE001
        res["summary"] = f"timeline failed: {type(e).__name__}: {str(e)[:200]}"
    try:
        a = min(5.0, dur / 4)
        m = match(str(video), GOOD, alts=BAD, start=a, end=min(dur, a + 20))
        res["voice"] = {k: m.get(k) for k in ("verdict", "z", "p_vs_alts", "summary") if k in m} or json.loads(json.dumps(m, default=str))
    except Exception as e:  # noqa: BLE001
        res["voice"] = f"voice check failed: {type(e).__name__}: {str(e)[:200]}"
    if out:
        out.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return res

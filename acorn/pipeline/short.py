"""Cut one vertical YouTube Short (1080x1920, 30-58 s) from a finished Acorn Lane Pals episode.

  python -m acorn.pipeline.short <episode folder>      -> short.mp4 + short.json

The moment is the scene with the most teaching cards, cut on whole lines (never mid-word): it teaches on its own and
says where the full story is. The full 16:9 picture stays readable in the middle over a soft blurred copy of itself.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

MIN, MAX = 30.0, 58.0


def moment(tl: dict) -> tuple[float, float]:
    best = None
    for sc in tl["scenes"]:
        if sc["set"] == "title" or not sc["beats"]:
            continue
        bs = sc["beats"]
        for i, b in enumerate(bs):
            if not b.get("show"):
                continue
            st = max(sc["start"], b["start"] - (bs[i - 1]["end"] - bs[i - 1]["start"] if i else 0) - 0.3)   # include the line before the card
            j, cards = i, 0
            while j < len(bs) and bs[j]["end"] + 0.5 - st <= MAX:
                cards += bool(bs[j].get("show"))
                j += 1
            if j == i:
                continue
            en = min(sc["end"], bs[j - 1]["end"] + 0.5)
            if en - st >= MIN and (best is None or cards > best[0]):
                best = (cards, st, en)
    if best is None:                     # no scene long enough: the first 50 s after the title card
        st = next(s["start"] for s in tl["scenes"] if s["set"] != "title")
        return st, min(st + 50, tl["duration"] - 1)
    return best[1], best[2]


def make(ep: Path) -> Path:
    tl = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    st, en = moment(tl)
    dur = round(en - st, 2)
    lines = [("Let's learn!", 84, 190), (s["lesson_name"][:24], 112, 330), ("Acorn Lane Pals", 72, 1420), ("Full story on our channel!", 56, 1530)]
    font = os.environ.get("ACORN_FONT", "Comic Sans MS")
    parts = []
    for k, (t, size, y) in enumerate(lines):
        (ep / f"short-{k}.txt").write_text(t, encoding="utf-8")
        parts.append(f"drawtext=font='{font}':textfile=short-{k}.txt:fontsize={size}:fontcolor=white:borderw={size // 11}:"
                     f"bordercolor=0x3b2a20:x=(w-tw)/2:y={y}")
    txt = ",".join(parts)
    vf = ("[0:v]split[a][b];"
          "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:2,eq=brightness=0.05:saturation=1.1[bg];"
          "[b]scale=1240:698,crop=1080:698:80:0[fg];"
          f"[bg][fg]overlay=0:611,{txt}[v]")
    af = f"afade=t=in:d=0.3,afade=t=out:st={max(0, dur - 0.7):.2f}:d=0.7"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-t", f"{dur:.2f}", "-i", "episode.mp4",
                    "-filter_complex", vf, "-map", "[v]", "-map", "0:a", "-af", af, "-r", "24",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "short.mp4"], cwd=ep, check=True)
    (ep / "short.json").write_text(json.dumps({"start": st, "end": en, "seconds": dur}), encoding="utf-8")
    return ep / "short.mp4"


if __name__ == "__main__":
    print(make(Path(sys.argv[1])))

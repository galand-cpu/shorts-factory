"""Acorn Lane Pals renderer: timeline.json (+ dialogue/music) -> MP4, drawn with cairo on every CPU core.

usage: python -m acorn.engine.render <episode folder> [--start S --end E] [--fps 24] [--jobs N]
The episode folder holds timeline.json and mix.wav (from acorn.pipeline.voice / acorn.pipeline.music).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import cairo

from .cast import CAST, Pose, hexc
from .props import _text, card
from .sets import GROUND, H, W, ZOOMS, life, paint_set

FPS = 24
CHAR_SCALE = 1.4        # friends fill more of the frame; little viewers need big faces
TL: dict = {}


def load(ep: Path):
    global TL
    TL = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    return TL


@lru_cache(maxsize=12)
def layer(si: int, zoom: float):
    sc = TL["scenes"][si]
    return paint_set(sc["set"], sc.get("time", "day"), sc.get("weather", "clear"), sc.get("season", "spring"), zoom)


def scene_at(t):
    for i, sc in enumerate(TL["scenes"]):
        if sc["start"] <= t < sc["end"]:
            return i, sc
    return len(TL["scenes"]) - 1, TL["scenes"][-1]


def beat_at(sc, t):
    cur, idx = None, -1
    for i, b in enumerate(sc["beats"]):
        if b["start"] <= t:
            cur, idx = b, i
    return idx, cur


def slots(sc):
    names = [n for n in sc["cast"] if n in CAST]
    n = len(names)
    margin = 280 if n > 3 else 400
    xs = [margin + (W - 2 * margin) * (i / (n - 1) if n > 1 else 0.5) for i in range(n)]
    return dict(zip(names, xs))


def env(name, t):
    e = TL.get("env", {}).get(name)
    if not e:
        return 0.0
    i = int(t * TL.get("env_rate", 50))
    return e[i] if 0 <= i < len(e) else 0.0


def blink(name, t):
    seed = sum(map(ord, name))
    period = 2.6 + (seed % 7) * 0.33
    ph = (t + seed * 0.37) % period
    return max(0.0, 1 - abs(ph - 0.09) / 0.09) if ph < 0.18 else 0.0


def shot(sc, bi, b, pos, t):
    """Camera (zoom, cx, cy) for this moment: wide for teaching and group moments, closer on the speaker otherwise."""
    wide = (1.0, W / 2, H / 2)
    if b is None or b.get("show") or b.get("who") not in pos or b.get("action") in ("dance", "cheer", "enter", "exit"):
        return wide
    kind = b.get("shot") or ("wide", "close", "two", "close", "wide", "two")[bi % 6]
    x = pos[b["who"]]
    if kind == "close":
        z = ZOOMS[2]; cy = GROUND - 360
    elif kind == "two":
        others = [v for k, v in pos.items() if k != b["who"]]
        if others:
            o = min(others, key=lambda v: abs(v - x)); x = (x + o) / 2
        z = ZOOMS[1]; cy = GROUND - 400
    else:
        return wide
    hw, hh = W / (2 * z), H / (2 * z)
    return z, min(max(x, hw), W - hw), min(max(cy, hh), H - hh)


def pose_for(name, sc, bi, b, pos, t):
    x = pos[name]
    talking = env(name, t)
    emo, act, k = "happy", "idle", 0.0
    speaker = b.get("who") if b else None
    if b:
        dur = max(0.01, b["end"] - b["start"]); k = (t - b["start"]) / dur
        if speaker == name or speaker in ("All", "Everyone") or name in b.get("with", []):
            emo, act = b.get("emotion", "happy"), b.get("action", "idle")
        elif b.get("emotion") in ("surprised", "joy", "worried", "sad"):
            emo = b["emotion"]
    look_x = 0.0
    if speaker in pos and speaker != name:
        look_x = 1.0 if pos[speaker] > x else -1.0
    facing = 1 if (pos.get(speaker, W / 2) if speaker != name else W / 2) >= x else -1
    first = next((bb for bb in sc["beats"] if bb.get("who") == name), None)
    entering = first is not None and first.get("action") == "enter"
    if entering and t < first["start"]:
        return None, x
    if act == "enter":
        side = -1 if x < W / 2 else 1
        x = x + side * (1 - min(1.0, k * 1.6)) * 900; act = "walk" if k < 0.62 else "wave"; facing = -side
    elif act == "exit":
        side = -1 if x < W / 2 else 1
        x = x + side * max(0.0, k - 0.15) * 1300; act = "walk"; facing = side
    elif act == "walk":
        facing = 1
    return Pose(t=t + sum(map(ord, name)) % 5, talk=talking, blink=blink(name, t), emotion=emo, action=act, k=k,
                facing=facing, look=(look_x * 0.8, 0.0), scale=CHAR_SCALE), x


def title_card(cr, t, title):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *hexc("#8fd0ff")); g.add_color_stop_rgba(1, *hexc("#c9f0b8"))
    cr.set_source(g); cr.paint()
    for i, nm in enumerate(CAST):
        x = 300 + i * 330
        CAST[nm].draw(cr, x, 1000, Pose(t=t + i, action="wave" if i % 2 else "cheer", emotion="joy" if i % 2 == 0 else "happy",
                                         scale=0.9, blink=blink(nm, t)))
    s = min(1.0, t / 0.6)
    cr.save(); cr.translate(W / 2, 250); cr.scale(0.6 + 0.4 * s, 0.6 + 0.4 * s)
    _text(cr, "Acorn Lane Pals", 0, 0, 140, hexc("#ffd23f"))
    _text(cr, title[:40], 0, 150, 72, (1, 1, 1, 1))
    cr.restore()


def iris(cr, t, sc):
    """Circle wipe in and out of every scene, like a classic cartoon."""
    a, b = t - sc["start"], sc["end"] - t
    k = min(a, b)
    if k >= 0.5:
        return
    r = max(0.0, k / 0.5) * math.hypot(W, H) / 2 + 1
    cr.new_path(); cr.rectangle(0, 0, W, H); cr.arc_negative(W / 2, H / 2 - 60, r, 2 * math.pi, 0)
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cr.set_source_rgba(0.12, 0.08, 0.06, 1); cr.fill(); cr.set_fill_rule(cairo.FILL_RULE_WINDING)


def frame(t: float, surf: cairo.ImageSurface):
    cr = cairo.Context(surf)
    si, sc = scene_at(t)
    if sc["set"] == "title":
        title_card(cr, t - sc["start"], "See you next time!" if sc.get("end_card") else TL.get("title", ""))
        iris(cr, t, sc)
        return
    pos = slots(sc)
    bi, b = beat_at(sc, t)
    z, cx, cy = shot(sc, bi, b, pos, t)
    if z == 1.0 and b is not None and not b.get("show"):          # wide shots drift a little
        z = 1.0
    bg = layer(si, z)
    ox, oy = round(W / 2 - cx * z), round(H / 2 - cy * z)
    cr.set_source_surface(bg, ox, oy); cr.paint()
    cr.save(); cr.translate(ox, oy); cr.scale(z, z)
    life(cr, sc["set"], sc.get("time", "day"), sc.get("weather", "clear"), t, sc.get("season", "spring"))
    night = sc.get("time") == "night"
    if night:
        cr.push_group()
    for name in sorted(pos, key=lambda n: (n == (b or {}).get("who"), pos[n])):
        p, x = pose_for(name, sc, bi, b, pos, t)
        if p is not None:
            CAST[name].draw(cr, x, GROUND, p)
    if night:
        pat = cr.pop_group(); cr.set_source(pat); cr.paint()
        cr.set_operator(cairo.OPERATOR_MULTIPLY); cr.set_source_rgba(0.6, 0.64, 0.86, 1); cr.mask(pat); cr.set_operator(cairo.OPERATOR_OVER)
    cr.restore()
    if b is not None and b.get("show"):
        card(cr, b["show"], t - b["start"], b["end"] - b["start"])
    iris(cr, t, sc)


def _chunk(args):
    ep, f0, f1, fps, out = args
    load(Path(ep))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        frame(f / fps, surf); surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait()
    return out


def render(ep: Path, start=0.0, end=None, fps=FPS, jobs=None, out: Path | None = None):
    load(ep)
    end = end or TL["duration"]
    jobs = jobs or os.cpu_count() or 2
    f0, f1 = int(start * fps), int(end * fps)
    n = max(1, min(jobs * 3, (f1 - f0) // (fps * 4) or 1))
    cuts = [f0 + (f1 - f0) * i // n for i in range(n + 1)]
    tmp = ep / "pieces"; tmp.mkdir(exist_ok=True)
    work = [(str(ep), cuts[i], cuts[i + 1], fps, str(tmp / f"p{i:03d}.mp4")) for i in range(n)]
    with Pool(jobs) as pool:
        parts = pool.map(_chunk, work)
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{Path(p).name}'\n" for p in parts), encoding="utf-8")
    out = out or ep / "episode.mp4"
    mix = ep / "mix.wav"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if mix.exists():
        cmd += ["-ss", str(start), "-t", str(end - start), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    for p in parts:
        Path(p).unlink(missing_ok=True)
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ep"); a.add_argument("--start", type=float, default=0); a.add_argument("--end", type=float)
    a.add_argument("--fps", type=int, default=FPS); a.add_argument("--jobs", type=int); a.add_argument("--out")
    o = a.parse_args()
    print(render(Path(o.ep), o.start, o.end, o.fps, o.jobs, Path(o.out) if o.out else None))
    sys.exit(0)

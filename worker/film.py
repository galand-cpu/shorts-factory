"""Almost wordless films for Unstoppable Steps: the timeline and the sound come from here, the picture from brand/story/film.js.
No voice. Every sound is made in this file, so it is free to use and lands exactly on the movement."""
from __future__ import annotations
import numpy as np

SR = 48000


def stairs() -> dict:
    up1, t = [[0, 0], [2.7, 1], [3.85, 2]], 3.85
    for n, gap in enumerate((.82, .66, .54, .46, .4, .36, .33, .31, .29, .28), 3):
        t = round(t + gap, 3)
        up1.append([t, n])
    broke = t
    fall = {"n": 12, "t": round(broke + .16, 3), "d": .72, "to": 10}
    fall["rise"] = round(fall["t"] + fall["d"] + 1.0, 3)
    s = round(fall["rise"] + .8, 3)
    up2 = [[s, 10], [round(s + .9, 3), 11], [round(s + 1.5, 3), 13]]
    t, gap = up2[-1][0], .42
    for n in range(14, 61):
        t, gap = round(t + gap, 3), max(.05, gap * .885)
        up2.append([t, n])
    others = [[[round(t - 1.6 + j * .85 + i * .42, 3), i] for i in range(0, 11)] for j in range(5)]
    return {"scene": "stairs", "up1": up1, "up2": up2, "fall": fall, "pull": round(up2[5][0], 3), "top": t, "others": others, "total": round(t + 3.9, 2)}


TIMELINES = {"stairs": stairs}


def _env(n, a, r):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / r)


def bell(f, d=1.6, r=.45):
    x = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * f * x) + .45 * np.sin(2 * np.pi * f * 2.001 * x) * np.exp(-x * 4) + .22 * np.sin(2 * np.pi * f * 3.01 * x) * np.exp(-x * 8)) * _env(len(x), .004, r)


def thud(f=62, d=.5, r=.11):
    x = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * (f * x + f * .05 * (1 - np.exp(-x * 30)))) * _env(len(x), .003, r)


def noise(d, lo, hi, seed=1):
    n = int(d * SR)
    s = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, n))
    q = np.fft.rfftfreq(n, 1 / SR)
    s *= (1 / (1 + (lo / np.maximum(q, 1)) ** 4)) * (1 / (1 + (q / hi) ** 4))
    y = np.fft.irfft(s, n)
    return y / np.abs(y).max()


def pad(notes, d, up, down):
    x = np.arange(int(d * SR)) / SR
    y = sum(np.sin(2 * np.pi * f * k * x + p) / k ** 1.6 for f in notes for k, p in ((1, 0), (1.004, 1), (2, 2), (3, .5)))
    return y / len(notes) * np.clip(x / up, 0, 1) ** 1.5 * np.clip((d - x) / down, 0, 1)


def score(f: dict) -> np.ndarray:
    n = int(f["total"] * SR)
    dry, wet = np.zeros(n), np.zeros(n)

    def put(t, y, v, send=.5):
        i = max(0, int(t * SR))
        m = min(n - i, len(y))
        if m > 0:
            dry[i:i + m] += y[:m] * v
            wet[i:i + m] += y[:m] * v * send
    A = 110.0      # A minor pentatonic at first, the same notes open up into C major at the top
    scale = [0, 3, 5, 7, 10]
    note = lambda k: A * 2 ** ((scale[k % 5] + 12 * (k // 5)) / 12)
    x = f["fall"]
    put(0, pad([55, 82.4], x["t"] + .1, 1.8, .06), .17, .2)
    put(0, thud(46, 1.4, .4), .55, .9)
    put(1.0, noise(2.2, 200, 900, 4) * np.hanning(int(2.2 * SR)), .05)      # wind over the edge
    for i, (t, k) in enumerate(f["up1"][1:]):
        put(t, thud(58 + k, r=.13), .5 if i < 3 else .34, .25)
        put(t, bell(note(k + 4), r=.9 if i < 2 else .4), .34 if i < 3 else .22, .8)
    put(f["up1"][4][0], pad([110, 164.8, 220], x["t"] - f["up1"][4][0], 2.5, .05), .12)
    put(x["t"] - .12, noise(.35, 900, 7000, 7) * _env(int(.35 * SR), .001, .06), .5, .6)      # the crack, then silence
    put(x["t"], noise(x["d"], 150, 1400, 8) * np.linspace(.1, 1, int(x["d"] * SR)) ** 2, .13, .3)
    put(x["t"] + x["d"], thud(40, .9, .24), .95, .5)
    put(x["t"] + x["d"], noise(.3, 80, 700, 9) * _env(int(.3 * SR), .002, .07), .3, .4)
    put(x["t"] + x["d"] + .3, pad([55, 65.4], f["up2"][1][0] - x["t"] - x["d"], 1.0, .8), .15)
    last = -1
    for i, (t, k) in enumerate(f["up2"][1:]):
        put(t, thud(60, r=.12), .5 if i < 3 else max(.1, .36 - i * .012), .2)
        if t - last > .09:
            put(t, bell(note(min(24, 4 + (i * 2 if i < 3 else 4 + i // 2))), r=.5), .32 if i < 3 else .17, .8)
            last = t
    s, top = f["up2"][2][0], f["top"]
    put(s, pad([130.8, 196, 261.6, 329.6], f["total"] - s, top - s, 1.6), .24)
    put(s, pad([65.4, 98], f["total"] - s, top - s, 1.6), .26)
    rise = top - s
    put(s, noise(rise, 500, 6000, 11) * np.linspace(0, 1, int(rise * SR)) ** 3, .12)
    put(top, thud(44, 1.6, .5), 1.0, .5)
    for j, q in enumerate((261.6, 392, 523.3, 659.3, 784, 1046.5)):
        put(top + j * .05, bell(q, 3.4, 1.5), .2, 1)
    for t in (o[i][0] for o in f["others"] for i in range(0, 10)):
        if top + .4 < t < f["total"] - .4:
            put(t, bell(784 if int(t * 10) % 2 else 659.3, r=.3), .025, 1)
    m = int(2.6 * SR)      # a large quiet room
    ir = np.random.default_rng(2).normal(0, 1, m) * np.exp(-np.arange(m) / SR / .55)
    size = 2 ** int(np.ceil(np.log2(n + m)))
    q = np.fft.rfftfreq(size, 1 / SR)
    room = np.fft.irfft(np.fft.rfft(wet, size) * np.fft.rfft(ir, size) / (1 + (q / 4200) ** 2), size)[:n]
    y = dry + room / max(1e-9, np.abs(room).max()) * .3
    return (y / np.abs(y).max() * .85).astype("float32")


def prepare(s: dict) -> None:
    f = TIMELINES[s["film"]["scene"]]()
    s["film"] = f
    s["texts"] = TEXTS[f["scene"]](f)


TEXTS = {"stairs": lambda f: [
    {"t": .1, "d": 2.1, "say": "No road ahead."}, {"t": 2.95, "d": 2.1, "say": "So he took one step."},
    {"t": round(f["fall"]["t"] + f["fall"]["d"] + .15, 2), "d": 1.7, "say": "Some steps break."}, {"t": round(f["up2"][1][0] - .1, 2), "d": 1.9, "say": "He kept climbing."},
    {"t": round(f["top"] + .5, 2), "d": 3.6, "say": "Now there's a road.", "gold": True}]}


def make(s: dict, brand: str, d) -> dict:
    """Film -> d/final.mp4. Raises if a check fails."""
    import io
    import json
    import shutil
    import subprocess

    import soundfile as sf
    from PIL import Image
    from . import story
    from .pipeline import HF, NPX
    d.mkdir(parents=True, exist_ok=True)
    prepare(s)
    total = s["film"]["total"]
    sf.write(str(d / "raw.wav"), score(s["film"]), SR, subtype="PCM_16")
    story._run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "raw.wav"), "-af", "loudnorm=I=-15:TP=-1.5:LRA=14,aresample=48000", "-ac", "2", "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(d / "narration.wav")])
    timing = {"total": total, "lines": [{"who": "narr", "say": x["say"], "s": x["t"], "d": x["d"]} for x in s["texts"]]}
    (d / "timing.json").write_text(json.dumps(timing, indent=1), encoding="utf-8")
    (d / "script.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(d / "project", ignore_errors=True)
    story.build({**s, "lines": []}, brand, timing, d / "narration.wav", d / "project")
    story._run([NPX, "--yes", HF, "check", "--json"], cwd=str(d / "project"), timeout=900)
    story._run([NPX, "--yes", HF, "render", "--fps", "60", "--output", str(d / "final.mp4")], cwd=str(d / "project"), timeout=3600)
    pics = []
    for i in range(12):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{.3 + i * (total - .8) / 11:.2f}", "-i", str(d / "final.mp4"), "-frames:v", "1", "-vf", "scale=90:160", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
        pics.append(np.asarray(Image.open(io.BytesIO(r.stdout)).convert("L"), dtype="float32"))
    if any(p.max() < 120 for p in pics):
        raise story.StoryError("the film has an empty moment")
    move = [float(np.abs(a - b).mean()) for a, b in zip(pics, pics[1:])]
    if np.mean(move) < 1.5:
        raise story.StoryError("nothing moves in the film")
    return {"voice_engine": "none", "shots": len(s["texts"]), "shot_change": round(float(np.mean(move)), 1)}

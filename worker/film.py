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


def seed() -> dict:
    return {"scene": "seed", "days": [[0, 1], [2.2, 1], [3.3, 25], [5.3, 110], [7.4, 190], [8.5, 230], [11.2, 340], [12.3, 365]],
            "slump": 7.6, "dive": 8.5, "up": 11.0, "burst": 12.3, "rise": 12.7, "cheer": 13.5, "walkby": 3.4, "final": 14.4, "total": 17.8,
            "cam": [[0, 1.3, -60, -170], [7.6, 1.25, -60, -165], [8.5, 1.2, -60, -120], [9.7, .7, -20, 380], [11.0, .7, -20, 380], [12.0, .72, -20, -120], [17.8, .7, -20, -10]],
            "texts": [{"t": .15, "d": 2.1, "say": "He watered it every day."}, {"t": 3.2, "d": 1.7, "say": "Nothing."}, {"t": 5.3, "d": 1.9, "say": "Still nothing."},
                      {"t": 8.9, "d": 2.3, "say": "It was growing where nobody could see."}, {"t": 13.4, "d": 4.3, "say": "Keep watering.", "gold": True}]}


def candle() -> dict:
    lit, t, gap = [-9, 3.2], 6.6, .7
    for _ in range(14):
        lit.append(round(t, 3))
        t, gap = t + gap, max(.16, gap * .86)
    pull = round(lit[-1] + .4, 3)
    cam = [[0, 1.35, 60, -240], [2.4, 1.35, 110, -240], [4.6, 1.25, 140, -240], [6.3, 1.1, 330, -240]]
    for i in range(3, len(lit)):
        cam.append([lit[i], max(.62, 1.05 - i * .03), i * 230 - 40, -260])
    total = round(pull + 6.4, 2)
    cam += [[pull + .2, .6, (len(lit) - 1) * 230 - 300, -300], [pull + 2.8, .05, 1700, -2500], [total, .045, 1700, -2600]]
    return {"scene": "candle", "lit": lit, "pull": pull, "cam": cam, "final": round(pull + 2.6, 2), "total": total,
            "texts": [{"t": .15, "d": 2.4, "say": "He had one light."}, {"t": 2.9, "d": 2.0, "say": "He shared it."}, {"t": 5.0, "d": 2.0, "say": "It didn't get any smaller."},
                      {"t": round(pull + 2.0, 2), "d": 4.2, "say": "Look what one light did.", "gold": True}]}


def split() -> dict:
    return {"scene": "split", "days": [[0, 1], [2.4, 1], [4.6, 60], [7.6, 200], [10.0, 330], [11.6, 364], [12.3, 365]], "payoff": 12.3, "merge": 14.3, "stand": 15.0, "final": 15.4, "total": 18.4,
            "texts": [{"t": .15, "d": 2.2, "say": "Same 24 hours.", "y": 170}, {"t": 5.0, "d": 2.2, "say": "Nobody saw a difference.", "y": 170}, {"t": 8.3, "d": 2.0, "say": "Not for a long time.", "y": 170},
                      {"t": 12.5, "d": 1.8, "say": "Then everyone did.", "gold": True, "y": 170}, {"t": 14.9, "d": 3.4, "say": "Day 1 is today.", "gold": True, "y": 170}]}


def events(f: dict) -> list:
    """What you hear, as a list: (kind, time, ...). The same timeline drives the picture, so every sound lands on its movement."""
    E, sc, A = [], f["scene"], 110.0
    note = lambda k: A * 2 ** (([0, 3, 5, 7, 10][k % 5] + 12 * (k // 5)) / 12)
    end, tot = None, f["total"]
    if sc == "seed":
        E += [("pad", 0, f["burst"] + .2, [55, 82.4], 2, .3, .16)]
        E += [("bell", .3 + i * .45, 1318.5 if i % 2 else 1760, .05, .25) for i in range(5)]
        t = 2.3
        while t < 7.5:
            E += [("thud", t, 70, .18, .06), ("hit", t, .03, 2500, 7000, .04)]
            t += .3
        E += [("thud", f["slump"], 48, .35, .2), ("sweep", f["dive"], 1.0, 200, 3000, .12, False), ("pad", f["dive"] + .3, 2.6, [41.2, 61.7], .8, .8, .16)]
        E += [("bell", f["dive"] + .6 + i * .23, note(5 + (i * 3) % 8), .07, .6) for i in range(9)]
        E += [("sweep", f["up"], .9, 300, 5000, .1, True)]
        end = f["burst"]
    elif sc == "candle":
        E += [("pad", 0, f["pull"], [55, 82.4, 110], 2.5, .6, .13), ("sweep", .2, 2.5, 300, 1200, .03, True)]
        for i, t in enumerate(f["lit"][1:]):
            E += [("bell", t, note(6 + i), .3 if i < 2 else .2, 1.0 if i < 2 else .5), ("hit", t, .12, 1500, 6000, .08)]
        E += [("sweep", f["pull"], 2.8, 400, 7000, .14, True)]
        E += [("bell", f["pull"] + 2.8 + i * .17, note(10 + (i * 7) % 9), .045, .8) for i in range(20)]
        end = f["pull"] + 2.8
    elif sc == "split":
        E += [("pad", 0, f["payoff"], [55, 65.4], 2, .3, .15)]
        E += [("hit", (k + .02) / 1.7, .05, 800, 5000, .14) for k in range(1, 5)] + [("bell", x, 2093, .03, .08) for x in (.7, 1.4, 2.0)]
        t, k = 2.4, 0
        while t < 12.0:
            E += [("thud", t, 66 + (k % 2) * 30, .15, .05), ("hit", t, .025, 3000, 8000, .03)]
            t, k = t + .25, k + 1
        E += [("sweep", 10.0, 2.3, 500, 7000, .12, True), ("thud", f["stand"], 55, .3, .15)]
        end = f["payoff"]
    E += [("thud", end, 44, 1.0, .5), ("hit", end, .3, 80, 900, .3), ("pad", end, tot - end, [130.8, 196, 261.6, 329.6], 1.2, 1.6, .24), ("pad", end, tot - end, [65.4, 98], 1.2, 1.6, .26)]
    E += [("bell", end + j * .05, q, .2, 1.5) for j, q in enumerate((261.6, 392, 523.3, 659.3, 784, 1046.5))]
    return E


def play(f: dict) -> np.ndarray:
    n = int(f["total"] * SR)
    dry, wet = np.zeros(n), np.zeros(n)

    def put(t, y, v, send=.5):
        i = max(0, int(t * SR))
        m = min(n - i, len(y))
        if m > 0:
            dry[i:i + m] += y[:m] * v
            wet[i:i + m] += y[:m] * v * send
    for e in events(f):
        k, t = e[0], e[1]
        if k == "bell":
            put(t, bell(e[2], max(1.2, e[4] * 3), e[4]), e[3], .8)
        elif k == "thud":
            put(t, thud(e[2], max(.4, e[4] * 4), e[4]), e[3], .3)
        elif k == "hit":
            d = max(.05, e[2])
            put(t, noise(d + .1, e[3], e[4], int(t * 100)) * _env(int((d + .1) * SR), .001, d / 2), e[5], .5)
        elif k == "sweep":
            y = noise(e[2], e[3], e[4], int(t * 10)) * np.linspace(0, 1, int(e[2] * SR)) ** 2
            put(t, y if e[6] else y[::-1], e[5], .5)
        elif k == "pad":
            put(t, pad(e[3], e[2], e[4], e[5]), e[6], .4)
    return _room(dry, wet, n)


def _room(dry, wet, n):
    m = int(2.6 * SR)
    ir = np.random.default_rng(2).normal(0, 1, m) * np.exp(-np.arange(m) / SR / .55)
    size = 2 ** int(np.ceil(np.log2(n + m)))
    q = np.fft.rfftfreq(size, 1 / SR)
    room = np.fft.irfft(np.fft.rfft(wet, size) * np.fft.rfft(ir, size) / (1 + (q / 4200) ** 2), size)[:n]
    y = dry + room / max(1e-9, np.abs(room).max()) * .3
    return (y / np.abs(y).max() * .85).astype("float32")


TIMELINES = {"stairs": stairs, "seed": seed, "candle": candle, "split": split}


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
    s["texts"] = f.pop("texts", None) or TEXTS[f["scene"]](f)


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
    sf.write(str(d / "raw.wav"), score(s["film"]) if s["film"]["scene"] == "stairs" else play(s["film"]), SR, subtype="PCM_16")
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

"""Almost wordless films for Unstoppable Steps: the timeline and the sound come from here, the picture from brand/story/film.js.
No voice. Every sound is made in this file, so it is free to use and lands exactly on the movement."""
from __future__ import annotations
import json
import random
import re
import time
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
            "texts": [{"k": "open", "t": .15, "d": 2.1, "say": "He watered it every day."}, {"k": "none1", "t": 3.2, "d": 1.7, "say": "Nothing."}, {"k": "none2", "t": 5.3, "d": 1.9, "say": "Still nothing."},
                      {"k": "under", "t": 8.9, "d": 2.3, "say": "It was growing where nobody could see."}, {"k": "end", "t": 13.4, "d": 4.3, "say": "Keep watering.", "gold": True}]}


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
            "texts": [{"k": "open", "t": .15, "d": 2.4, "say": "He had one light."}, {"k": "share", "t": 2.9, "d": 2.0, "say": "He shared it."}, {"k": "smaller", "t": 5.0, "d": 2.0, "say": "It didn't get any smaller."},
                      {"k": "end", "t": round(pull + 2.0, 2), "d": 4.2, "say": "Look what one light did.", "gold": True}]}


def split() -> dict:
    return {"scene": "split", "days": [[0, 1], [2.4, 1], [4.6, 60], [7.6, 200], [10.0, 330], [11.6, 364], [12.3, 365]], "payoff": 12.3, "merge": 14.3, "stand": 15.0, "final": 15.4, "total": 18.4,
            "texts": [{"k": "open", "t": .15, "d": 2.2, "say": "Same 24 hours.", "y": 170}, {"k": "mid1", "t": 5.0, "d": 2.2, "say": "Nobody saw a difference.", "y": 170}, {"k": "mid2", "t": 8.3, "d": 2.0, "say": "Not for a long time.", "y": 170},
                      {"k": "pay", "t": 12.5, "d": 1.8, "say": "Then everyone did.", "gold": True, "y": 170}, {"k": "end", "t": 14.9, "d": 3.4, "say": "Day 1 is today.", "gold": True, "y": 170}]}


# ================= eight more films (owner 2026-12-27: "new content that doesn't repeat itself")
# Each returns its own timeline, default words and "sfx": the sounds, timed to the same moments the picture uses.
def _note(k):
    return 110.0 * 2 ** (([0, 3, 5, 7, 10][k % 5] + 12 * (k // 5)) / 12)


def _r(x):
    return round(x, 3)


def bridge() -> dict:
    N, t, gap, planks, W, lays, sfx = 14, 2.6, 1.0, [], [[0, -1]], [], [("pad", 0, 0, [55, 82.4], 2, .4, .14)]
    for i in range(N):
        planks.append([_r(t), i]); lays.append(_r(t))
        sfx += [("thud", t, 85, .22, .1), ("hit", t, .05, 600, 3500, .08), ("bell", t, _note(4 + i), .06, .4)]
        if i == 6:                                   # this one breaks and falls into the dark; he lays another
            planks[-1].append(_r(t + .55))
            sfx += [("hit", t + .55, .12, 300, 2500, .15), ("sweep", t + .6, 1.0, 200, 1500, .08, False), ("thud", t + 1.9, 40, .12, .3)]
            brk = _r(t + .6)
            t += 1.7; planks.append([_r(t), i]); lays.append(_r(t))
            sfx += [("thud", t, 85, .22, .1), ("hit", t, .05, 600, 3500, .08)]
        W.append([_r(t + .3), i]); sfx.append(("thud", t + .3, 70, .07, .06))
        t, gap = t + gap, max(.34, gap * .88)
    t -= gap
    W += [[_r(t + .65), N], [_r(t + 1.0), N + 1]]
    arrive = _r(t + 1.05)
    others = [[[_r(arrive + 1.0 + j * .75 + k * .42), k] for k in range(-3, N + 2)] for j in range(3)]
    sfx[0] = ("pad", 0, arrive, [55, 82.4], 2, .4, .14)
    return {"scene": "bridge", "planks": planks, "W": W, "lays": lays, "n": N, "arrive": arrive, "others": others, "brk": brk,
            "final": _r(arrive + 1.8), "total": _r(arrive + 5.2), "pay": arrive, "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 2.2, "say": "There was no way across."}, {"k": "lay", "t": 2.8, "d": 2.0, "say": "So he made one."},
                      {"k": "break", "t": brk + .1, "d": 1.6, "say": "Some pieces break."}, {"k": "again", "t": _r(brk + 1.9), "d": 1.8, "say": "He laid another."},
                      {"k": "end", "t": _r(arrive + .6), "d": 4.2, "say": "Now everyone can cross.", "gold": True}]}


def doors() -> dict:
    stride, K, W, sfx = 320 / 3, [2.0, 3.5, 4.8, 5.9, 6.8, 7.6, 8.3, 8.9], [[0, 0]], [("pad", 0, 12.9, [55, 65.4], 2, .3, .13)]
    for i, kt in enumerate(K):
        sfx += [x for d in (0, .13, .26) for x in (("thud", kt + d, 140, .22, .07), ("hit", kt + d, .04, 300, 1600, .07))]
        if i < len(K) - 1:
            g = min(.32, (K[i + 1] - kt - .9) / 3)
            for j in range(1, 4):
                W.append([_r(kt + .55 + j * g), 3 * i + j])
    t, n = 9.4, 3 * (len(K) - 1)
    for i in range(8, 16):                        # door after door, faster: a few seconds of running
        for j in range(1, 4):
            n += 1; W.append([_r(t), n]); t += .12
        sfx.append(("hit", t, .03, 2000, 6000, .05))
    sfx.append(("sweep", 9.4, t - 9.4, 300, 4000, .06, True))
    kt = _r(t + .35); sfx += [x for d in (0, .13, .26) for x in (("thud", kt + d, 140, .24, .07), ("hit", kt + d, .04, 300, 1600, .07))]
    op = _r(kt + 1.2)
    W += [[_r(op + 1.1), n + 1], [_r(op + 1.5), n + 2]]
    return {"scene": "doors", "K": K + [kt], "W": W, "stride": stride, "last": 15, "open": op, "fast": [9.4, _r(t)],
            "final": _r(op + 2.0), "total": _r(op + 5.4), "pay": op, "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 1.8, "say": "He knocked."}, {"k": "first", "t": 2.7, "d": 1.8, "say": "Nothing."},
                      {"k": "many", "t": 5.0, "d": 2.2, "say": "So he knocked on the next one."}, {"k": "still", "t": _r(kt - .2), "d": 1.4, "say": "And the next."},
                      {"k": "end", "t": _r(op + .5), "d": 4.4, "say": "It only takes one.", "gold": True}]}


def rain() -> dict:
    W, t, n, sfx = [[0, 0]], .4, 0, [("pad", 0, 11.8, [49, 58.3], 3, .5, .12)]
    while t < 19:
        n += 1; W.append([_r(t), n]); sfx += [("thud", t, 60, .06, .06), ("hit", t, .04, 800, 4000, .025 if t < 11 else .01)]; t += .62
    r = lambda t: 1 if t < 9 else max(0, 1 - (t - 9) / 2.6)
    x = 0.0
    while x < 11.8:
        sfx.append(("hit", x, .03, 3000, 9000, .018 * r(x))); x += .045
    for th in (3.4, 7.1):
        sfx += [("hit", th, 1.6, 30, 260, .35), ("thud", th + .05, 40, .4, .9)]
    return {"scene": "rain", "W": W, "days": [[0, 1], [2.5, 1], [9, 39], [11.5, 40]], "thunder": [3.4, 7.1], "clear": 9.0, "sun": 11.8,
            "walkers": [2.3, 4.8], "final": 13.6, "total": 17.4, "pay": 11.8, "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 2.2, "say": "It rained for weeks."}, {"k": "storm", "t": 3.6, "d": 1.9, "say": "He kept walking."},
                      {"k": "others", "t": 5.6, "d": 2.2, "say": "Others turned back."}, {"k": "thin", "t": 9.3, "d": 2.0, "say": "Then it got lighter."},
                      {"k": "end", "t": 12.4, "d": 4.6, "say": "Storms end. Keep walking.", "gold": True}]}


def mountain() -> dict:
    W, t, sfx = [[0, 0], [1.2, 0]], 1.2, [("sweep", x, 4.0, 200, 1200, .05, bool(i % 2)) for i, x in enumerate(range(0, 16, 4))]
    for n in range(1, 21):
        t += .3; W.append([_r(t), n]); sfx.append(("thud", t, 65, .07, .06))
    rest = _r(t + .3); t += 1.9
    for n in range(21, 45):
        t += .27; W.append([_r(t), n]); sfx.append(("thud", t, 65, .07, .06))
    top = _r(t)
    sfx += [("pad", rest, 1.6, [41.2, 61.7], .5, .8, .12)]
    return {"scene": "mountain", "W": W, "rest": rest, "top": top, "N": 44, "final": _r(top + 1.8), "total": _r(top + 5.2), "pay": _r(top + .2), "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 2.0, "say": "He couldn't see the top."}, {"k": "climb", "t": 2.6, "d": 2.2, "say": "Just the next step."},
                      {"k": "rest", "t": _r(rest + .1), "d": 1.7, "say": "He stopped to breathe."}, {"k": "on", "t": _r(rest + 2.2), "d": 2.0, "say": "Then he kept going."},
                      {"k": "end", "t": _r(top + .7), "d": 4.2, "say": "Look how far you came.", "gold": True}]}


def run() -> dict:
    Nf, W, sfx = 38, [[0, 0], [1.0, 0]], [("hit", 1.0, .08, 800, 8000, .3), ("thud", 1.0, 60, .3, .2), ("pad", 0, 13.2, [55, 73.4], 2, .3, .13)]
    t = 1.0
    for n in range(1, 8):
        t += .3; W.append([_r(t), n]); sfx.append(("thud", t, 70, .08, .05))
    fall, up = _r(t + .15), _r(t + 1.6)
    sfx += [("thud", fall, 55, .35, .25), ("hit", fall, .25, 200, 2000, .12)] + [("thud", fall + .5 + .4 * i, 50, .15, .12) for i in range(3)]
    t = up + .3
    for n in range(8, Nf + 3):
        W.append([_r(t), n]); sfx.append(("thud", t, 70, .08, .05)); t += .26
    fin = next(w[0] for w in W if w[1] == Nf)
    others = []
    for j in range(5):
        stop, Wo, tt = 6.2 + 1.3 * j, [[0, 0], [1.0, 0]], 1.0
        k = 0
        while tt + .3 < stop:
            tt += .3; k += 1; Wo.append([_r(tt), k])
        others.append({"W": Wo, "stop": _r(stop), "lane": j})
    return {"scene": "run", "W": W, "fall": fall, "up": up, "Nf": Nf, "fin": fin, "others": others,
            "final": _r(fin + 1.6), "total": _r(fin + 4.6), "pay": fin, "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 1.6, "say": "Everyone started fast."}, {"k": "fall", "t": _r(fall + .1), "d": 1.6, "say": "He fell first."},
                      {"k": "up", "t": _r(up + .2), "d": 1.8, "say": "He got up."}, {"k": "pass", "t": 8.2, "d": 2.2, "say": "One by one, they stopped."},
                      {"k": "end", "t": _r(fin + .5), "d": 4.0, "say": "Finish your race.", "gold": True}]}


def stones() -> dict:
    B = []
    for r in range(9):
        for c in range(10):
            if (c in (4, 5) and r <= 4) or (r in (4, 5, 6) and c in (1, 2, 7, 8)):
                continue
            B.append([-300 + c * 60, -(r + 1) * 34])
    M = len(B)
    T = [3.0, 5.3] + [_r(5.8 + 6.6 * (k / (M - 3)) ** .7) for k in range(M - 2)]
    sfx = [("pad", 0, 13.3, [55, 82.4], 2, .3, .12)]
    for i, x in enumerate(T):
        sfx += [("hit", x, .04, 1200, 5000, .07 if i < 2 else .035), ("thud", x, 95, .08 if i < 2 else .04, .06)]
    W = [[0, 0], [.6, 0]] + [[_r(.6 + .45 * k), k] for k in range(1, 5)]
    sfx += [("thud", 12.6, 50, .3, .3)]
    return {"scene": "stones", "B": B, "T": T, "W": W, "roof": 12.6, "light": 13.3, "walkin": 13.9, "others": [14.4, 15.0],
            "final": 15.0, "total": 18.2, "pay": 13.3, "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 2.2, "say": "One stone."}, {"k": "small", "t": 3.3, "d": 2.0, "say": "It didn't look like much."},
                      {"k": "days", "t": 6.4, "d": 2.6, "say": "He carried one every day."}, {"k": "home", "t": 12.7, "d": 1.4, "say": "Then it was a home."},
                      {"k": "end", "t": 14.3, "d": 3.8, "say": "Every day counts.", "gold": True}]}


def kite() -> dict:
    """Tries: the kite lifts and crashes, again and again; one time the wind holds it."""
    tries = [(1.2, 3.9), (4.6, 7.0), (7.6, 8.5), (8.9, 9.7), (10.0, 10.7), (11.0, 11.6)]      # (start running, kite hits the ground)
    win = 12.0
    W, t, n, sfx = [[0, 0]], .0, 0, [("pad", 0, win + 1.5, [55, 82.4], 2, .4, .13)]
    for a, b in tries + [(win, win + 3.2)]:
        t = max(t, a)
        g = .3 if b - a > 1.5 else .22
        while t < b - .15:
            n += 1; W.append([_r(t), n]); sfx.append(("thud", t, 68, .07, .05)); t += g
        sfx.append(("sweep", a, min(1.6, b - a), 300, 3000, .06, True))
    for a, b in tries:
        sfx += [("thud", b, 55, .2, .2), ("hit", b, .08, 1500, 6000, .06)]
    sfx.append(("sweep", win + .4, 2.4, 300, 7000, .14, True))
    return {"scene": "kite", "W": W, "tries": tries, "win": win, "stop": _r(t), "final": _r(win + 4.4), "total": _r(win + 7.4), "pay": _r(win + 2.4), "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 1.8, "say": "He ran."}, {"k": "crash", "t": 4.0, "d": 1.6, "say": "It fell."},
                      {"k": "again", "t": 7.8, "d": 2.4, "say": "Again. And again."}, {"k": "wind", "t": _r(win + .5), "d": 1.7, "say": "Then the wind held."},
                      {"k": "end", "t": _r(win + 3.0), "d": 4.2, "say": "Keep running.", "gold": True}]}


def plane() -> dict:
    """He throws a paper plane; it dives into the ground. He folds another. The pile grows. The last one flies."""
    T, t, g = [], 1.6, 1.5
    for i in range(22):
        T.append(_r(t)); t += g; g = max(.42, g * .86)
    last = _r(t + .5)
    sfx = [("pad", 0, last, [55, 65.4], 2, .3, .12)]
    for i, x in enumerate(T):
        fl = .55 + .02 * i
        sfx += [("hit", x - .45, .3, 3000, 9000, .025), ("sweep", x, fl, 800, 4000, .05, True), ("hit", x + fl, .06, 2000, 6000, .07), ("thud", x + fl, 90, .05, .05)]
    sfx += [("hit", last - .45, .3, 3000, 9000, .03), ("sweep", last, 3.0, 400, 7000, .12, True)]
    return {"scene": "plane", "T": T, "last": last, "final": _r(last + 3.0), "total": _r(last + 6.2), "pay": _r(last + 1.4), "sfx": sfx,
            "texts": [{"k": "open", "t": .15, "d": 1.4, "say": "He threw it."}, {"k": "fall", "t": 2.4, "d": 1.6, "say": "It crashed."},
                      {"k": "pile", "t": 7.5, "d": 2.4, "say": "He folded another one."}, {"k": "last", "t": _r(last - .4), "d": 1.6, "say": "And another."},
                      {"k": "end", "t": _r(last + 1.8), "d": 4.2, "say": "It only has to fly once.", "gold": True}]}


# ---- owner 2026-12-29, STRICT: one person only, no dialogue, no spoken narration
NOT_SOLO = {"candle", "split", "run"}           # a second person is the story: kept in the file, never picked
SOLO_DROP = {"stairs": "others", "bridge": "others", "stones": "others", "rain": "walkers", "seed": "walkby"}      # extras removed from the picture


def _solo(name: str, fn):
    def make():
        f = fn()
        if name in SOLO_DROP:
            f[SOLO_DROP[name]] = None if SOLO_DROP[name] == "walkby" else []      # the seed's passers-by start at a time, not a list
        return f
    return make


def events(f: dict) -> list:
    """What you hear, as a list: (kind, time, ...). The same timeline drives the picture, so every sound lands on its movement."""
    if "sfx" in f:      # the newer films carry their own sounds
        E, end, tot = [tuple(x) for x in f["sfx"]], f["pay"], f["total"]
        E += [("thud", end, 44, 1.0, .5), ("hit", end, .3, 80, 900, .3), ("pad", end, tot - end, [130.8, 196, 261.6, 329.6], 1.2, 1.6, .24), ("pad", end, tot - end, [65.4, 98], 1.2, 1.6, .26)]
        E += [("bell", end + j * .05, q, .2, 1.5) for j, q in enumerate((261.6, 392, 523.3, 659.3, 784, 1046.5))]
        return E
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


TIMELINES = {"stairs": stairs, "seed": seed, "candle": candle, "split": split, "bridge": bridge, "kite": kite, "doors": doors,
             "rain": rain, "mountain": mountain, "run": run, "stones": stones, "plane": plane}
TIMELINES = {k: _solo(k, f) for k, f in TIMELINES.items()}      # one person only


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
    if not s.get("look"):      # a film written before looks existed: a look of its own, from its title
        import zlib
        s["look"] = pick_look([], zlib.crc32(str(s.get("slug") or s.get("title") or "").encode()))
    f["look"] = s["look"]
    s["film"] = f
    s["texts"] = f.pop("texts", None) or TEXTS[f["scene"]](f)
    for x in s["texts"]:      # words written for this episode replace the film's own
        if (s.get("words") or {}).get(x.get("k")):
            x["say"] = s["words"][x["k"]]


TEXTS = {"stairs": lambda f: [
    {"k": "open", "t": .1, "d": 2.1, "say": "No road ahead."}, {"k": "step", "t": 2.95, "d": 2.1, "say": "So he took one step."},
    {"k": "fall", "t": round(f["fall"]["t"] + f["fall"]["d"] + .15, 2), "d": 1.7, "say": "Some steps break."}, {"k": "again", "t": round(f["up2"][1][0] - .1, 2), "d": 1.9, "say": "He kept climbing."},
    {"k": "end", "t": round(f["top"] + .5, 2), "d": 3.6, "say": "Now there's a road.", "gold": True}]}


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


# ------------------------------------------------------------------ the autopilot: a new episode every day without anyone drawing it
# Each film is a scene that is animated the same way; the AI writes new on-screen words for it from a different lesson each time.
SCENES = {
    "stairs": ("A white stick figure stands on one slab in total darkness with no path ahead. He steps into nothing and a golden step appears under his foot. He climbs faster and faster. "
               "One step breaks and he falls. He gets up and leaps the gap. The camera pulls back on a huge golden zigzag staircase. He stands alone at the top. A counter counts his steps.",
               [("open", 5, "before he moves: the problem, plainly"), ("step", 6, "the moment he steps into nothing"), ("fall", 4, "a step breaks and he falls"),
                ("again", 4, "he gets up and climbs on"), ("end", 6, "the payoff over the whole golden staircase he built")]),
    "seed": ("A white stick figure kneels in the dark and waters a seed. A day counter climbs into the hundreds and nothing grows. He sits down, tired. "
             "The camera dives under the ground: huge golden roots have grown all along. A golden tree bursts up and he stands with his arms up.",
             [("open", 6, "he waters it, day 1"), ("none1", 3, "nothing happens"), ("none2", 3, "still nothing, months later"),
              ("under", 8, "the golden roots revealed under the ground"), ("end", 4, "the payoff beside the tree, a short instruction")]),
    "candle": ("Total darkness. One white stick figure holds a candle. He lights the candle of the person next to him and his own flame stays the same size. "
               "The flame passes down a whole line of people, faster and faster. The camera pulls back on thousands of lights. A counter counts the lights.",
               [("open", 5, "one person, one light"), ("share", 4, "he gives it to someone"), ("smaller", 6, "what giving did not cost him"),
                ("end", 6, "the payoff over thousands of lights")]),
    "split": ("Split screen. Top: a white stick figure skips rope every day on a gold block that barely grows for months, then rises into a tall glowing pillar. "
              "Bottom: a figure on a couch scrolls a phone and slowly slumps. A day counter between them climbs to 365. At the end the gold light reaches the bottom figure, who puts the phone down and stands up.",
              [("open", 4, "both get the same day"), ("mid1", 5, "months in, no visible difference"), ("mid2", 5, "still nothing to see"),
               ("pay", 4, "the moment everyone can see it"), ("end", 5, "kind, to the viewer: start")]),
    "bridge": ("A white stick figure stands at the edge of a cliff with a deep dark gap ahead. He lays one glowing plank at a time and steps onto it. "
               "One plank breaks and falls into the dark; he lays another. He reaches the other side, and the camera pulls back on the whole glowing bridge behind him. A counter counts the planks.",
               [("open", 5, "at the edge, before the first plank"), ("lay", 5, "the first plank goes down"), ("break", 4, "a plank breaks and falls"),
                ("again", 4, "he lays another one"), ("end", 6, "the payoff over the whole bridge he built")]),
    "kite": ("A white stick figure runs across a dark field pulling a kite on a string. It lifts, wobbles and crashes to the ground. He runs again; it crashes again. "
             "Try after try, faster. Then the wind catches it: the kite climbs high, glowing, and he stands still holding the string. A counter counts the tries.",
             [("open", 4, "he starts running with the kite"), ("crash", 3, "the kite crashes"), ("again", 5, "try after try"),
              ("wind", 4, "the wind finally holds it"), ("end", 6, "the payoff: the kite glowing high")]),
    "doors": ("A long dark wall of closed doors. A white stick figure knocks on one door; nothing. He walks to the next and knocks; nothing. "
              "Faster and faster, door after door, a counter climbs. Finally one door opens and warm light floods out; he walks into it.",
              [("open", 4, "the first knock"), ("first", 3, "the first door stays shut"), ("many", 6, "door after door, faster"),
               ("still", 4, "the last knock, almost giving up"), ("end", 6, "the payoff: one door opens")]),
    "rain": ("Heavy rain, wind and lightning in the dark. A white stick figure walks alone with his head down against the wind. "
             "A day counter climbs. The rain thins, the clouds part, warm light floods the ground and he lifts his head.",
             [("open", 5, "walking in the rain"), ("storm", 5, "the worst of the storm, lightning"), ("others", 5, "the longest, loneliest stretch"),
              ("thin", 4, "the rain starts to thin"), ("end", 6, "the payoff in the light")]),
    "mountain": ("Night. A small white stick figure climbs a zigzag path up a huge dark mountain; every step leaves the path glowing behind him. A counter counts the meters. "
                 "He stops, hands on knees, then keeps going. At the top the camera pulls back on the whole mountain with his glowing trail, and dawn lights the sky.",
                 [("open", 5, "the start, top out of sight"), ("climb", 5, "climbing step by step"), ("rest", 4, "he stops, hands on knees"),
                  ("on", 4, "he keeps going"), ("end", 6, "the payoff: the whole glowing trail at dawn")]),
    "run": ("A race in the dark. A white stick figure trips at the start and falls to his knees while everyone runs ahead. He gets up and keeps running. "
            "One by one the other runners stop and sit down along the track; he passes them and breaks the glowing finish tape. A counter counts the kilometres.",
            [("open", 5, "the start, everyone fast"), ("fall", 5, "he falls at the start"), ("up", 5, "he gets up"),
             ("pass", 6, "he passes the runners who stopped"), ("end", 6, "the payoff at the finish")]),
    "stones": ("A white stick figure carries one stone in the dark and sets it down. A day counter speeds up as stones stack one at a time into walls, then a roof. "
               "Warm light switches on inside the little house and he walks into the glowing doorway.",
               [("open", 4, "the first stone"), ("small", 5, "one stone looks like nothing"), ("days", 6, "the days speeding by, stone after stone"),
                ("home", 4, "the house is finished"), ("end", 5, "the payoff: the lights on, he walks in")]),
    "plane": ("A white stick figure throws a paper plane; it nose-dives into the ground. He folds another and throws again; it crashes too. "
              "The pile of crashed planes grows, faster and faster, a counter climbs. The last one glides, rises and flies away over the pile into the light, leaving a glowing trail.",
              [("open", 4, "the first throw"), ("fall", 3, "it crashes"), ("pile", 6, "the pile of failed planes grows"),
               ("last", 4, "the last throw"), ("end", 6, "the payoff: it flies away over the pile")])}


def _l(i, fact):
    return {"id": i, "name": i, "fact": fact, "source": ""}


FITS = {      # themes each picture shows honestly, on top of the channel's general lessons
    "stairs": [_l("no-map", "You rarely see the whole way before you start. The next step usually appears after you take the one in front of you."),
               _l("fall-back", "Falling back a few steps is not starting over. Everything you already climbed is still under you."),
               _l("make-the-road", "Going first means building the road while you walk it."),
               _l("courage-first", "Courage usually comes after the step, not before it."),
             _l("first-10k", "The first big money goal is the slowest one. Each step after it is built on the ones you already climbed.")],
    "seed": [_l("roots-first", "Real progress often grows out of sight first. Not seeing results yet is not the same as nothing happening."),
             _l("water-daily", "Small care repeated every day adds up to things one big effort never could."),
             _l("doubt-season", "The time when you most want to stop is often right before it starts to show."),
             _l("others-doubt", "People who only see the surface will tell you it is not working. Look at what is growing underneath."),
             _l("money-grows-quiet", "Money you save and invest grows slowly and out of sight for years before the growth becomes easy to see.")],
    "candle": [_l("share-light", "Helping someone does not make your own light smaller. Kindness spreads further than you can see."),
               _l("one-person", "One person can start something much bigger than themselves."),
               _l("pass-it-on", "What someone gave you, you can give to the next person. That is how small things reach thousands."),
               _l("first-light", "Someone has to go first, even in the dark.")],
    "split": [_l("same-day", "Everyone gets the same 24 hours. What you repeat inside them decides where you are in a year."),
              _l("invisible-gains", "Daily progress is too small to see for a long time, then suddenly everyone can see it."),
              _l("start-today", "It is never too late to begin. The best day to start was a year ago; the second best is today."),
              _l("trade-scroll", "Trading a little scrolling time for a little practice, every day, changes a whole year.")],
    "bridge": [_l("build-the-way", "Nobody hands you the way across. You build it one piece at a time."),
               _l("broken-piece", "One piece breaking is not the end of the bridge. You lay another."),
               _l("look-back-bridge", "Look back at what you built. Every piece was laid by you.")],
    "kite": [_l("into-the-wind", "Things rise against the wind, not with it."),
             _l("crash-and-run", "Crashing is part of learning to fly something."),
             _l("try-count", "Nobody remembers how many times it fell. They remember it flying.")],
    "doors": [_l("one-yes", "You only need one door to open."),
              _l("each-no", "Every closed door is one less door left to knock on."),
              _l("keep-knocking", "Many people stop knocking right before the door that would have opened."),
             _l("first-client", "In business you hear many nos before the first yes. One customer who says yes can change the whole year.")],
    "rain": [_l("storms-pass", "Hard seasons end, even when it feels like they will not."),
             _l("walk-anyway", "You do not have to feel ready to keep walking."),
             _l("alone-stretch", "Some stretches you walk alone, and that is okay.")],
    "mountain": [_l("look-back", "Look back sometimes. You have climbed further than you think."),
                 _l("rest-not-quit", "Resting is not the same as quitting."),
                 _l("next-step-only", "You do not need to see the top. You need to see the next step."),
             _l("freedom-climb", "Financial freedom is a long climb. Looking back at how far you have come is part of keeping going.")],
    "run": [_l("bad-start", "A bad start decides nothing about the finish."),
            _l("finish-slow", "Finishing slowly beats stopping early."),
            _l("own-race", "Other people stopping does not decide your race.")],
    "stones": [_l("one-a-day", "Big things are often small things done every day for a long time."),
               _l("small-counts", "Nothing you add every day is too small to count."),
               _l("shelter", "What you build slowly becomes the place that holds you."),
             _l("save-daily", "A small amount saved every day becomes a real cushion. Most savings are boring repetition, not one big win.")],
    "plane": [_l("pile-of-tries", "Every failed try is part of the one that works."),
              _l("adjust", "Each try teaches you something the last one could not."),
              _l("fly-once", "It does not have to work every time. It has to work once."),
             _l("first-dollar", "The first dollar you earn on your own is small, but it proves the whole idea can work.")]}

# ---- the look: every film gets its own light colour, background and figure, never the same as the last ones
PALS = ["gold", "ember", "teal", "rose", "ice", "emerald", "violet", "mono"]
HEADLINE_SHARE = .67      # owner 2026-12-30: about 2 films in 3 get the big headline + glow look; the rest keep the classic one
BGS = ["black", "navy", "plum", "umber", "forest"]
FIGS = ["he", "she"]


def pick_look(old: list, seed: int, scene: str = "") -> dict:
    """old = earlier film log entries (newest last). The colour is not one of the last 4 films' nor the one this picture had
    on its last 2 showings; the background is not the last 2 films'."""
    import random
    rng = random.Random(seed * 7919 + 13)
    seen = [x.get("look") or {} for x in old[-4:]]
    mine = [(x.get("look") or {}).get("pal") for x in old if scene and x.get("place") == scene][-2:]
    used = {(x.get("place"), (x.get("look") or {}).get("pal"), (x.get("look") or {}).get("bg"), (x.get("look") or {}).get("fig")) for x in old}
    head = rng.random() < HEADLINE_SHARE      # owner 2026-12-30: the big headline + glow look on about 2 films in 3
    recent = {l.get("pal") for l in seen} | set(mine)
    for _ in range(60):           # never a picture + look combination that has already gone out
        pal = rng.choice([p for p in PALS if p not in recent] or PALS)
        if head and "mono" not in recent and rng.random() < .5:
            pal = "mono"      # the pure white glow; otherwise a colour under the glow
        bg = "black" if head and rng.random() < .6 else rng.choice([b for b in BGS if b not in {l.get("bg") for l in seen[-2:]}] or BGS)
        fig = rng.choice(FIGS)
        if (scene, pal, bg, fig) not in used:
            break
    return {"pal": pal, "bg": bg, "fig": fig, "head": head, "glow": head}


def as_she(text: str) -> str:
    for a, b in (("He ", "She "), (" he ", " she "), (" his ", " her "), (" him ", " her "), (" him.", " her."), (" him,", " her,"), ("His ", "Her "), (" himself", " herself")):
        text = text.replace(a, b)
    return text


def write(ask, tries: int = 5) -> dict:
    """ask(request) -> the model's JSON text. Returns a checked film episode with new words, a different scene than yesterday."""
    import json
    import random
    import re
    from . import writer
    old = [x for x in writer._log() if x["brand"] == "mot" and x.get("format") == "film"]
    pool = [sc for sc in SCENES if sc not in NOT_SOLO]      # one person only (owner 2026-12-29)
    last = {sc: max((i for i, x in enumerate(old) if x.get("shape") == sc), default=-1) for sc in pool}
    oldest = sorted(pool, key=lambda k: (last[k], k))[:3]      # of the 3 films shown longest ago, a random one: no fixed order
    # the pick changes every hour: one film the AI keeps failing can no longer block the pile (bug 2026-12-28: "run" failed 5 tries, was picked again every run)
    scene = random.Random(len(old) * 31 + int(time.time() // 3600)).choice(oldest) if old else oldest[0]
    used = [x.get("lesson") for x in old[-30:]]
    lessons = [l for l in writer.LESSONS["mot"] if l["id"] not in used] or list(writer.LESSONS["mot"])
    own = [l for l in FITS[scene] if l["id"] not in used] or FITS[scene]
    pick = random.Random(len(old)).sample(own, min(3, len(own))) + random.Random(len(old) + 1).sample(lessons, min(3, len(lessons)))
    br = writer.researched("mot", [x for x in writer._log() if x["brand"] == "mot"])      # an idea from the daily research that scored 7+/10
    if br:
        bl = next(l for l in writer.LESSONS["mot"] if l["id"] == br["lesson"])
        pick = [bl] + [l for l in pick if l["id"] != bl["id"]][:5]
    said = {x.get("words_said", "") for x in old}
    pic, slots = SCENES[scene]
    look = pick_look(old, len(old), scene)
    if look["fig"] == "she":
        pic = as_she(pic)
    STR = {"type": "STRING"}
    head = bool(look.get("head"))
    HEAD_RULES = """
HEADLINE (this film has a big bold headline at the top for the whole film, like a poster):
- "headline_top": 2-5 small words that set it up, e.g. "NOBODY SEES YOUR" or "THE FIRST".
- "headline_big": 1-2 huge key words, max 14 letters, the word people remember, e.g. "QUIET YEARS" or "1 DOLLAR".
- Top + big read as one short phrase about the viewer's life or money. Different words from every caption. No emoji."""
    HEAD_KEYS = ["headline_top", "headline_big"] if head else []
    schema = {"type": "OBJECT", "required": ["lesson", "title", "description", "tags", "words"] + HEAD_KEYS, "propertyOrdering": ["lesson", "words"] + HEAD_KEYS + ["title", "description", "tags"],
              "properties": {**{k: STR for k in HEAD_KEYS}, "lesson": {"type": "STRING", "enum": [l["id"] for l in pick]}, "title": STR, "description": STR, "tags": {"type": "ARRAY", "items": STR},
                             "words": {"type": "OBJECT", "required": [k for k, _, _ in slots], "propertyOrdering": [k for k, _, _ in slots], "properties": {k: STR for k, _, _ in slots}}}}
    problems, best = "", None
    for n in range(tries):
        text = f"""You write the few on-screen words for an almost wordless motivational animation on the channel Unstoppable Steps. Black screen, one white stick figure, gold light at the payoff, no voice.
The picture does the work; the words only point at it. Think of words people screenshot and send to a friend.

THE PICTURE (fixed, it cannot change):
{pic}

PICK ONE LESSON that this picture can honestly show, then write for it:
""" + "\n".join(f"- {l['id']}: {l['fact']}" for l in pick) + """

WORDS (each appears alone on screen at that moment):
""" + "\n".join(f"- {k}: at most {m} words. {why}." for k, m, why in slots) + """

CAPTION RULES (the owner's three rules - every film follows them)
1. HOOK: the first caption ("{first}") must stop the scroll in half a second and make it about the viewer: it speaks to "you"/"your" (e.g. "You got the same 24 hours."). Never a plain description of the picture.
2. TENSION: the middle captions add what the picture cannot show - the doubt, the cost, what most people do at this moment (e.g. "This is where most people quit."). Never describe what is already visible (not "He kept climbing.").
3. REPLY: the last caption ("{last}") makes the viewer want to answer: a short question to them, or a direct "you" line they want to reply to (e.g. "Who gave you your first light?"). It still lands the lesson.

OTHER RULES
- Short plain sentences, like spoken English. Each slot must fit what is on screen at that moment, without just describing it.
- The words together tell one small story with a turn; the last one lands the lesson in fresh words.
- No slogans or cliches (never: never give up, believe in yourself, dream big, grind, hustle, one step at a time, comfort zone, journey, champion, you got this). No exclamation marks, emoji, hashtags or quotes from famous people.
- Kind: never shame anyone. No promises that effort guarantees success.
- "title": max 55 characters, curious and true, not the same as any line. "description": 1-2 plain sentences. "tags": 5 single words.""".replace("{first}", slots[0][0]).replace("{last}", slots[-1][0]) + (writer.brief_text({"brief": br}).replace("ONLY the checked fact above", "ONLY the lesson " + br["lesson"] + " (pick that lesson)") if br else "") + (HEAD_RULES if head else "") + writer._working("mot") + (f"\n\nYour last version was rejected: {problems}. Write a corrected version." if problems else "")
        try:
            r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .95 if not problems else .7}}))
            w = {k: re.sub(r"\s+", " ", str(r["words"].get(k, ""))).strip() for k, _, _ in slots}
            w = {k: (v[:1].upper() + v[1:] + ("" if v[-1:] in ".?," else ".")) if v else v for k, v in w.items()}      # a capital and a full stop, like the hand-made films
            bad = [f"{k} has {len(w[k].split())} words (max {m})" for k, m, _ in slots if not 1 <= len(w[k].split()) <= m]
            bad += [f"{k} uses a cliche" for k in w if re.search(writer.CLICHES, w[k], re.I)]
            bad += [f"{k} has an exclamation mark or emoji" for k in w if re.search(r"[!#\U0001F300-\U0001FAFF]", w[k])]
            bad += caption_rules(w, slots)
            if " / ".join(w.values()) in said:
                bad.append("these exact words were used before")
            if len(str(r.get("title", ""))) > 60 or not r.get("title"):
                bad.append("title too long or missing")
            if (same := writer.same_opening("mot", w[slots[0][0]], str(r.get("title", "")))):
                bad.append(same + ": write a new opening and title")
            if head:
                ht, hb = str(r.get("headline_top", "")).strip(), str(r.get("headline_big", "")).strip()
                hbad = []
                if not 1 <= len(hb.split()) <= 2 or len(hb) > 14:
                    hbad.append("headline_big must be 1-2 words, max 14 letters")
                if not 1 <= len(ht.split()) <= 5:
                    hbad.append("headline_top must be 1-5 words")
                if re.search(r"[!#\U0001F300-\U0001FAFF]", ht + hb):
                    hbad.append("the headline has an exclamation mark or emoji")
                if hbad and n >= 1:      # no good headline twice: this film keeps the classic look rather than not going out
                    print("mot film: no usable headline, classic look instead:", "; ".join(hbad), flush=True)
                    look = {**look, "head": False, "glow": False}
                    head = False
                else:
                    bad += hbad
            if (near := writer.too_close_to_breakout("mot", str(r.get("title", "")))):
                bad.append(f"the title is too close to someone else's video '{near}': write your own")
            if bad:
                problems = "; ".join(bad)
                print(f"mot film try {n + 1}: {problems}", flush=True)
                continue
            marks, fix = _editor(pic, slots, w, ask)
            if min(marks.values()) >= 7 and (not best or min(marks.values()) > min(best[2].values())):
                best = (r, w, marks)
            if min(marks.values()) < 8:      # A+ standard: every mark 8 or more
                problems = f"the editor scored it {marks}: {fix}"
                print(f"mot film try {n + 1}: {problems[:300]}", flush=True)
                continue
        except (ValueError, KeyError, TypeError) as e:
            problems = str(e)[:300]
            continue
        return _brief(_episode(r, w, pick, scene, marks, look), br)
    if best:      # no draft reached A+; the best one 7+ still goes out (the channel never goes dark), marked in the log
        print(f"mot film: below A+ after {tries} tries, using the best {best[2]}", flush=True)
        return {**_brief(_episode(best[0], best[1], pick, scene, best[2], look), br), "below_a_plus": True}
    raise RuntimeError(f"no film words after {tries} tries: {problems}")


def _editor(pic: str, slots: list, w: dict, ask) -> tuple[dict, str]:
    """A separate, strict read of the words against the fixed picture. 8 = as good as the best wordless motivation films."""
    I = {"type": "INTEGER"}
    shown = "\n".join(f"- {k} ({why}): {w[k]}" for k, _, why in slots)
    raw = ask({"contents": [{"parts": [{"text": f"""You are the toughest editor of an almost wordless motivational animation channel. Grade for an A+ standard:
8 = as good as the best wordless motivation films that people screenshot; 5 = average. THE PICTURE: {pic}
THE WORDS, each alone on screen at its moment:
{shown}
Score 1-10: send (would a tired viewer screenshot this and send it to a friend?), fits (does every line fit what is on screen at that moment?),
fresh (said in a way they have not heard a hundred times?), turn (is there a real turn, and does the last line land?),
hook (does the FIRST line stop the scroll in half a second and make it about the viewer? a plain description of the picture is at most 4),
tension (do the MIDDLE lines add what the picture cannot show - doubt, cost, what most people do? lines that only describe what we see are at most 4),
reply (does the LAST line make the viewer want to answer - a question to them or a direct "you" line? a statement about "him" is at most 5).
"fix": the most useful concrete change, max 30 words."""}]}],
               "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": list(MARKS) + ["fix"],
                   "properties": {**{k: I for k in MARKS}, "fix": {"type": "STRING"}}}}})
    r = json.loads(raw)
    return {k: int(r[k]) for k in MARKS}, str(r.get("fix", ""))[:300]


MARKS = ("send", "fits", "fresh", "turn", "hook", "tension", "reply")
YOU = re.compile(r"\b(you|your|you're|yours|yourself)\b", re.I)


def caption_rules(w: dict, slots: list) -> list[str]:
    """The owner's 3 caption rules (2026-12-23), the parts a program can check; the editor judges the rest."""
    keys = [k for k, _, _ in slots]
    first, last, mid = w[keys[0]], w[keys[-1]], [w[k] for k in keys[1:-1]]
    bad = []
    if not YOU.search(first):
        bad.append(f"rule 1: the first caption must speak to the viewer ('you'/'your'): \"{first}\"")
    if not (last.rstrip().endswith("?") or YOU.search(last)):
        bad.append(f"rule 3: the last caption must be a question to the viewer or a direct 'you' line: \"{last}\"")
    if mid and all(re.match(r"^(he|she|they)\s+(kept|did|went|stood|sat|took|climbed|walked|got|gave|held|watered)\b", m, re.I) for m in mid):
        bad.append("rule 2: the middle captions only describe what he does; add the doubt, the cost or what most people do")
    return bad


class NotGoodEnough(Exception):
    """An old film's captions could not be upgraded to 7/10 on every mark."""


def words_of(s: dict) -> dict:
    """The captions a stocked film would show: its own words, else the scene's hand-made ones."""
    if s.get("words"):
        return dict(s["words"])
    f = TIMELINES[s["film"]["scene"]]()
    return {x["k"]: x["say"] for x in (f.get("texts") or TEXTS[f["scene"]](f))}


def _problems(w: dict, slots: list) -> list[str]:
    from . import writer
    bad = [f"{k} has {len(w.get(k, '').split())} words (max {m})" for k, m, _ in slots if not 1 <= len(w.get(k, "").split()) <= m]
    bad += [f"{k} uses a cliche" for k in w if re.search(writer.CLICHES, w[k], re.I)]
    bad += [f"{k} has an exclamation mark or emoji" for k in w if re.search(r"[!#\U0001F300-\U0001FAFF]", w[k])]
    return bad + caption_rules(w, slots)


def upgrade(s: dict, ask, tries: int = 4) -> dict:
    """Owner 2026-12-23: films written before the 3 caption rules are upgraded, not thrown away. Same picture, same
    lesson, same story; only the captions are rewritten to the rules and scored again. Kept only if every mark is 7+."""
    from . import writer
    scene = s["film"]["scene"]
    pic, slots = SCENES[scene]
    keys = [k for k, _, _ in slots]
    w0 = words_of(s)
    if not _problems(w0, slots) and set(MARKS) <= set(s.get("editor") or {}) and min(s["editor"][k] for k in MARKS) >= 7:
        return s      # already follows the rules
    lid = (s.get("ingredients") or {}).get("lesson", "")
    lesson = next((l for l in [x for v in FITS.values() for x in v] + writer.LESSONS["mot"] if l["id"] == lid), None)
    STR = {"type": "STRING"}
    schema = {"type": "OBJECT", "required": ["words"], "properties": {"words": {"type": "OBJECT", "required": keys, "propertyOrdering": keys, "properties": {k: STR for k in keys}}}}
    problems, best = "", None
    for n in range(tries):
        text = f"""Upgrade the on-screen captions of an almost wordless motivational film on Unstoppable Steps. The picture and the lesson stay exactly the same.
THE PICTURE (fixed): {pic}
THE LESSON (keep it): {lesson['fact'] if lesson else s.get('summary', '')}
THE OLD CAPTIONS (keep the story and what works, fix what breaks the rules):
""" + "\n".join(f"- {k}: {w0.get(k, '')}" for k in keys) + """

NEW CAPTIONS, one per slot (each appears alone on screen at that moment):
""" + "\n".join(f"- {k}: at most {m} words. {why}." for k, m, why in slots) + f"""

CAPTION RULES (the owner's three rules)
1. HOOK: the first caption ("{keys[0]}") stops the scroll in half a second and speaks to the viewer ("you"/"your").
2. TENSION: the middle captions add what the picture cannot show - the doubt, the cost, what most people do. Never just describe what we see.
3. REPLY: the last caption ("{keys[-1]}") is a short question to the viewer or a direct "you" line they want to answer, and still lands the lesson.
Plain spoken English. No slogans or cliches, no exclamation marks, emoji, hashtags or famous quotes. Kind; no promise that effort guarantees success.""" + (f"\n\nYour last version was rejected: {problems}. Fix exactly that." if problems else "")
        r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .8 if not problems else .6}}))
        w = {k: re.sub(r"\s+", " ", str(r["words"].get(k, ""))).strip() for k in keys}
        w = {k: (v[:1].upper() + v[1:] + ("" if v[-1:] in ".?," else ".")) if v else v for k, v in w.items()}
        bad = _problems(w, slots)
        if bad:
            problems = "; ".join(bad)
            print(f"mot upgrade try {n + 1}: {problems[:300]}", flush=True)
            continue
        marks, fix = _editor(pic, slots, w, ask)
        if min(marks.values()) >= 7 and (not best or min(marks.values()) > min(best[1].values())):
            best = (w, marks)
        if min(marks.values()) >= 8:
            break
        problems = f"the editor scored it {marks}: {fix}"
        print(f"mot upgrade try {n + 1}: {problems[:300]}", flush=True)
    if not best:
        raise NotGoodEnough(f"captions could not reach 7/10 on every mark: {problems[:300]}")
    w, marks = best
    words = " / ".join(w.values())
    s = {**s, "words": w, "words_said": words, "plot": f"{scene} film: {words}", "editor": marks, "upgraded": {"from": w0, "date": __import__("datetime").date.today().isoformat()}}
    s["ingredients"] = {**s.get("ingredients", {}), "words_said": words}
    return s


def _brief(ep: dict, br: dict | None) -> dict:
    if br and ep["ingredients"]["lesson"] == br["lesson"]:
        ep["ingredients"]["brief"] = br["id"]          # this researched idea is used up
        ep["research"] = {"idea": br["title"], "sources": br.get("sources", [])}
    return ep


def _episode(r: dict, w: dict, pick: list, scene: str, marks: dict, look: dict | None = None) -> dict:
        lesson = next((l for l in pick if l["id"] == r["lesson"]), pick[0])
        words = " / ".join(w.values())
        slug = re.sub(r"[^a-z0-9]+", "-", r["title"].lower()).strip("-")[:60]
        return {"slug": slug, "title": r["title"].strip(), "plot": f"{scene} film: {words}", "summary": lesson["fact"], "description": r["description"].strip() + "\n\nSave this for the day you need it.",
                "tags": [str(x).strip("#").lower() for x in r.get("tags", [])][:5] or ["motivation"], "brand": "mot", "hook": "", "people": {"a": {"name": "She" if (look or {}).get("fig") == "she" else "He"}}, "look": look or {},
                "lines": [{"who": "narr", "text": words, "view": "film", "items": []}], "film": {"scene": scene}, "words": w, "sources": [], "words_said": words,
                "ingredients": {"format": "film", "lesson": lesson["id"], "shape": scene, "opener": "dark", "cast": (look or {}).get("fig", "he"), "place": scene,
                                "look": look or {}, "words_said": words}, "editor": marks,
                **({"headline": {"top": str(r.get("headline_top", "")).strip(), "big": str(r.get("headline_big", "")).strip()}} if (look or {}).get("head") else {})}


# ------------------------------------------------------------------ quality gate on the FINISHED film (owner 2026-12-23: "add a quality measure")
FILM_MIN = 7      # every mark of the picture editor, out of 10; below it the film is not posted and the next run makes a new one


def _meter(video) -> dict:
    """Loudness (LUFS), true peak (dBTP), loudest moment (dB), size, frame rate and length of the finished film."""
    import json
    import re
    import subprocess
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", str(video)],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(x for x in p["streams"] if x["codec_type"] == "video")
    a, b = v["r_frame_rate"].split("/")
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true,volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = e[e.rfind("Summary:"):]
    num = lambda pat, txt: float(m.group(1)) if (m := re.search(pat, txt)) else -99.0
    return {"w": int(v["width"]), "h": int(v["height"]), "fps": round(int(a) / int(b), 2), "sec": round(float(p["format"]["duration"]), 2),
            "lufs": num(r"I:\s+(-?[\d.]+) LUFS", summ), "peak": num(r"Peak:\s+(-?[\d.]+) dBFS", summ), "loudest": num(r"max_volume: (-?[\d.]+) dB", e),
            "has_audio": any(x["codec_type"] == "audio" for x in p["streams"])}


def review(s: dict, video, ask) -> dict:
    """Technical checks + a picture editor who looks at the finished film. Raises StoryError when it is not good enough to post."""
    import base64
    import io
    import json
    import subprocess
    from PIL import Image
    from . import story
    m = _meter(video)
    bad = []
    if (m["w"], m["h"]) != (1080, 1920):
        bad.append(f"size {m['w']}x{m['h']}, not 1080x1920")
    if m["fps"] < 29:
        bad.append(f"{m['fps']} fps")
    if not 8 <= m["sec"] <= 45:
        bad.append(f"{m['sec']} s long (8-45 s)")
    if not m["has_audio"] or m["loudest"] < -30:
        bad.append("no sound")
    if not -18 <= m["lufs"] <= -12:
        bad.append(f"loudness {m['lufs']} LUFS (wanted about -15)")
    if m["peak"] > -0.5:
        bad.append(f"clipping risk: peak {m['peak']} dBTP")
    if bad:
        raise story.StoryError("film QA failed: " + "; ".join(bad))
    # the picture editor sees one still in the middle of every line of words, plus the final frame, as one contact sheet
    times = [x["t"] + x["d"] * .6 for x in s["texts"]] + [m["sec"] - .4]
    tiles = []
    for t in times:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{min(t, m['sec'] - .1):.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=270:480", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
        tiles.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    cols = min(4, len(tiles))
    sheet = Image.new("RGB", (cols * 270 + (cols - 1) * 8, ((len(tiles) + cols - 1) // cols) * 488 - 8), (60, 60, 60))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 278, (i // cols) * 488))
    buf = io.BytesIO()
    sheet.save(buf, "JPEG", quality=85)
    sheet.save(str(video.parent / "review-sheet.jpg"), "JPEG", quality=85)
    words = "\n".join(f"{i + 1}. {x['say']}" for i, x in enumerate(s["texts"]))
    I = {"type": "INTEGER"}
    prompt = f"""You are the toughest editor of Unstoppable Steps, an almost wordless motivational animation channel (black screen, one white stick figure, gold light at the payoff, a few words on screen).
The image is a contact sheet of the FINISHED vertical film, read left to right: one still for each line of words, then the final frame.
The words, in order:
{words}
Score 1-10 (8 = as good as the best wordless motivation films people screenshot; 5 = average):
"readable" every line is fully on screen, large, sharp and easy to read on a phone; nothing cut off or overlapping the figure.
"matches" each still shows what its words say, and the story reads from the pictures alone.
"polished" clean, premium look: balanced composition, consistent style, nothing broken, glitchy, empty or misplaced.
"payoff" the final frames land the lesson (the gold moment) and would make someone stop scrolling and send it.
"fix": the most useful concrete change, max 30 words."""
    try:
        raw = ask({"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}]}],
                   "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": ["readable", "matches", "polished", "payoff", "fix"],
                       "properties": {"readable": I, "matches": I, "polished": I, "payoff": I, "fix": {"type": "STRING"}}}}})
        r = json.loads(raw)
        marks = {k: int(r[k]) for k in ("readable", "matches", "polished", "payoff")}
    except Exception as e:  # noqa: BLE001 - the picture editor could not be reached: the technical checks above still passed
        return {**m, "picture": f"not reviewed ({type(e).__name__}: {str(e)[:120]})"}
    if min(marks.values()) < FILM_MIN:
        raise story.StoryError(f"the picture editor scored the finished film {marks}: {str(r.get('fix', ''))[:200]}")
    return {**m, "picture": marks}

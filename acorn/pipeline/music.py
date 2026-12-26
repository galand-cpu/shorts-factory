"""Original Acorn Lane music + little sound effects, mixed under the dialogue -> mix.wav.

Every tune is composed here from simple rules (no samples of anyone's song): a bouncy theme for the title and goodbye,
and a soft bed per scene mood whose key, tempo and instruments change with the episode, so no two episodes sound alike.
Played through FluidSynth with a free General MIDI soundfont (FS / SF2 env vars), falling back to a built-in synth.

usage: python -m acorn.pipeline.music <episode folder>
"""
from __future__ import annotations

import json
import os
import random
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
FS = os.environ.get("FS") or shutil.which("fluidsynth") or ""
SF2 = os.environ.get("SF2", "/usr/share/sounds/sf2/FluidR3_GM.sf2")
# GM programs: 12 marimba, 9 glockenspiel, 45 pizzicato, 24 nylon guitar, 73 flute, 46 harp, 0 piano, 32 acoustic bass,
# 10 music box, 11 vibraphone, 71 clarinet, 105 banjo, 21 accordion
MOODS = {
    "happy":     {"bpm": (104, 118), "lead": [12, 24, 105], "pad": [46, 24], "drums": True},
    "playful":   {"bpm": (112, 124), "lead": [12, 9, 45], "pad": [45, 24], "drums": True},
    "calm":      {"bpm": (76, 88), "lead": [73, 10, 46], "pad": [46, 0], "drums": False},
    "curious":   {"bpm": (92, 102), "lead": [45, 11, 71], "pad": [45, 46], "drums": False},
    "sad":       {"bpm": (66, 74), "lead": [0, 73], "pad": [0, 46], "drums": False},
    "adventure": {"bpm": (116, 128), "lead": [71, 12, 21], "pad": [24, 45], "drums": True},
    "sleepy":    {"bpm": (60, 68), "lead": [10, 46], "pad": [46], "drums": False},
}
SCALE = [0, 2, 4, 7, 9]                       # major pentatonic: always sweet, never clashes
PROGS = [[0, 5, 3, 4], [0, 3, 4, 0], [0, 4, 5, 3], [5, 3, 0, 4]]
DEG = {0: (0, 4, 7), 3: (5, 9, 12), 4: (7, 11, 14), 5: (9, 12, 16)}   # I, IV, V, vi


class Midi:
    def __init__(self):
        self.ev = []                            # (tick, order, bytes)

    def prog(self, ch, p):
        self.ev.append((0, 0, bytes([0xC0 | ch, p])))

    def note(self, sec, dur, ch, pitch, vel, bpm=120):
        tk = lambda s: int(s * 960)            # tempo fixed at 60 bpm in the file -> 960 ticks per second
        self.ev.append((tk(sec), 2, bytes([0x90 | ch, pitch, vel])))
        self.ev.append((tk(sec + dur), 1, bytes([0x80 | ch, pitch, 0])))

    def save(self, path):
        def vlq(n):
            out = [n & 0x7F]
            n >>= 7
            while n:
                out.insert(0, (n & 0x7F) | 0x80); n >>= 7
            return bytes(out)
        trk = b"\x00\xff\x51\x03" + (1000000).to_bytes(3, "big")
        last = 0
        for tk, _, b in sorted(self.ev, key=lambda e: (e[0], e[1])):
            trk += vlq(tk - last) + b; last = tk
        trk += b"\x00\xff\x2f\x00"
        Path(path).write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 960) + b"MTrk" + struct.pack(">I", len(trk)) + trk)


def compose(m: Midi, a: float, b: float, mood: str, rnd: random.Random, ch0: int, vol=1.0):
    """A tune from a to b seconds on channels ch0..ch0+2 (lead, chords, bass) + drums on 9."""
    cfg = MOODS.get(mood, MOODS["happy"])
    bpm = rnd.randint(*cfg["bpm"]); beat = 60 / bpm
    key = 60 + rnd.choice([0, 2, 5, 7, -3])
    m.prog(ch0, rnd.choice(cfg["lead"])); m.prog(ch0 + 1, rnd.choice(cfg["pad"])); m.prog(ch0 + 2, 32)
    prog = rnd.choice(PROGS)
    motif = [rnd.choice(range(len(SCALE) * 2)) for _ in range(6)]       # a little phrase that comes back
    t, bar = a, 0
    while t < b - beat:
        deg = prog[bar % 4]
        root = key - 12 + DEG[deg][0]
        for k in range(4):                                            # bass + chord on each beat
            if t + k * beat >= b:
                break
            m.note(t + k * beat, beat * 0.9, ch0 + 2, root - 12 + (7 if k == 2 else 0), int(70 * vol))
            if k in (0, 2):
                for iv in DEG[deg]:
                    m.note(t + k * beat, beat * 1.8, ch0 + 1, key + iv - 12, int(44 * vol))
            if cfg["drums"]:
                m.note(t + k * beat, 0.1, 9, 42 if k % 2 else 36, int((50 if k % 2 else 62) * vol))
        phrase = motif if bar % 2 == 0 else [x + rnd.choice([-1, 0, 1, 2]) for x in motif]
        step = beat / 2 if mood in ("happy", "playful", "adventure") else beat
        for i, d in enumerate(phrase):
            st = t + i * step
            if st >= min(b, t + 4 * beat) or rnd.random() < 0.18:
                continue
            o, s = divmod(max(0, d), len(SCALE))
            m.note(st, step * 0.95, ch0, key + 12 * o + SCALE[s], int(64 * vol))
        t += 4 * beat; bar += 1


def theme(m: Midi, a: float, b: float):
    """The Acorn Lane theme: the same bouncy little tune at every title and goodbye, so children know the show."""
    m.prog(0, 12); m.prog(1, 24); m.prog(2, 32); m.prog(3, 9)
    tune = [67, 72, 72, 74, 76, 74, 72, 69, 67, 69, 72, 76, 74, 72, 74, 72]
    beat = 60 / 112; t = a; i = 0
    chords = [(48, (60, 64, 67)), (53, (57, 60, 65)), (55, (59, 62, 67)), (48, (60, 64, 67))]
    while t < b - beat / 2:
        m.note(t, beat * 0.45, 0, tune[i % 16], 92)
        if i % 4 == 0:
            r, ch = chords[(i // 4) % 4]
            m.note(t, beat * 3.6, 2, r - 12, 80)
            for p in ch:
                m.note(t, beat * 1.8, 1, p, 58)
            m.note(t, 0.6, 3, tune[i % 16] + 12, 60)
        m.note(t, 0.1, 9, 36 if i % 2 == 0 else 42, 64 if i % 2 == 0 else 46)
        t += beat / 2; i += 1


def synth(mid: Path, out: Path, dur: float):
    if FS and Path(SF2).exists():
        subprocess.run([FS, "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", str(out), SF2, str(mid)], check=True, capture_output=True)
        return
    sf.write(out, np.zeros(int(dur * SR) + SR, dtype="float32"), SR)    # no soundfont: dialogue only


def smooth(x: np.ndarray, k: int) -> np.ndarray:
    """Fast moving average (running sum), same length as x."""
    c = np.cumsum(np.concatenate([[0.0], x.astype("float64")]))
    i = np.arange(len(x)); a = np.clip(i - k // 2, 0, len(x)); b = np.clip(i + k // 2 + 1, 0, len(x))
    return ((c[b] - c[a]) / np.maximum(b - a, 1)).astype("float32")


def tt(d):
    return np.arange(int(d * SR)) / SR


def sfx(kind: str) -> np.ndarray:
    if kind == "pop":
        t = tt(0.12); return 0.5 * np.sin(2 * np.pi * np.cumsum(700 + 900 * t / 0.12) / SR) * np.exp(-t * 30)
    if kind == "boing":
        t = tt(0.4); return 0.4 * np.sin(2 * np.pi * np.cumsum(260 + 300 * np.exp(-t * 7) * (1 + 0.3 * np.sin(t * 55))) / SR) * np.exp(-t * 6)
    if kind == "chime":
        t = tt(1.2); f = 1318.5
        return 0.35 * (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * np.exp(-t * 3)
    if kind == "whoosh":
        t = tt(0.5); n = np.random.default_rng(3).standard_normal(len(t))
        return 0.18 * np.convolve(n, np.ones(40) / 40, "same") * np.sin(np.pi * t / 0.5)
    return np.zeros(1)


def build(ep: Path):
    tl = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    dur = tl["duration"]
    rnd = random.Random(tl["title"])
    m = Midi()
    for sc in tl["scenes"]:
        if sc["set"] == "title":
            theme(m, sc["start"], sc["end"])
        else:
            compose(m, sc["start"] + 0.3, sc["end"], sc.get("mood", "happy"), rnd, 4, 0.9)
    mid = ep / "score.mid"; m.save(mid)
    wav = ep / "score.wav"; synth(mid, wav, dur)
    music, sr = sf.read(wav, dtype="float32", always_2d=True); music = music.mean(axis=1)
    if sr != SR:
        music = np.interp(np.arange(int(len(music) * SR / sr)) * sr / SR, np.arange(len(music)), music).astype("float32")
    voice, vsr = sf.read(ep / "dialogue.wav", dtype="float32")
    voice = np.interp(np.arange(int(len(voice) * SR / vsr)) * vsr / SR, np.arange(len(voice)), voice).astype("float32")
    n = int(dur * SR) + SR
    music = np.pad(music, (0, max(0, n - len(music))))[:n]; voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    hop = SR // 20                                             # duck the music while anyone talks
    lvl = np.sqrt(smooth(voice ** 2, hop))
    duck = np.where(lvl > 0.02, 0.32, 1.0)
    duck = smooth(duck, SR // 4)
    titles = np.zeros(n, dtype=bool)
    for sc in tl["scenes"]:
        if sc["set"] == "title":
            titles[int(sc["start"] * SR):int(sc["end"] * SR)] = True
    gain = np.where(titles, 0.9 * np.maximum(duck, 0.45), 0.55 * duck)
    peak = np.max(np.abs(music)) or 1
    mix = voice * 1.0 + music / peak * gain * 0.42
    fx = np.zeros(n, dtype="float32")
    for sc in tl["scenes"]:
        if sc["set"] != "title":
            for k, x in ((sc["start"], "whoosh"),):
                a = sfx(x); i = int(k * SR); fx[i:i + len(a)] += a[: n - i]
        for b in sc["beats"]:
            act, show = b.get("action"), b.get("show")
            if act in ("jump", "spin"):
                a = sfx("boing"); i = int((b["start"] + 0.1) * SR); fx[i:i + len(a)] += a[: n - i]
            if show:
                i0 = b["start"]
                if show.get("kind") == "count":
                    nn = max(1, min(10, int(show.get("n", 3)))); per = max(0.5, min(1.2, (b["end"] - b["start"] - 1.2) / nn))
                    for j in range(nn):
                        a = sfx("pop"); i = int((i0 + j * per) * SR); fx[i:i + len(a)] += a[: n - i]
                else:
                    a = sfx("chime"); i = int(i0 * SR); fx[i:i + len(a)] += a[: n - i]
    mix = mix + fx * 0.6
    raw = ep / "mix_raw.wav"; sf.write(raw, mix / (np.max(np.abs(mix)) or 1) * 0.9, SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-2:LRA=9", "-ar", str(SR),
                    str(ep / "mix.wav")], check=True)
    raw.unlink(missing_ok=True)
    return ep / "mix.wav"


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))

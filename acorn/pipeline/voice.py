"""Script -> voices (Kokoro, free, CPU) -> dialogue.wav + timeline.json with lip-sync loudness per friend.

usage: python -m acorn.pipeline.voice <episode folder>      (reads script.json, writes dialogue.wav, timeline.json)
Model files: KOKORO_MODEL / KOKORO_VOICES env vars (defaults: ~/.cache/hyperframes/tts/...).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000
ENV_RATE = 50
# fixed voice per friend so every episode sounds like the same show; pitch > 1 makes a younger, smaller voice
VOICES = {
    "Narrator": ("af_heart", 1.0, 0.92),
    "Hazel": ("af_bella", 1.12, 0.95),
    "Puddle": ("af_nova", 1.22, 0.97),
    "Bramble": ("am_puck", 1.22, 0.9),
    "Otis": ("am_echo", 1.12, 0.98),
    "Granny Moss": ("bf_emma", 0.96, 0.86),
}
GAP = 0.6             # breath between lines
ASK_PAUSE = 1.6       # after a question to the viewer, little ones get time to answer
SCENE_GAP = 1.1       # room for the circle wipe
TITLE_LEN = 5.5
END_LEN = 6.0
HOME = Path.home() / ".cache" / "hyperframes" / "tts"


def kokoro():
    from kokoro_onnx import Kokoro
    m = os.environ.get("KOKORO_MODEL") or str(HOME / "models" / "kokoro-v1.0.onnx")
    v = os.environ.get("KOKORO_VOICES") or str(HOME / "voices" / "voices-v1.0.bin")
    return Kokoro(m, v)


def pitch(a: np.ndarray, p: float) -> np.ndarray:
    """Raise/lower pitch, keep length (ffmpeg asetrate + atempo)."""
    if abs(p - 1) < 0.01:
        return a
    with tempfile.TemporaryDirectory() as d:
        i, o = Path(d) / "i.wav", Path(d) / "o.wav"
        sf.write(i, a, SR)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(i), "-af",
                        f"asetrate={int(SR * p)},aresample={SR},atempo={1 / p:.4f}", str(o)], check=True)
        b, _ = sf.read(o, dtype="float32")
    return b


def clean(text: str) -> str:
    text = re.sub(r"\*+|_+|#", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def envelope(a: np.ndarray) -> list:
    hop = SR // ENV_RATE
    n = len(a) // hop
    if n == 0:
        return []
    r = np.sqrt(np.mean(a[: n * hop].reshape(n, hop) ** 2, axis=1))
    top = np.percentile(r, 92) or 1e-6
    e = np.clip((r - top * 0.12) / (top * 0.85), 0, 1)
    sm = np.convolve(e, [0.25, 0.5, 0.25], mode="same")
    return [round(float(v), 3) for v in sm]


def hold_for(show: dict | None) -> float:
    """Extra seconds a teaching card stays so little ones can look and count along."""
    if not show:
        return 0.0
    if show.get("kind") == "count":
        return 1.2 + 0.85 * max(1, min(10, int(show.get("n", 3))))
    return 2.2


def build(ep: Path) -> dict:
    sc = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    tts = kokoro()
    clips, t = [], 0.0
    env_tracks: dict = {}
    env_only: list = []
    scenes = [{"set": "title", "start": 0.0, "end": TITLE_LEN, "cast": [], "beats": []}]
    intro = f"Acorn Lane Pals! {sc['title']}."
    a, _ = tts.create(intro, voice=VOICES["Narrator"][0], speed=0.95, lang="en-us")
    clips.append((0.8, a, "Narrator")); t = TITLE_LEN
    for s in sc["scenes"]:
        start = t; t += 0.6
        beats = []
        for ln in s["lines"]:
            who = ln.get("who", "Narrator")
            text = clean(ln.get("text", ""))
            if not text:
                continue
            if who in ("All", "Everyone"):          # a little chorus of the friends in this scene, mouths all moving
                voices = [n for n in s.get("cast", []) if n in VOICES][:3] or ["Hazel", "Puddle", "Otis"]
                parts = []
                for n in voices:
                    v, p, spd = VOICES[n]
                    x, _ = tts.create(text, voice=v, speed=spd, lang="en-us"); parts.append((n, pitch(np.asarray(x, dtype="float32"), p)))
                L = max(len(x) for _, x in parts)
                a = sum(np.pad(x, (0, L - len(x))) for _, x in parts) / len(parts) * 1.3
                b0 = t
                for k, (n, x) in enumerate(parts):
                    clips.append((t + 0.03 * k, x * 0, n))      # silent copy: gives each friend lip-sync loudness
                    env_only.append((t + 0.03 * k, x, n))
                clips.append((t, a, "Narrator"))
            else:
                v, p, spd = VOICES.get(who, VOICES["Narrator"])
                a, _ = tts.create(text, voice=v, speed=spd, lang="en-us")
                a = pitch(np.asarray(a, dtype="float32"), p)
                b0 = t
                clips.append((t, a, who))
            d = len(a) / SR
            t += d
            hold = hold_for(ln.get("show"))
            end = max(t + GAP + (ASK_PAUSE if text.rstrip().endswith("?") else 0), b0 + hold)
            beats.append({"start": round(b0, 3), "end": round(end, 3), "who": who, "text": text,
                          "emotion": ln.get("emotion", "happy"), "action": ln.get("action", "idle"),
                          "show": ln.get("show"), "shot": ln.get("shot")})
            t = end
        t += SCENE_GAP
        scenes.append({"set": s.get("set", "lane"), "time": s.get("time", "day"), "weather": s.get("weather", "clear"),
                       "season": s.get("season", "spring"), "mood": s.get("mood", "happy"), "cast": s.get("cast", []),
                       "start": round(start, 3), "end": round(t, 3), "beats": beats})
    outro = sc.get("goodbye") or "That's all for today on Acorn Lane. Bye bye, friends! See you next time!"
    a, _ = tts.create(clean(outro), voice=VOICES["Narrator"][0], speed=0.92, lang="en-us")
    clips.append((t + 0.6, a, "Narrator"))
    scenes.append({"set": "title", "start": round(t, 3), "end": round(t + END_LEN, 3), "cast": [], "beats": [], "end_card": True})
    total = t + END_LEN
    mix = np.zeros(int(total * SR) + SR, dtype="float32")
    for (st, a, who) in clips + [(st, x, n) for (st, x, n) in env_only]:
        i = int(st * SR)
        if any(a is c[1] for c in clips):
            mix[i:i + len(a)] += a[: len(mix) - i]
        if who != "Narrator" and (abs(a).max() > 0 if len(a) else False):
            e = env_tracks.setdefault(who, [0.0] * (int(total * ENV_RATE) + ENV_RATE))
            j = int(st * ENV_RATE)
            for k, v in enumerate(envelope(a)):
                if j + k < len(e):
                    e[j + k] = v
    peak = float(np.max(np.abs(mix))) or 1.0
    sf.write(ep / "dialogue.wav", mix / peak * 0.89, SR)
    tl = {"title": sc["title"], "lesson": sc.get("lesson", ""), "duration": round(total, 3), "env_rate": ENV_RATE,
          "env": env_tracks, "scenes": scenes}
    (ep / "timeline.json").write_text(json.dumps(tl), encoding="utf-8")
    return tl


if __name__ == "__main__":
    tl = build(Path(sys.argv[1]))
    print("duration", round(tl["duration"], 1), "s,", sum(len(s["beats"]) for s in tl["scenes"]), "beats")

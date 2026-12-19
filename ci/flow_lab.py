"""Listening test: the same scene said three ways. Sound only, no uploads, nothing saved."""
import json, os, shutil, subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from ci import voice_lab
from worker import story

ROOT, OUT = voice_lab.ROOT, voice_lab.OUT


def soft_mix(s: dict, brand: str, src: Path, out: Path) -> None:
    """Like story.mix, but a whisper stays quieter than a shout, line ends aren't chopped, and there is room sound under the pauses."""
    keep = story._run
    rms = {}
    for f in sorted(src.glob("[0-9][0-9].wav")):
        x = story._load(f)
        lv = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, "same"))
        rms[f.stem] = 20 * np.log10(float(np.sqrt((lv[lv > lv.max() * .1] ** 2).mean())) + 1e-9)
    mid = float(np.median(list(rms.values())))

    def run(cmd, **kw):
        af = cmd[cmd.index("-af") + 1] if "-af" in cmd else ""
        if "silenceremove" in af:      # one line of speech
            stem = Path(cmd[cmd.index("-i") + 1]).stem
            gain = -21 + .45 * max(-12, min(8, rms[stem] - mid)) - rms[stem]      # keep 45% of the natural loudness difference
            trim = "silenceremove=start_periods=1:start_threshold=-52dB:start_silence=0.05"
            phone = "highpass=f=380,lowpass=f=3300,acompressor=threshold=-20dB:ratio=4," if "highpass" in af else ""
            cmd = list(cmd)
            cmd[cmd.index("-af") + 1] = (f"aresample=48000,volume={gain:.2f}dB,{trim},afade=t=in:d=0.012,areverse,{trim},afade=t=in:d=0.05,areverse,"
                                         f"{phone}alimiter=limit=0.8:level=false,aresample=48000")
        return keep(cmd, **kw)
    t = json.loads(json.dumps(s))
    for l in t["lines"]:      # 0.05 s of natural line ending is kept on both sides, so the written pause shrinks by that much
        l["pause"] = max(.04, l["pause"] - .1)
    room, load = np.random.default_rng(3), story.music

    def bed(total, mood, seed):
        y = load(total, mood, seed)
        n = np.convolve(room.normal(0, 1, len(y)), np.ones(24) / 24, "same")
        return (y + .035 * n / np.abs(n).std()).astype("float32") if len(y) else y
    try:
        story._run, story.music = run, bed
        story.mix(t, brand, src, out)
    finally:
        story._run, story.music = keep, load


def main() -> int:
    shutil.rmtree(ROOT / "config" / "secrets", ignore_errors=True)      # this test needs no logins
    py, env, ok = voice_lab.setup(), voice_lab._env(), 0
    for brand in os.environ.get("FLOW_BRANDS", "ntm cpf").split():
        try:
            s = story.validate(json.loads((ROOT / "samples-voice" / f"{brand}.json").read_text(encoding="utf-8")), brand)
            d = OUT / "flow" / brand
            (d / "today").mkdir(parents=True, exist_ok=True)
            jobs = [{"id": f"{i:02d}", "say": story.spoken(l["text"]), "voice": story.cast(s, brand, l["who"]), "how": l.get("how", "")} for i, l in enumerate(s["lines"])]
            for x in (d, d / "today"):
                (x / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
            subprocess.run([py, str(ROOT / "worker" / "qwen_say.py"), str(d / "today")], check=True, env=env)
            subprocess.run([py, str(ROOT / "worker" / "flow_say.py"), str(d)], check=True, env=env)
            print("FLOW", brand, json.dumps(json.loads((d / "report.json").read_text(encoding="utf-8"))), flush=True)
            for k in ("today", "take", "acted"):
                wav = d / f"{k}.wav"
                story.mix(s, brand, d / k, wav) if k == "today" else soft_mix(s, brand, d / k, wav)
                o = OUT / f"flow-{brand}-{k}"
                o.mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "192k", str(o / "preview.mp4")], check=True)
                ok += 1
        except Exception as e:  # noqa: BLE001
            print("FLOW FAILED", brand, type(e).__name__, str(e)[:600], flush=True)
    return 0 if ok == 2 * 3 else 1

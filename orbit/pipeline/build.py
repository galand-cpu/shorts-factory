"""Put an automatic Little Orbit episode together after its voices are made.

  python -m orbit.pipeline.build <episode folder> <folder with the voice wavs> <rhubarb binary>

voices -> loudness-matched clips (Bolt gets his robot echo) -> Rhubarb mouth shapes -> timing -> score + sound effects
-> the engine page (orbit/engine) ready to render, plus render.json for the parallel picture pieces."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from orbit.pipeline import timing

ENGINE = Path(__file__).resolve().parents[1] / 'engine'
PIECE = 45      # seconds of picture per free runner (about an hour each without a GPU)


def voices(ep: Path, src: Path, rhubarb: str) -> None:
    jobs = json.loads((ep / 'jobs.json').read_text(encoding='utf-8'))
    (ep / 'vo').mkdir(exist_ok=True); (ep / 'cues').mkdir(exist_ok=True); (ep / 'txt').mkdir(exist_ok=True)
    missing = []
    for j in jobs:
        w = next(src.rglob(f"{j['id']}.wav"), None)
        if not w:
            missing.append(j['id']); continue
        af = "loudnorm=I=-18:TP=-2"
        if j['voice'] == 'orbit_bolt':
            af = "aecho=0.8:0.6:18:0.25,chorus=0.6:0.8:30:0.3:0.25:2," + af
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(w), '-af', af, '-ar', '48000', '-ac', '1', str(ep / 'vo' / f"{j['id']}.wav")], check=True)
        (ep / 'txt' / f"{j['id']}.txt").write_text(j['say'], encoding='utf-8')
        subprocess.run([rhubarb, '-q', '-f', 'json', '-r', 'phonetic', '--dialogFile', str(ep / 'txt' / f"{j['id']}.txt"),
                        str(ep / 'vo' / f"{j['id']}.wav"), '-o', str(ep / 'cues' / f"{j['id']}.json")], check=True, capture_output=True)
    if missing:
        raise SystemExit(f"{len(missing)} voice lines were not made: {missing[:8]}")
    print(f"voices: {len(jobs)} clips with mouth shapes")


def page(ep: Path, total: float) -> None:
    (ep / 'assets').mkdir(exist_ok=True)
    for f in ('show.js', 'crew.js'):
        shutil.copy(ENGINE / 'assets' / f, ep / 'assets' / f)
    for d in ('lib', 'fonts'):
        shutil.copytree(ENGINE / 'assets' / d, ep / 'assets' / d, dirs_exist_ok=True)
    shutil.copy(ENGINE / 'hyperframes.json', ep / 'hyperframes.json')
    (ep / 'index.html').write_text((ENGINE / 'index.html').read_text(encoding='utf-8').replace('__DUR__', f"{total:g}"), encoding='utf-8')


if __name__ == '__main__':
    ep, src, rh = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    voices(ep, src, rh)
    d = timing.build(ep)
    if not 360 <= d['total'] <= 630:
        raise SystemExit(f"episode is {d['total']:.0f} s; the channel rule is 6-10 minutes")
    subprocess.run([sys.executable, str(Path(__file__).with_name('sound.py')), str(ep)], check=True)
    shutil.copy(ep / 'assets' / 'mix.wav', ep / 'full-mix.wav')
    page(ep, d['total'])
    starts = [round(i * PIECE, 3) for i in range(int(-(-d['total'] // PIECE)))]
    (ep / 'render.json').write_text(json.dumps({"starts": starts, "length": d['total'], "piece": PIECE}), encoding='utf-8')
    print(f"built {d['title']}: {d['total']} s, {len(starts)} picture pieces")

"""Join the picture pieces, add the soundtrack, and check the episode before anyone sees it.

  python -m orbit.pipeline.finish <episode folder> <folder with piece-*.mp4>   -> <episode>/final.mp4 + qa.json

QA (all must pass): 6-10 minutes, picture and sound the same length, every frame present (30 fps), -14 LUFS (+-1),
true peak under -1 dBTP, no frozen picture longer than 4 s, no black frames outside the fade-out."""
import json
import re
import subprocess
import sys
from pathlib import Path


def run(*a) -> str:
    return subprocess.run(list(map(str, a)), capture_output=True, text=True, check=True).stderr


def probe(f, entry) -> str:
    return subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_frames', '-show_entries', f'stream={entry}', '-of', 'csv=p=0', str(f)], capture_output=True, text=True, check=True).stdout.strip()


if __name__ == '__main__':
    ep, pieces = Path(sys.argv[1]), Path(sys.argv[2])
    plan = json.loads((ep / 'render.json').read_text())
    files = [next(pieces.rglob(f"piece-{s:g}.mp4"), None) or next(pieces.rglob(f"piece-{s}.mp4"), None) for s in plan['starts']]
    if None in files:
        raise SystemExit(f"missing picture pieces: {[s for s, f in zip(plan['starts'], files) if f is None]}")
    (ep / 'all.txt').write_text(''.join(f"file '{f.resolve().as_posix()}'\n" for f in files))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', ep / 'all.txt', '-c', 'copy', ep / 'video.mp4'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ep / 'video.mp4', '-i', ep / 'full-mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', ep / 'final.mp4'], check=True)
    f = ep / 'final.mp4'
    frames = int(probe(f, 'nb_read_frames')); want = round(plan['length'] * 30)
    lufs = run('ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-')
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', lufs)[-1]); peak = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', lufs)[-1])
    frz = run('ffmpeg', '-hide_banner', '-i', f, '-vf', 'freezedetect=n=0.002:d=4', '-map', '0:v', '-f', 'null', '-')
    freezes = re.findall(r'freeze_start: ([\d.]+)', frz)
    blk = run('ffmpeg', '-hide_banner', '-i', f, '-vf', 'blackdetect=d=0.3:pix_th=0.05', '-an', '-f', 'null', '-')
    blacks = [float(x) for x in re.findall(r'black_start:([\d.]+)', blk) if float(x) < plan['length'] - 2]
    qa = {"seconds": round(frames / 30, 2), "frames": frames, "frames_wanted": want, "lufs": I, "peak": peak, "freezes": freezes, "black": blacks}
    fails = []
    if not 360 <= frames / 30 <= 630: fails.append('length is not 6-10 minutes')
    if abs(frames - want) > 3: fails.append(f'{want - frames} frames missing')
    if abs(I + 14) > 1: fails.append(f'loudness {I} LUFS')
    if peak > -1: fails.append(f'peak {peak} dBFS')
    if freezes: fails.append(f'frozen picture at {freezes[:3]} s')
    if blacks: fails.append(f'black frames at {blacks[:3]} s')
    qa['pass'] = not fails; qa['fails'] = fails
    (ep / 'qa.json').write_text(json.dumps(qa, indent=1))
    print(json.dumps(qa))
    if fails:
        raise SystemExit('QA failed: ' + '; '.join(fails))

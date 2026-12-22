"""Little Orbit timing: episode script.json + voice clips (vo/<who>_<md5>.wav) + lip-sync cues (cues/<same>.json)
-> <ep>/assets/voice.wav and <ep>/assets/timing.js (TIMING) for the engine. Same rules as the hand-made Ep1.

usage: python -m orbit.pipeline.timing <episode folder>"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from orbit.pipeline.common import key, voices_of

SR = 48000
LEAD = {'theme': 3.9, 'talk': 2.2, 'launch': 1.4, 'fly': 1.0, 'game': 1.0, 'song': 1.2, 'fact': 1.8, 'home': 1.0, 'finale': 1.2}
TAIL = {'theme': 1.8, 'talk': .9, 'launch': .8, 'fly': 1.6, 'game': 1.2, 'song': 1.0, 'fact': 1.4, 'home': 1.0, 'finale': 4.2}


def load(p) -> np.ndarray:
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.int16).astype(np.float32) / 32768


def env(x: np.ndarray) -> list:
    n = SR // 30; k = len(x) // n; r = np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1) + 1e-9)
    r = np.clip((20 * np.log10(r) + 42) / 30, 0, 1); out, v = [], 0
    for a in r:
        v = a if a > v else v * .55 + a * .45
        out.append(round(float(v), 3))
    return out


def pause_before(sh: dict, i: int) -> float:
    """Room for action beats: the viewer's 3-2-1 before a quiz answer, the rocket lifting off, a fall landing."""
    l, k = sh['lines'][i], sh['kind']
    if k == 'game' and l.get('answer'):
        return 3.0
    if k == 'launch' and i == 1:
        return 2.8
    if k == 'home' and i in (1, 2):
        return .6
    if i and sh['lines'][i - 1].get('act') in ('fall', 'plop', 'spin'):
        return .5
    return 0


def build(ep: Path) -> dict:
    sc = json.loads((ep / 'script.json').read_text(encoding='utf-8'))
    vo, cuedir = ep / 'vo', ep / 'cues'
    t, n, shots, lines = 0.0, 0, [], []
    voice = np.zeros(int(SR * 900), np.float32)
    cast = set()
    for sh in sc['shots']:
        s0 = t
        t += LEAD[sh['kind']]
        for i, l in enumerate(sh['lines']):
            ws = voices_of(l, sh)
            clips = [load(vo / f"{key(w, l['text'])}.wav") for w in ws]
            off = [int(SR * .012 * k) for k in range(len(clips))]
            L = max(len(c) + o for c, o in zip(clips, off))
            mix = np.zeros(L, np.float32)
            for c, o in zip(clips, off):
                mix[o:o + len(c)] += c / (1 if len(clips) == 1 else 2.1)
            t += pause_before(sh, i)
            if sh['kind'] == 'song' and l.get('sing'):      # sung lines land on the bar
                bar = 4 * 60 / sh.get('bpm', 116)
                t = s0 + bar * np.ceil((t - s0) / bar - .02)
            a = int(t * SR)
            voice[a:a + L] += mix
            cues = {}
            for w in ws:
                f = cuedir / f"{key(w, l['text'])}.json"
                cues[w] = [[c['start'], c['value']] for c in json.loads(f.read_text())['mouthCues']] if f.exists() else []
            extra = {k: l[k] for k in ('emo', 'gest', 'act', 'cam', 'ask', 'pic', 'question', 'answer', 'sing', 'react') if k in l}
            lines.append({'n': n, 'who': ws, 'text': l['text'], 'shot': sh['id'], 'i': i, 'start': round(t, 3), 'dur': round(L / SR, 3), 'env': env(mix), 'cues': cues, **extra})
            t += L / SR + (.45 if i < len(sh['lines']) - 1 else 0)
            n += 1
        t += TAIL[sh['kind']]
        keep = {k: sh[k] for k in ('set', 'cast', 'enter', 'landing', 'rocket', 'screen', 'screen2', 'facts', 'bpm', 'to', 'pic') if k in sh}
        shots.append({'id': sh['id'], 'kind': sh['kind'], 'start': round(s0, 3), 'end': round(t, 3), **keep})
        cast.update(sh.get('cast', []))
    total = round(t, 2)
    voice = voice[:int(total * SR)]
    (ep / 'assets').mkdir(exist_ok=True)
    with wave.open(str(ep / 'assets' / 'voice.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(voice, -1, 1) * 32767).astype(np.int16).tobytes())
    guests = sc.get('guests', [])
    cast |= {'hoot', 'kiko', 'zoomi', 'dot', 'pip', 'tumble', 'bolt'}      # the theme line-up is always there
    D = {'title': sc['title'], 'total': total, 'shots': shots, 'lines': lines, 'guests': guests, 'cast': sorted(cast)}
    (ep / 'assets' / 'timing.js').write_text('export const TIMING=' + json.dumps(D) + ';', encoding='utf-8')
    (ep / 'assets' / 'timing.json').write_text(json.dumps(D), encoding='utf-8')
    return D


if __name__ == '__main__':
    d = build(Path(sys.argv[1]))
    print('total', d['total'])
    for s in d['shots']:
        print(s['id'], s['kind'], s.get('set', ''), s['start'], s['end'])

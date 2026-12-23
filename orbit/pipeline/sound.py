"""Little Orbit soundtrack for ANY episode: an original score written as notes from the episode's scenes (theme hook,
mood beds per scene, a countdown before every quiz answer, the song groove on the beat) played on sampled instruments
with FluidSynth, plus sound effects on every action (jump, fall, point, launch, landing), ducked under the voices.
usage: python -m orbit.pipeline.sound <episode folder>       (FS and SF2 env vars point at fluidsynth and a .sf2)"""
import json, wave, os, subprocess, struct, sys, shutil
import numpy as np
os.chdir(sys.argv[1])
SR = 48000; T = json.load(open('assets/timing.json')); TOT = T['total']; N = int(TOT * SR) + SR; rng = np.random.default_rng(5)
FS = os.environ.get('FS') or shutil.which('fluidsynth') or ''; SF2 = os.environ.get('SF2', '/usr/share/sounds/sf2/FluidR3_GM.sf2')
# ---------------- the score ----------------
EV = []   # (sec, order, bytes)
PROG = {0: 9, 1: 12, 2: 45, 3: 32, 4: 48, 5: 61, 6: 73, 7: 24, 8: 46, 10: 8, 11: 71, 12: 57, 13: 47, 14: 11, 15: 10}   # GM instruments per channel; 9 = drums
NAME = {0: 'glock', 1: 'marimba', 2: 'pizz', 3: 'bass', 4: 'strings', 5: 'brass', 6: 'flute', 7: 'guitar', 8: 'harp', 10: 'celesta', 11: 'clarinet', 12: 'trombone', 13: 'timpani', 14: 'vibes', 15: 'musicbox'}
def note(t, d, ch, p, v=80):
    if t < 0 or t >= TOT: return
    v = int(max(1, min(127, v))); EV.append((t, 1, bytes([0x90 | ch, p, v]))); EV.append((min(TOT, t + d), 0, bytes([0x80 | ch, p, 0])))
def chord(t, d, ch, ps, v=70): [note(t, d, ch, p, v) for p in ps]
CH = {'C': (48, [60, 64, 67]), 'Am': (45, [57, 60, 64]), 'F': (41, [57, 60, 65]), 'G': (43, [55, 59, 62]), 'Dm': (38, [57, 62, 65]), 'E': (40, [56, 59, 64]), 'G7': (43, [53, 59, 62])}
def bars(a, b, bpm, prog):
    B = 60 / bpm; k = 0; t = a
    while t < b - .05: yield t, k, B, CH[prog[k % len(prog)]]; k += 1; t += 4 * B
def lullaby(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 76, ['C', 'Am', 'F', 'G']):
        chord(t0, 4 * B, 4, tri, 38)
        for i, j in enumerate([0, 1, 2, 1, 0, 1, 2, 1]):
            if t0 + i * B / 2 < b: note(t0 + i * B / 2, B * 1.5, 15, tri[j] + 12 + (12 if i == 2 else 0), 62)
        note(t0, 2 * B, 8, r + 12, 55); note(t0 + 2 * B, 2 * B, 8, r + 19, 48)
def worry(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 70, ['Am', 'F', 'Dm', 'E']):
        chord(t0, 4 * B, 4, [x - 12 for x in tri], 44); note(t0, 2 * B, 11, tri[2] + 12, 58); note(t0 + 2 * B, 2 * B, 11, tri[1] + 12, 52)
        for i in range(4): note(t0 + i * B, B * .5, 2, r + 12 + (7 if i % 2 else 0), 55)
MEL = [[72, 76, 79, 76], [74, 71, 74, 79], [72, 76, 72, 69], [69, 72, 77, 72]]
def groove(a, b, energy=1.):
    for t0, k, B, (r, tri) in bars(a, b, 116, ['C', 'G', 'Am', 'F']):
        for i in range(4):
            tb = t0 + i * B
            if tb >= b: break
            note(tb, .1, 9, 36 if i in (0, 2) else 38, 85 * energy if i in (0, 2) else 62 * energy); note(tb, .05, 9, 42, 40); note(tb + B / 2, .05, 9, 42, 32)
            note(tb, B * .9, 3, r + (12 if i == 3 else 0), 80); chord(tb + B / 2, B * .3, 7, tri, 55)
            note(tb, B * 1.6, 0, MEL[k % 4][i], 62); 
            if i % 2: note(tb + B / 2, B * .8, 1, tri[(k + i) % 3] + 12, 40)
def hook(t0, bpm=128, v=1.):   # the Little Orbit theme: 2 bars into the shout
    B = 60 / bpm
    for (b, d, p) in [(0, 1, 76), (1, 1, 79), (2, 1.5, 84), (3.5, .5, 81), (4, 1, 81), (5, 1, 79), (6, 1, 77), (7, 1, 74)]:
        for ch, o, vv in ((0, 12, 70), (5, 0, 92), (6, 0, 60)): note(t0 + b * B, d * B * .95, ch, p + o - (12 if ch == 0 else 0), vv * v)
    for i, (r, tri) in enumerate([CH['C'], CH['F']]):
        for j in range(4): tb = t0 + (i * 4 + j) * B; note(tb, .1, 9, 36 if j % 2 == 0 else 38, 95 * v); note(tb + B / 2, .05, 9, 42, 50 * v); note(tb, B * .9, 3, r, 85 * v); chord(tb + B / 2, B * .3, 7, tri, 60 * v)
    note(t0 + 6 * B, .1, 9, 38, 90 * v); note(t0 + 6.5 * B, .1, 9, 38, 95 * v); note(t0 + 7 * B, .1, 9, 38, 100 * v); note(t0 + 7.5 * B, .1, 9, 38, 110 * v)
    h = t0 + 8 * B; chord(h, 1.6, 5, [60, 64, 67, 72], 112 * v); chord(h, 2.2, 4, [48, 55, 64, 72, 76], 85 * v); note(h, .1, 9, 49, 120 * v); note(h, .1, 9, 36, 120 * v); note(h, 1.5, 13, 36, 110 * v)
    for i, p in enumerate([84, 88, 91, 96]): note(h + .9 + i * .09, .6, 0, p - 12, 80 * v)
    return h
def countdown(a, b):
    n = int((b - a) * 12)
    for i in range(n): note(a + i / 12, .1, 13, 43, 35 + 80 * i / max(1, n))
    for i in range(int((b - a) * 2)): chord(a + i * .5, .5, 4, [55 + i, 62 + i], 50 + 4 * i)
def hit(t): chord(t, 1.6, 5, [60, 64, 67, 72], 115); chord(t, 2.6, 4, [48, 55, 64, 72], 90); note(t, .1, 9, 49, 120); note(t, 1.2, 13, 36, 120)
def galop(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 152, ['C', 'G7', 'C', 'G7']):
        for i in range(4):
            tb = t0 + i * B
            if tb >= b: break
            if i % 2 == 0: note(tb, B * .5, 3, r, 90); note(tb, .1, 9, 36, 80)
            else: chord(tb, B * .4, 5, tri, 70); note(tb, .1, 9, 38, 70)
            for j in range(2): note(tb + j * B / 2, B * .45, 1, [72, 74, 76, 77, 79, 77, 76, 74][(i * 2 + j) % 8] + (0 if k % 2 == 0 else 2), 70)
def adventure(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 100, ['C', 'F', 'G', 'C']):
        chord(t0, 4 * B, 4, tri + [tri[0] + 12], 70); note(t0, B, 13, r, 90); note(t0, 4 * B, 3, r, 70)
        for b2, p in [(0, 79), (1.5, 76), (2, 79), (3, 84)]: note(t0 + b2 * B, B * 1.2, 5, p - 12, 78)
def mystery(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 96, ['Am', 'Dm', 'E', 'Am']):
        for i, iv in enumerate([0, 7, 12, 7]): note(t0 + i * B, B * .4, 2, r + 12 + iv, 66)
        chord(t0, B * 2, 14, [x + 12 for x in tri], 45)
        if k % 2 == 0: [note(t0 + j * B, B * .9, 11, p, 56) for j, p in enumerate([69, 72, 71, 68])]
        note(t0 + 1.5 * B, .05, 9, 76, 55); note(t0 + 3.5 * B, .05, 9, 77, 50)
def bright(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 104, ['C', 'F', 'G', 'C']):
        chord(t0, 4 * B, 4, tri, 48)
        for i in range(4): note(t0 + i * B, B * .4, 2, r + 12 + (7 if i % 2 else 0), 64); note(t0 + i * B, .05, 9, 42, 34); note(t0 + i * B, B * 1.2, 0, [76, 79, 81, 79][i] - 12 + (k % 2) * 2, 58)
def wonder(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 80, ['C', 'F', 'Am', 'G']):
        chord(t0, 4 * B, 4, tri, 40); note(t0, 4 * B, 6, tri[2] + 12, 40)
        for i in range(8): note(t0 + i * B / 2, B, 10, tri[i % 3] + 12 + (12 if i >= 4 else 0), 52)
        note(t0, B * 2, 8, r + 12, 50); note(t0 + 2 * B, B * 2, 8, r + 19, 45)
def sparkle_bed(a, b):
    for t0, k, B, (r, tri) in bars(a, b, 90, ['F', 'C', 'G', 'C']):
        chord(t0, 4 * B, 4, tri, 42)
        for i in range(8): note(t0 + i * B / 2, B, 14, tri[i % 3] + 12 + 12 * (i // 3 % 2), 55)
def gliss(t, up=True, ch=8, n=14):
    ps = [60 + [0, 2, 4, 5, 7, 9, 11][i % 7] + 12 * (i // 7) for i in range(n)]
    for i, p in enumerate(ps if up else ps[::-1]): note(t + i * .045, .6, ch, p, 70)
def tumble_fall(t):    # cartoon tumble: xylophone run down, timpani bump
    for i in range(10): note(t + i * .04, .2, 1, 88 - i * 2, 80)
    note(t + .42, .5, 13, 38, 110)
# ---- arrangement, from the scenes ----
B128 = 60 / 128; MOODS = {'meadow': lullaby, 'forest': mystery, 'moon': wonder, 'ocean': wonder, 'snow': sparkle_bed, 'station': groove}
for s in T['shots']:
    a, b, k, ls = s['start'], s['end'], s['kind'], [l for l in T['lines'] if l['shot'] == s['id']]
    if k == 'theme': hook(ls[0]['start'] - 8 * B128)
    elif k == 'launch':
        bl = ls[0]['start'] + ls[0]['dur'] - .25; countdown(a, bl); hit(bl); gliss(bl + .4); galop(ls[1]['start'] - .3 if len(ls) > 1 else bl, b)
    elif k in ('fly', 'home'): adventure(a, b)
    elif k == 'fact': sparkle_bed(a, b); [note(a + .15 + j * .12, 1.4, 0, m - 12, 80) for j, m in enumerate([79, 84, 88, 91])]
    elif k == 'song':
        groove(a, b, 1.1)
        for l in ls:
            if l.get('sing'): [note(l['start'] + j * 60 / s.get('bpm', 116), 60 / s.get('bpm', 116) * .9, 0, p, 70) for j, p in enumerate([72, 72, 76, 79, 81, 79, 76])]
    elif k == 'game':
        bright(a, b)
        for l in ls:
            if l.get('answer'): q = [x for x in ls if x['i'] < l['i']][-1]; c0 = q['start'] + q['dur']; countdown(c0, l['start']); chord(l['start'], 1.0, 5, [72, 76, 79], 100); note(l['start'], .1, 9, 49, 90)
    elif k == 'finale':
        groove(a, max(a + 1, b - 6)); hook(max(a, b - 6 - 4 * B128))
        chord(b - 2.8, 2.6, 4, [48, 60, 64, 67, 72], 80); chord(b - 2.8, 2.0, 5, [60, 64, 67], 90); note(b - 2.8, .1, 9, 49, 100)
    else:     # talk scenes: the mood follows the place and the feelings in the lines
        sad = sum(l.get('emo') in ('sad', 'worry') for l in ls) > len(ls) / 3
        (worry if sad else MOODS.get(s.get('set'), bright))(a, b)
    for l in ls:
        if l.get('act') == 'fall': tumble_fall(l['start'] + l['dur'] * .6)
        if l.get('act') == 'spin': gliss(l['start'] + l['dur'] * .2, True, 10, 16)
# ---- write MIDI (tempo 120 -> 960 ticks per second) ----
def vlq(n):
    b = [n & 0x7f]
    while n > 127: n >>= 7; b.insert(0, (n & 0x7f) | 0x80)
    return bytes(b)
trk = b''.join(vlq(0) + bytes([0xC0 | ch, p]) for ch, p in PROG.items()) + vlq(0) + bytes([0xB0 | 9, 7, 100]); last = 0
for t, o, msg in sorted(EV, key=lambda e: (e[0], e[1])):
    tk = int(round(t * 960)); trk += vlq(tk - last) + msg; last = tk
trk += vlq(0) + b'\xff\x2f\x00'
open('assets/score.mid', 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, 480) + b'MTrk' + struct.pack('>I', len(trk)) + trk)
def tt(d): return np.arange(int(d * SR)) / SR
def add(buf, x, at, g=1.0):
    a = int(at * SR); b = min(len(buf), a + len(x))
    if b > a and a >= 0: buf[a:b] += x[:b - a] * g
def lp(x, k):
    y = np.empty_like(x); v = 0.
    for i in range(len(x)): v += k * (x[i] - v); y[i] = v
    return y
def noise(d): return rng.standard_normal(int(d * SR))
mus = np.zeros(N)
if os.path.exists(FS) and os.path.exists(SF2):
    subprocess.run([FS, '-ni', '-q', '-g', '0.7', '-r', str(SR), '-F', 'assets/score.wav', SF2, 'assets/score.mid'], check=True, capture_output=True)
    w = wave.open('assets/score.wav'); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, w.getnchannels()).mean(1) / 32768
    mus[:min(N, len(x))] = x[:N] * 2.2; print('score: real instruments (FluidSynth + GeneralUser GS)')
else:    # built-in voices for the same notes
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def voice(ch, p, d, v):
        d = min(d + .25, 4); t = tt(d); f = hz(p); a = v / 127; env = np.minimum(1, t / .005) * np.exp(-t * 3.5)
        if ch == 9: return (np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9) if p == 36 else rng.standard_normal(len(t)) * np.exp(-t * (60 if p == 42 else 25))) * a * .6
        if ch in (4, 5, 6, 11, 12): s = sum(np.sin(2 * np.pi * f * k * t) / k ** (1.2 if ch == 5 else 2.2) for k in range(1, 6)); env = np.minimum(1, t / .06) * np.clip((d - t) / .2, 0, 1); return s * env * a * .35
        if ch in (0, 10, 15, 14): return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * np.exp(-t * 2.2) * a * .45
        return (np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 18)) * env * a * .5
    on = {}
    for t, o, msg in sorted(EV, key=lambda e: (e[0], e[1])):
        ch, p = msg[0] & 15, msg[1]
        if o == 1: on[(ch, p)] = (t, msg[2])
        elif (ch, p) in on: t0, v = on.pop((ch, p)); add(mus, voice(ch, p, t - t0, v), t0)
    mus *= .55; print('score: built-in synth voices (install FluidSynth + GeneralUser GS for real instruments)')
# ---------------- sound effects ----------------
fx = np.zeros(N)
def glk(m, d=1.2): t = tt(d); f = 440 * 2 ** ((m - 69) / 12); return (np.sin(2*np.pi*f*t) + .4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*6)) * np.exp(-t*3)
def sparkle(n=7, base=84, step=.06):
    out = np.zeros(int((n * step + 1.4) * SR))
    for i in range(n): add(out, glk(base + [0, 4, 7, 12, 16, 19, 24, 28][i % 8]), i * step, .5)
    return out
def sweep(d, k0, k1):
    x = noise(d); y = np.empty_like(x); v = 0.; ks = np.linspace(k0, k1, len(x))
    for i in range(len(x)): v += ks[i] * (x[i] - v); y[i] = v
    t = tt(d); return y * np.sin(np.pi * t / d) ** 1.5
def rumble(d): t = tt(d); return (lp(noise(d), .02) * 3 + .4 * np.sin(2*np.pi*48*t)) * np.minimum(1, t / .3) * np.minimum(1, (d - t) / 1.2)
def beep(f, d=.12): t = tt(d); return np.sin(2*np.pi*f*t) * np.minimum(1, t / .005) * np.minimum(1, (d - t) / .02)
def boing(): t = tt(.45); return np.sin(2*np.pi*np.cumsum(220 + 380 * np.exp(-t * 7) * (1 + .3*np.sin(t*60))) / SR) * np.exp(-t * 6)
def pop(): t = tt(.12); return np.sin(2*np.pi*np.cumsum(900 - 600 * t / .12) / SR) * np.exp(-t * 40)
def bonk(): t = tt(.35); return np.sin(2*np.pi*np.cumsum(180 - 90 * t) / SR) * np.exp(-t * 14) + .3 * lp(noise(.35), .1) * np.exp(-t * 30)
def slide(d, f0, f1): t = tt(d); return np.sin(2*np.pi*np.cumsum(f0 * (f1 / f0) ** (t / d)) / SR) * np.sin(np.pi * t / d) * .6
# ---- sound effects on the actions ----
for s in T['shots']:
    a, b, k, ls = s['start'], s['end'], s['kind'], [l for l in T['lines'] if l['shot'] == s['id']]
    if k == 'theme': add(fx, sweep(2.5, .02, .3), a + .1, .45); add(fx, sparkle(10, 79, .05), ls[0]['start'] - .05, .5)
    elif k == 'launch':
        bl = ls[0]['start'] + ls[0]['dur']; add(fx, rumble(bl - a + .5), a, .35); add(fx, rumble(4.5), bl - .45, .9); add(fx, sweep(3, .05, .3), bl, .4)
    elif k in ('fly', 'home'): add(fx, sweep(2.2, .3, .05), a + .2, .4)
    elif k == 'fact': add(fx, sparkle(8, 84, .06), a + .1, .3)
    elif k == 'finale': add(fx, sweep(3.0, .02, .25), a, .35); add(fx, sparkle(8, 88, .08), b - 3.4, .4)
    elif k == 'talk' and s.get('set') == 'station': add(fx, sweep(3.0, .02, .25), a, .4); add(fx, sparkle(8, 84, .06), a + .5, .45)
    if s.get('landing'): add(fx, rumble(2.6), a, .6); add(fx, pop(), a + 2.0, .3)
    for l in ls:
        t0, d, act = l['start'], l['dur'], l.get('act')
        if act in ('jump', 'cheer'): add(fx, boing(), t0 + .05, .25)
        elif act == 'fall': f = t0 + d * .6; add(fx, slide(.5, 900, 300), f, .35); add(fx, bonk(), f + .4, .7)
        elif act == 'plop': add(fx, bonk(), t0 + d * .55, .5)
        elif act == 'point': [add(fx, beep(f), t0 + j * .16, .12) for j, f in enumerate([880, 1320])]
        elif act == 'spin': add(fx, slide(1.0, 400, 1400), t0 + d * .2, .2)
        elif act == 'wave': add(fx, sparkle(4, 91, .06), t0 + .2, .2)
        if l.get('ask'): add(fx, pop(), t0 + .05, .45); add(fx, sparkle(6, 91, .05), t0 + .1, .3)
        if l.get('answer'):
            for j in range(3): add(fx, beep(1320 if j < 2 else 1760, .09), t0 - 3 + j, .12)
            add(fx, sparkle(10, 84, .04), t0, .45)
    if s.get('enter'): add(fx, sparkle(6, 88, .06), a + 1.0, .3)
# ---------------- mix, ducked under the voices ----------------
w = wave.open('assets/voice.wav'); v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768; vv = np.zeros(N); vv[:len(v)] = v
e = np.convolve(np.abs(vv), np.ones(SR // 50) / (SR // 50), 'same'); act = np.clip(e / .02, 0, 1); duck = lp(np.repeat(act[::240], 240)[:N], .02)
L = vv + mus * .34 * (1 - .55 * np.clip(duck, 0, 1)) + fx * .5
L = L[:int(TOT * SR)]; stereo = np.stack([L, L], 1); stereo = stereo / np.abs(stereo).max() * .9
with wave.open('assets/mix_raw.wav', 'wb') as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((stereo * 32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'assets/mix_raw.wav', '-af', 'loudnorm=I=-15:TP=-2:LRA=9,alimiter=limit=0.89:level=false', '-ar', str(SR), 'assets/mix.wav'], check=True)
print('mix ok', round(TOT, 2), 'notes', len(EV) // 2)

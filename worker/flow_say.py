"""Smoother ways to say a scene in our own invented voices. Runs in the Qwen environment.

  python flow_say.py <folder>   folder/jobs.json -> folder/take/NN.wav and folder/acted/NN.wav + report.json

take  = each character records all their lines in one go, then the recording is cut into lines: connected intonation.
acted = each line is performed from the voice's description plus the script's acting note; of several takes the one that
        sounds most like that character's reference voice and says the right words is kept.
"""
import difflib, gc, json, re, sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

import qwen_say as q

NATURAL = ("Speak like a real person in the middle of a conversation, not like someone reading aloud: words run together, "
           "natural rhythm, small changes of speed and pitch, relaxed and unpolished.")
TAKES = 3


def words(w, sr):
    q.heard(w[:sr], sr)      # loads the listener
    x = np.interp(np.arange(int(len(w) * 16000 / sr)) * sr / 16000, np.arange(len(w)), w).astype("float32")
    return [(v.word, v.start, v.end) for s in q._asr.transcribe(x, language="en", beam_size=3, word_timestamps=True)[0] for v in s.words]


def cut(w, sr, says):
    """Where each line starts and ends inside one long recording, or None if it can't be told."""
    ws = words(w, sr)
    said, line = "", []
    for i, s in enumerate(says):
        a = q.letters(s)
        said, line = said + a, line + [i] * len(a)
    got, owner = "", []
    for k, (t, _, _) in enumerate(ws):
        a = q.letters(t)
        got, owner = got + a, owner + [k] * len(a)
    m = difflib.SequenceMatcher(None, said, got, autojunk=False)
    if m.ratio() < .85:
        return None
    vote = {}
    for b in m.get_matching_blocks():
        for j in range(b.size):
            c = vote.setdefault(owner[b.b + j], {})
            c[line[b.a + j]] = c.get(line[b.a + j], 0) + 1
    spans = {}
    for k, c in vote.items():
        spans.setdefault(max(c, key=c.get), []).append(k)
    if sorted(spans) != list(range(len(says))):
        return None
    edges, hop = [0], int(.01 * sr)
    for i in range(1, len(says)):
        lo, hi = ws[max(spans[i - 1])][2] - .12, ws[min(spans[i])][1] + .12
        a, b = int(max(0, lo) * sr), int(max(lo + .08, hi) * sr)
        lv = [float(np.abs(w[k:k + hop * 4]).mean()) for k in range(a, max(a + hop, b - hop * 4), hop)]
        edges.append(a + int(np.argmin(lv)) * hop + hop * 2)      # the quietest moment between the two lines
    edges.append(len(w))
    return [w[a:b] for a, b in zip(edges, edges[1:])] if edges == sorted(edges) else None


def flow(w, sr):
    """Numbers for how lively a line is: pitch movement in semitones, and words are judged elsewhere."""
    n, hop, f = int(.04 * sr), int(.01 * sr), []
    for a in range(0, len(w) - n, hop):
        x = w[a:a + n] - w[a:a + n].mean()
        if np.abs(x).mean() < .012:
            continue
        c = np.correlate(x, x, "full")[n - 1:]
        lo, hi = int(sr / 400), int(sr / 70)
        k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > .5 * c[0]:
            f.append(12 * np.log2(sr / k / 100))
    return round(float(np.percentile(f, 90) - np.percentile(f, 10)), 1) if len(f) > 8 else 0.0


def groups(jobs, most=45):
    by = {}
    for j in jobs:
        g = by.setdefault(j["voice"], [[]])
        if g[-1] and sum(len(x["say"].split()) for x in g[-1]) + len(j["say"].split()) > most:
            g.append([])
        g[-1].append(j)
    return [g for v in by.values() for g in v]


def main(folder):
    d = Path(folder)
    jobs = json.loads((d / "jobs.json").read_text(encoding="utf-8"))
    for k in ("take", "acted", "raw"):
        (d / k).mkdir(exist_ok=True)
    rep = {j["id"]: {"say": j["say"], "voice": j["voice"], "how": j["how"]} for j in jobs}

    m, sr, seen = q.load("Qwen3-TTS-12Hz-1.7B-VoiceDesign"), 24000, {}
    for j in jobs:
        n = len(j["say"].split())
        for t in range(TAKES):
            torch.manual_seed(77 + 1000 * t + sum(map(ord, j["say"])))
            ins = f"{q.CAST[j['voice']]['voice']} How this line is said: {j['how'] or 'natural'}. {NATURAL}"
            w, sr = m.generate_voice_design(text=j["say"], language="English", instruct=ins, max_new_tokens=int(12.5 * (3 + n * .9)))
            w = np.asarray(w[0], dtype="float32")
            e = q.miss(j["say"], q.heard(w, sr)) + (.5 if len(w) / sr > 2.5 + n * .8 else 0)
            seen[j["id"], t] = (w, e)
    del m
    gc.collect()

    m = q.load("Qwen3-TTS-12Hz-1.7B-Base")

    def print_of(x, rate):
        x = np.asarray(x, dtype="float32")
        x = x.mean(axis=1) if x.ndim > 1 else x
        if rate != 24000:
            x = np.interp(np.arange(int(len(x) * 24000 / rate)) * rate / 24000, np.arange(len(x)), x).astype("float32")
        v = m.model.extract_speaker_embedding(audio=x, sr=24000).float().flatten().cpu().numpy()
        return v / np.linalg.norm(v)
    ref = {v: print_of(*sf.read(str(q.VOICES / f"{v}.wav"))) for v in {j["voice"] for j in jobs}}
    like = lambda w, v: round(float(print_of(w, sr) @ ref[v]), 3)
    for j in jobs:
        row = [(like(seen[j["id"], t][0], j["voice"]), seen[j["id"], t][1], t) for t in range(TAKES)]
        good = [r for r in row if r[1] <= (.12 if len(j["say"].split()) > 3 else .25)] or [min(row, key=lambda r: r[1])]
        s, e, t = max(good)
        sf.write(str(d / "acted" / f"{j['id']}.wav"), seen[j["id"], t][0], sr)
        rep[j["id"]]["acted"] = {"off": round(e, 2), "same_person": s, "pitch_move": flow(seen[j["id"], t][0], sr), "all": [r[0] for r in row]}

    prompts = {v: m.create_voice_clone_prompt(ref_audio=str(q.VOICES / f"{v}.wav"), ref_text=q.CAST[v]["text"], x_vector_only_mode=False) for v in ref}
    for g in groups(jobs):
        v, says, parts = g[0]["voice"], [j["say"] for j in g], None
        text = " ".join(x if re.search(r"[.!?]$", x) else x + "." for x in says)
        for t in range(4):
            torch.manual_seed(500 + t)
            w, sr = m.generate_voice_clone(text=text, language="English", voice_clone_prompt=prompts[v], max_new_tokens=int(12.5 * (4 + len(text.split()) * .9)))
            w = np.asarray(w[0], dtype="float32")
            parts = [w] if len(g) == 1 else cut(w, sr, says)
            off = [q.miss(s, q.heard(p, sr)) for s, p in zip(says, parts)] if parts else []
            print("one take", v, t, "cut" if parts else "could not be cut", [round(x, 2) for x in off], flush=True)
            if parts and max(off) <= .2:
                break
        if not parts:
            raise SystemExit(f"no usable recording for {v}")
        for j, p, e in zip(g, parts, off):
            sf.write(str(d / "take" / f"{j['id']}.wav"), p, sr)
            rep[j["id"]]["take"] = {"off": round(e, 2), "same_person": like(p, v) if len(p) > sr * .4 else None, "pitch_move": flow(p, sr)}
    for j in jobs:      # today's way, for the same numbers
        f = d / "today" / f"{j['id']}.wav"
        if f.exists():
            w, r = sf.read(str(f), dtype="float32")
            rep[j["id"]]["today"] = {"same_person": like(w, j["voice"]), "pitch_move": flow(w, r)}
    (d / "report.json").write_text(json.dumps(list(rep.values()), indent=1), encoding="utf-8")


def episode(folder):
    """One video: folder/jobs.json -> folder/NN.wav + heard.json. Every line is acted; the take most like the character is kept."""
    d = Path(folder)
    jobs = json.loads((d / "jobs.json").read_text(encoding="utf-8"))
    m, sr, seen = q.load("Qwen3-TTS-12Hz-1.7B-VoiceDesign"), 24000, {}
    ok = lambda j, e: e <= (.12 if len(j["say"].split()) > 3 else .25)
    for j in jobs:
        n, takes = len(j["say"].split()), []
        for t in range(5):
            torch.manual_seed(77 + 1000 * t + sum(map(ord, j["say"])))
            ins = f"{q.CAST[j['voice']]['voice']} How this line is said: {j['how'] or 'natural'}. {NATURAL}"
            w, sr = m.generate_voice_design(text=j["say"], language="English", instruct=ins, max_new_tokens=int(12.5 * (3 + n * .9)))
            w = np.asarray(w[0], dtype="float32")
            got = q.heard(w, sr)
            takes.append((w, q.miss(j["say"], got) + (.5 if len(w) / sr > 2.5 + n * .8 else 0), got))
            if t >= 2 and any(ok(j, x[1]) for x in takes):
                break
        seen[j["id"]] = takes
    del m
    gc.collect()
    m = q.load("Qwen3-TTS-12Hz-1.7B-Base")

    def print_of(x):
        v = m.model.extract_speaker_embedding(audio=np.asarray(x, dtype="float32"), sr=24000).float().flatten().cpu().numpy()
        return v / np.linalg.norm(v)
    ref = {v: print_of(sf.read(str(q.VOICES / f"{v}.wav"))[0]) for v in {j["voice"] for j in jobs}}
    report = []
    for j in jobs:
        takes = seen[j["id"]]
        like = [float(print_of(x[0]) @ ref[j["voice"]]) for x in takes]
        good = [k for k, x in enumerate(takes) if ok(j, x[1])] or [min(range(len(takes)), key=lambda k: takes[k][1])]
        k = max(good, key=lambda k: like[k])
        if takes[k][1] > .45:
            raise SystemExit(f"line {j['id']} could not be said clearly: {j['say']} / {takes[k][2]}")
        sf.write(str(d / f"{j['id']}.wav"), takes[k][0], sr)
        report.append({"id": j["id"], "said": j["say"], "heard": takes[k][2], "off": round(takes[k][1], 2), "same_person": round(like[k], 3), "pitch_move": flow(takes[k][0], sr)})
    (d / "heard.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    episode(sys.argv[2]) if sys.argv[1] == "episode" else main(sys.argv[1])

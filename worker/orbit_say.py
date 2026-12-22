"""Little Orbit voices on free GitHub machines (Qwen3-TTS). Every line is ACTED from the character's description plus
the script's acting note; of the takes whose words come out right, the one most like the character's reference voice wins.
  python orbit_say.py refs <out>                      design one reference voice per orbit_* character (best of 3)
  python orbit_say.py lines <shard> <shards> <out>    say ci/orbit/jobs.json lines i % shards == shard
"""
import gc, json, os, sys
from pathlib import Path
import numpy as np, soundfile as sf, torch
sys.path.insert(0, str(Path(__file__).parent))
import qwen_say as q
from flow_say import NATURAL
ROOT = Path(__file__).resolve().parent.parent
JOBS = Path(os.environ.get('ORBIT_JOBS') or ROOT / 'ci' / 'orbit' / 'jobs.json')
if os.environ.get('ORBIT_GUESTS'):       # an automatic episode's guest characters: voices designed from their description
    q.CAST.update(json.loads(Path(os.environ['ORBIT_GUESTS']).read_text(encoding='utf-8')))


def refs(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    m = q.load("Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for k in [k for k in q.CAST if k.startswith("orbit_") and not (q.VOICES / f"{k}.wav").exists()]:     # approved voices are kept forever
        best = None
        for take in range(3):
            torch.manual_seed(11 + take)
            w, sr = m.generate_voice_design(text=q.CAST[k]["text"], language="English", instruct=q.CAST[k]["voice"])
            w = np.asarray(w[0], dtype="float32"); got = q.heard(w, sr); e = q.miss(q.CAST[k]["text"], got)
            sf.write(str(out / f"{k}-{take}.wav"), w, sr); print(k, take, round(e, 2), got, flush=True)
            if best is None or e < best[0]: best = (e, w, sr)
        sf.write(str(out / f"{k}.wav"), best[1], best[2])


def lines(shard, shards, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    jobs = [j for i, j in enumerate(json.loads(JOBS.read_text(encoding="utf-8"))) if i % shards == shard]
    ok = lambda j, e: e <= (.12 if len(j["say"].split()) > 3 else .25)
    m, seen = q.load("Qwen3-TTS-12Hz-1.7B-VoiceDesign"), {}
    for j in jobs:
        n, takes = len(j["say"].split()), []
        for t in range(4):
            torch.manual_seed(77 + 1000 * t + sum(map(ord, j["say"])))
            ins = f"{q.CAST[j['voice']]['voice']} How this line is said: {j['how']}. {NATURAL}"
            w, sr = m.generate_voice_design(text=j["say"], language="English", instruct=ins, max_new_tokens=int(12.5 * (3 + n * .9)))
            w = np.asarray(w[0], dtype="float32"); got = q.heard(w, sr)
            takes.append((w, q.miss(j["say"], got) + (.5 if len(w) / sr > 2.5 + n * .8 else 0), got))
            if t >= 1 and sum(ok(j, x[1]) for x in takes) >= 2: break       # two clean takes: choose the more in-character
        seen[j["id"]] = takes; print(j["id"], [round(x[1], 2) for x in takes], flush=True)
    del m; gc.collect()
    m = q.load("Qwen3-TTS-12Hz-1.7B-Base")
    def pr(x):
        v = m.model.extract_speaker_embedding(audio=np.asarray(x, dtype="float32"), sr=24000).float().flatten().cpu().numpy()
        return v / np.linalg.norm(v)
    ref = {v: pr(sf.read(str(q.VOICES / f"{v}.wav"))[0]) for v in {j["voice"] for j in jobs}}
    rep = []
    for j in jobs:
        tk = seen[j["id"]]; like = [float(pr(x[0]) @ ref[j["voice"]]) for x in tk]
        good = [k for k, x in enumerate(tk) if ok(j, x[1])] or [min(range(len(tk)), key=lambda k: tk[k][1])]
        k = max(good, key=lambda k: like[k])
        sf.write(str(out / f"{j['id']}.wav"), tk[k][0], 24000)
        rep.append({"id": j["id"], "said": j["say"], "heard": tk[k][2], "off": round(tk[k][1], 2), "same_person": round(like[k], 3)})
    (out / f"heard-{shard}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    refs(sys.argv[2]) if sys.argv[1] == "refs" else lines(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])

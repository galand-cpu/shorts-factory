"""Says a story's lines with Qwen3-TTS in our own invented voices (brand/voices). Runs in its own environment.

  python qwen_say.py <folder>          folder/jobs.json -> folder/NN.wav, each checked by listening back
  python qwen_say.py design <folder>   make new reference voices from brand/voices/cast.json that don't exist yet
"""
import gc, json, os, re, sys, time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

VOICES = Path(__file__).resolve().parent.parent / "brand" / "voices"
CAST = json.loads((VOICES / "cast.json").read_text(encoding="utf-8"))
torch.set_num_threads(os.cpu_count() or 4)


def load(name):
    return Qwen3TTSModel.from_pretrained("Qwen/" + name, device_map="cpu", dtype=torch.float32)


_asr = None


def heard(w, sr):
    global _asr
    if _asr is None:
        from faster_whisper import WhisperModel
        _asr = WhisperModel("small.en", device="cpu", compute_type="int8")
    x = np.interp(np.arange(int(len(w) * 16000 / sr)) * sr / 16000, np.arange(len(w)), w).astype("float32")
    return " ".join(s.text.strip() for s in _asr.transcribe(x, language="en", beam_size=3)[0])


def letters(s):      # numbers, spelling and spaces are written differently by the listener, so compare sounds loosely
    from num2words import num2words
    s = re.sub(r"\$\s?0?\.(\d\d)", r"\1 cents", s)
    s = re.sub(r"\$([1-9][\d,]*)\.(\d\d)\b", lambda m: f"{m[1]} dollars" + (f" and {int(m[2])} cents" if int(m[2]) else ""), s)
    s = re.sub(r"\$([\d,.]*\d)", r"\1 dollars", s).replace("%", " percent").replace("°C", " degrees").replace("°", " degrees")
    s = re.sub(r"(?<![\d,.])(?:19|20)\d\d(?![\d,]*\d| dollars| percent| degrees)", lambda m: num2words(int(m[0]), to="year"), s)      # years are said as years
    s = re.sub(r"\d[\d,]*(?:\.\d+)?", lambda m: num2words(float(m[0].replace(",", "")) if "." in m[0] else int(m[0].replace(",", ""))), s)
    return re.sub(r"[^a-z]", "", s.lower().replace(" and ", " "))


def miss(want, got):
    a, b = letters(want), letters(got)
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1] / max(1, len(a))


def say(folder):
    d = Path(folder)
    jobs = json.loads((d / "jobs.json").read_text(encoding="utf-8"))
    m, prompts, report = load("Qwen3-TTS-12Hz-1.7B-Base"), {}, []
    for j in jobs:
        v = j["voice"]
        if v not in prompts:
            prompts[v] = m.create_voice_clone_prompt(ref_audio=str(VOICES / f"{v}.wav"), ref_text=CAST[v]["text"], x_vector_only_mode=False)
        best, n = None, len(j["say"].split())
        for attempt in range(4 if n > 3 else 8):      # very short lines are the hardest to say clearly
            torch.manual_seed(1000 * attempt + sum(map(ord, j["say"])))
            t = time.time()
            w, sr = m.generate_voice_clone(text=j["say"], language="English", voice_clone_prompt=prompts[v], max_new_tokens=int(12.5 * (3 + n * .9)))
            w = np.asarray(w[0], dtype="float32")
            got = heard(w, sr)
            sec = len(w) / sr
            e = miss(j["say"], got) + (.5 if sec > 2.5 + n * .75 else 0)      # a rambling take counts as a miss
            print(f"{j['id']} {v} {sec:.1f}s in {time.time() - t:.0f}s, off by {e:.2f}: {got}", flush=True)
            if best is None or e < best[0]:
                best = (e, w, sr, got)
            if e <= (.12 if n > 3 else .25):
                break
        if best[0] > .45:
            raise SystemExit(f"line {j['id']} could not be said clearly: {j['say']} / {best[3]}")
        sf.write(str(d / f"{j['id']}.wav"), best[1], best[2])
        report.append({"id": j["id"], "said": j["say"], "heard": best[3], "off": round(best[0], 2)})
    (d / "heard.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


def design(folder):
    out, todo = Path(folder), [k for k in CAST if not (VOICES / f"{k}.wav").exists()]
    out.mkdir(parents=True, exist_ok=True)
    m = load("Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for k in todo:
        for take in range(2):
            torch.manual_seed(11 + take)
            w, sr = m.generate_voice_design(text=CAST[k]["text"], language="English", instruct=CAST[k]["voice"])
            w = np.asarray(w[0], dtype="float32")
            sf.write(str(out / f"{k}-{take}.wav"), w, sr)
            print(k, take, round(len(w) / sr, 1), "s:", heard(w, sr), flush=True)
    del m
    gc.collect()


if __name__ == "__main__":
    design(sys.argv[2]) if sys.argv[1] == "design" else say(sys.argv[1])

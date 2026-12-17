"""One-off voice test on a GitHub runner: can Qwen3-TTS act our characters on a free CPU machine, and how fast?

Every voice is invented from a written description (VoiceDesign); no real person is cloned.
Results go to output/voicelab-*/preview.mp4 (audio only, lossless) which the test task uploads.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
CAST = {
    "cpf_narrator": ["Male, mid forties, North American accent. Low, warm, confident documentary narrator. Measured pace, dry authority, close to the microphone.",
                     "Every shipment tells two stories. The one on the invoice, and the one in the box."],
    "cpf_buyer": ["Female, late thirties, North American accent. Calm, sharp, precise professional buyer. Controlled, slightly skeptical, never raises her voice.",
                  "I read the whole contract last night. So let's start with page nine, shall we?"],
    "cpf_rep": ["Male, early fifties, North American accent. Smooth, fast-talking salesman, overly friendly, a little too confident.",
                "My friend, for you? Best price in the country. You will not find better, trust me."],
    "cpf_plant": ["Male, late fifties, North American accent. Gruff, tired factory plant manager with a gravelly voice. Blunt and direct.",
                  "Line four is down again. That's the third time this week, and I want to know why."],
    "ntm_narrator": ["Female, early thirties, North American accent. Intimate, curious storyteller with a low, soft voice. Wry, a hint of suspense, natural pauses.",
                     "You have done this before. You just never noticed the moment it happened."],
    "ntm_him": ["Male, late twenties, North American accent. Ordinary, likeable guy. Conversational, slightly anxious, expressive.",
                "Okay, so, I might have said something stupid. Like, really stupid."],
    "ntm_her": ["Female, late twenties, North American accent. Bright, quick, expressive, natural conversational tone.",
                "Wait, hold on. You actually told her that? To her face?"],
    "ntm_elder": ["Male, around seventy, North American accent. Gentle, slow, amused grandfatherly voice with a slight rasp.",
                  "I was exactly like you once. It took me forty years to see it."],
}
# the same scene lines for every method, so they can be compared
SCENE = [("cpf_rep", "Fifty eight cents. Nobody beats that."), ("cpf_buyer", "Delivered?"), ("cpf_rep", "Well... it's F O B."),
         ("cpf_buyer", "And your melt flow. Tested at what temperature and load?"), ("cpf_rep", "Let me call you back."),
         ("ntm_narrator", "He typed three words, and then he stared at the screen for eleven minutes."),
         ("ntm_him", "She's mad at me. She's definitely mad at me."), ("ntm_her", "I was in the shower."),
         ("ntm_narrator", "Your brain hates a blank. So it fills it in, and it always picks the worst ending.")]
ACT = [("Ryan", "Fifty eight cents. Nobody beats that.", "Smug, fast, confident salesman."), ("Ryan", "Well... it's F O B.", "Hesitant and caught out, voice dropping."),
       ("Aiden", "She's mad at me. She's definitely mad at me.", "Anxious, spiralling, talking to himself."), ("Serena", "I was in the shower.", "Flat, amused, deadpan.")]


def lab():
    import numpy as np, soundfile as sf, torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(os.cpu_count() or 4)
    torch.manual_seed(7)
    rep = {"cpus": os.cpu_count(), "lines": []}

    def load(name):
        t = time.time()
        m = Qwen3TTSModel.from_pretrained("Qwen/" + name, device_map="cpu", dtype=torch.float32)
        rep[name] = {"load_s": round(time.time() - t)}
        print(name, "loaded in", rep[name]["load_s"], "s", flush=True)
        return m

    def keep(kind, n, who, text, fn):
        t = time.time()
        w, sr = fn()
        w = np.asarray(w[0], dtype="float32")
        d = OUT / "lab" / kind
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{n:02d}-{who}.wav"
        sf.write(str(f), w, sr)
        row = {"kind": kind, "n": n, "who": who, "text": text, "audio_s": round(len(w) / sr, 2), "took_s": round(time.time() - t, 1), "file": str(f.relative_to(OUT))}
        rep["lines"].append(row)
        print(row, flush=True)
        (OUT / "lab" / "report.json").write_text(json.dumps(rep, indent=1))

    m = load("Qwen3-TTS-12Hz-1.7B-VoiceDesign")
    for n, (who, (desc, text)) in enumerate(CAST.items()):
        keep("cast", n, who, text, lambda: m.generate_voice_design(text=text, language="English", instruct=desc))
    del m
    import gc; gc.collect()
    for size in ("0.6B", "1.7B"):
        m = load(f"Qwen3-TTS-12Hz-{size}-Base")
        prompts = {}
        for n, (who, text) in enumerate(SCENE):
            if who not in prompts:
                ref = next((OUT / "lab" / "cast").glob(f"*-{who}.wav"))
                prompts[who] = m.create_voice_clone_prompt(ref_audio=str(ref), ref_text=CAST[who][1], x_vector_only_mode=False)
            keep("scene-" + size, n, who, text, lambda: m.generate_voice_clone(text=text, language="English", voice_clone_prompt=prompts[who]))
        del m, prompts
        gc.collect()
    m = load("Qwen3-TTS-12Hz-1.7B-CustomVoice")
    for n, (who, text, how) in enumerate(ACT):
        keep("acted", n, who, text, lambda: m.generate_custom_voice(text=text, language="English", speaker=who, instruct=how))
    del m
    gc.collect()
    from faster_whisper import WhisperModel        # does a listener understand every word?
    asr = WhisperModel("small.en", device="cpu", compute_type="int8")
    for r in rep["lines"]:
        r["heard"] = " ".join(s.text.strip() for s in asr.transcribe(str(OUT / r["file"]))[0])
        print(r["kind"], r["who"], "|", r["text"], "|", r["heard"], flush=True)
    (OUT / "lab" / "report.json").write_text(json.dumps(rep, indent=1))


def main():
    shutil.rmtree(ROOT / "config" / "secrets", ignore_errors=True)      # the test needs no logins
    env = {k: v for k, v in os.environ.items() if not any(x in k for x in ("TOKEN", "GATEWAY", "SECRET"))}
    venv = Path.home() / "qwen-venv"
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    py = str(venv / "bin" / "python")
    subprocess.run([py, "-m", "pip", "install", "-q", "torch", "torchaudio", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True, env=env)
    subprocess.run([py, "-m", "pip", "install", "-q", "qwen-tts==0.1.1", "faster-whisper"], check=True, env=env)
    subprocess.run("sudo apt-get install -y -qq sox > /dev/null", shell=True, env=env)
    r = subprocess.run([py, str(Path(__file__).resolve()), "lab"], env=env)
    files = sorted((OUT / "lab").glob("*/*.wav"))
    for f in files:
        d = OUT / f"voicelab-{f.parent.name}-{f.stem}"
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-c:a", "alac", str(d / "preview.mp4")], check=True)
    return r.returncode


if __name__ == "__main__":
    if sys.argv[1:] == ["lab"]:
        lab()

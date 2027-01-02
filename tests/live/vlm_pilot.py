"""One-off pilot (branch only, GitHub runner, CPU, $0): real visual understanding of LICENSED videos with open models.
  vision: Qwen2.5-VL-7B-Instruct (Apache-2.0) via llama.cpp, shot by shot (frames in time order + the previous shot's
          last frame, so it can judge movement, camera and the transition)
  audio:  faster-whisper small (MIT) for the words and timing; CLAP (laion/larger_clap_music_and_speech, Apache-2.0)
          zero-shot labels for music, sound effects and the voice's delivery - labelled as estimates
  whole:  the same Qwen model, text only, turns shots + words + sound into hook / story / editing / techniques
Licence re-checked with worker.learning.ccsources before download; media deleted after analysis; frames kept small
for review with attribution. No YouTube, no downloads from anywhere but Wikimedia Commons."""
import base64, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from worker.learning import ccsources as C  # noqa: E402

OUT, WORK = ROOT / "pilot-out", ROOT / "pilot-work"
OUT.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True)
SECONDS, MAX_SHOTS, SERVER = 120, 14, "http://127.0.0.1:8080"
VIDEOS = [  # (channel, Commons file, search category it was found under)
    ("ntm", "6 Phrases Manipulators Say To Make You Feel Crazy.webm", "manipulation tactics"),
    ("cpf", "Plastic Injection Molding.webm", "injection molding process"),
    ("acorn", "The Parrot - Toyor Baby English.webm", "cartoon animals"),
]
NP = lambda o: o.item() if hasattr(o, "item") else str(o)      # numpy numbers -> plain JSON
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)


def ask(content, n=500):
    body = {"messages": [{"role": "user", "content": content}], "temperature": .2, "max_tokens": n}
    r = urllib.request.Request(SERVER + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(r, timeout=1800) as x:
        d = json.load(x)
    return d["choices"][0]["message"]["content"], round(time.time() - t, 1)


def img(p):
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()}}


def as_json(t):
    m = re.search(r"\{.*\}", t, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def shots(clip, dur):
    r = sh("ffmpeg", "-hide_banner", "-i", clip, "-vf", "select='gt(scene,0.32)',showinfo", "-f", "null", "-")
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    b = [0.0]
    for c in cuts:
        if c - b[-1] >= 1.0:
            b.append(c)
    b.append(dur)
    out = []
    for s, e in zip(b, b[1:]):      # long holds are looked at every ~8 s
        k = max(1, round((e - s) / 8))
        out += [(s + (e - s) * i / k, s + (e - s) * (i + 1) / k, i == 0) for i in range(k)]
    if len(out) > MAX_SHOTS:        # keep the opening (the hook) dense, sample the rest evenly
        head = [x for x in out if x[0] < 15]
        rest = [x for x in out if x[0] >= 15]
        step = max(1, len(rest) // max(1, MAX_SHOTS - len(head)))
        out = (head + rest[::step])[:MAX_SHOTS]
    return out, len(cuts)


def frame(clip, t, p):
    sh("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", clip, "-frames:v", "1", "-vf", "scale=448:-2", "-q:v", "4", p)
    return p if p.exists() else None


SHOT_Q = """These images are from ONE video. Image 1 is the LAST frame of the previous shot. Images 2-4 are the start, middle and
end of the current shot ({a:.1f}-{b:.1f} s), in time order. Look carefully and answer ONLY with JSON:
{{"what_happens": "one or two sentences: who/what is on screen and what changes from image 2 to image 4",
 "style": "e.g. 2D flat vector animation, whiteboard drawing, 3D CGI, stop motion, live-action footage, screen recording, motion graphics",
 "characters_and_movement": "who moves and how (walks, gestures, bounces, lip sync, nothing moves)",
 "camera": "shot size (close-up/medium/wide) and movement (static, pan, tilt, zoom in, zoom out, tracking, handheld) judged from 2->4",
 "on_screen_text": "text visible, or none",
 "colour_and_light": "palette and lighting in a few words",
 "transition_in": "how image 1 becomes image 2: hard cut, fade, dissolve, wipe, zoom/whip transition, match cut, or continuous (same shot)",
 "why_it_holds_attention": "one short reason, or 'nothing notable'"}}
If unsure, say so. Do not invent details you cannot see."""

WHOLE_Q = """You are studying a successful {kind} video (licence {lic}, by {creator}) to learn TECHNIQUES for our own channel "{chan}".
Never copy its script, characters or artwork - describe general techniques only. Evidence (measured or seen, first {secs} s):
SHOTS (time, what the vision model saw): {shots}
WORDS (transcript with timing): {words}
NARRATION (measured): {narr}
SOUND (CLAP zero-shot estimates per 5 s window): {sound}
STRICT RULES: every statement must point to its evidence in brackets, e.g. [shot 0-8 s], [WORDS 3.2 s], [NARRATION], [SOUND 10 s].
If the evidence does not show something (for example SOUND is empty), write "not measured" - never guess. Keep each field under 60 words.
Answer ONLY with JSON: {{"hook": "what happens in the first 3 s and why it works", "storytelling": "structure, in order",
"animation_style": "...", "character_movement": "...", "camera_language": "...", "editing_and_transitions": "rhythm and transition types",
"narration_and_delivery": "tone, pace, emotion", "music_and_sfx": "how music and effects are used", "techniques_to_borrow": ["5 concrete,
general techniques our channel could use without copying"], "uncertain": ["what the evidence cannot show"]}}"""


def audio(clip):
    wav = WORK / "a.wav"
    sh("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", clip, "-ac", "1", "-ar", "48000", wav)
    w16 = WORK / "a16.wav"      # Whisper gets a 16 kHz array: its own file loader breaks with the runner's PyAV version
    sh("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", clip, "-ac", "1", "-ar", "16000", w16)
    import soundfile as _sf
    from faster_whisper import WhisperModel
    a16, _ = _sf.read(str(w16), dtype="float32")
    w16.unlink(missing_ok=True)
    segs, info = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a16, word_timestamps=True, vad_filter=True)
    words = [w for s in segs for w in (s.words or [])]
    gaps = [b.start - a.end for a, b in zip(words, words[1:])]
    speech = sum(w.end - w.start for w in words)
    narr = {"language": info.language, "words": len(words), "first_word_s": round(words[0].start, 2) if words else None,
            "words_per_minute": round(len(words) / max(1e-6, (words[-1].end - words[0].start)) * 60) if len(words) > 1 else None,
            "pauses_0_3s_plus": sum(g >= .3 for g in gaps), "speech_share": round(speech / SECONDS, 2)}
    text = " ".join(f"[{w.start:.1f}]{w.word.strip()}" if i % 8 == 0 else w.word.strip() for i, w in enumerate(words))
    import numpy as np, soundfile as sf, torch
    from transformers import ClapModel, ClapProcessor
    y, sr = sf.read(str(wav), dtype="float32")
    m, p = ClapModel.from_pretrained("laion/larger_clap_music_and_speech"), ClapProcessor.from_pretrained("laion/larger_clap_music_and_speech")
    groups = {"music": ["upbeat cheerful music", "calm gentle music", "tense dramatic music", "children's song with singing", "piano music", "electronic beat", "no music"],
              "effects": ["cartoon sound effects", "whoosh transition sound", "pop and click sound effects", "machine and factory noise", "no sound effects"],
              "voice": ["excited energetic voice", "calm warm narration", "serious explanatory voice", "friendly voice talking to a child", "singing voice", "no voice"]}
    out = []
    for t0 in range(0, min(SECONDS, int(len(y) / sr)) - 1, 5):
        seg = y[t0 * sr:(t0 + 5) * sr]
        row = {"t": t0}
        for g, labels in groups.items():
            with torch.no_grad():
                pr = m(**p(text=labels, audio=[seg], sampling_rate=48000, return_tensors="pt", padding=True)).logits_per_audio.softmax(-1)[0]
            k = int(pr.argmax())
            row[g] = f"{labels[k]} ({float(pr[k]):.2f})"
        out.append(row)
    wav.unlink(missing_ok=True)
    return narr, text[:5000], out


def one(brand, fname, cat):
    d = OUT / brand
    d.mkdir(exist_ok=True)
    c = {"src": "commons", "id": "File:" + fname, "title": fname, "popularity": None, "unit": "plays", "category": cat, "brand": brand}
    info, why = C.resolve(c)      # licence, originality, relevance and size checks - the same rules as the research
    if not info:
        return {"skipped": why}
    src = WORK / ("src" + Path(fname).suffix)
    with urllib.request.urlopen(urllib.request.Request(info["url"], headers=C.UA), timeout=300) as r, open(src, "wb") as f:
        shutil.copyfileobj(r, f)
    clip = WORK / "clip.mp4"
    sh("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-t", SECONDS, "-vf", "scale=-2:480", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", clip)
    src.unlink(missing_ok=True)
    dur = float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip).stdout.strip() or SECONDS)
    plan, n_cuts = shots(clip, dur)
    log(brand, f"{dur:.0f} s, {n_cuts} cuts found, {len(plan)} shots to look at")
    fr = d / "frames"
    fr.mkdir(exist_ok=True)
    res, prev = [], None
    saved = ROOT / "tests" / "live" / "pilot_shots" / f"{brand}.json"
    if os.environ.get("AUDIO_ONLY") and saved.exists():      # the vision answers of the earlier run (3 h on CPU) are reused
        keep = json.loads(saved.read_text(encoding="utf-8"))
        res, n_cuts, plan = keep["shots"], keep["cuts_found"], []
    for i, (a, b, new_shot) in enumerate(plan):
        fs = [frame(clip, t, fr / f"s{i:02d}_{j}.jpg") for j, t in enumerate((a + .15, (a + b) / 2, max(a + .2, b - .2)))]
        prev = prev or fs[0]
        ans, secs = ask([img(prev)] + [img(x) for x in fs if x] + [{"type": "text", "text": SHOT_Q.format(a=a, b=b)}])
        res.append({"shot": i, "start": round(a, 1), "end": round(b, 1), "cut_at_start": new_shot, "seconds_to_answer": secs,
                    "seen": as_json(ans) or {"raw": ans[:800]}})
        log(brand, f"shot {i} {a:.1f}-{b:.1f}s answered in {secs}s")
        (d / "shots-so-far.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")      # never lose finished work
        prev = fs[-1]
    try:
        narr, words, sound = audio(clip)
    except Exception as e:  # noqa: BLE001 - the pictures are still worth the whole-video answer
        narr, words, sound = {"error": str(e)[:300]}, "", []
        log(brand, "audio failed:", e)
    clip.unlink(missing_ok=True)
    short = [f"{r['start']}-{r['end']}s: " + "; ".join(f"{k}={v}" for k, v in (r["seen"] or {}).items() if k != "raw")[:600] for r in res]
    whole, secs = ask([{"type": "text", "text": WHOLE_Q.format(kind="licensed", lic=info["licence"], creator=info["creator"],
                        chan=C.NAMES.get(brand, brand) if hasattr(C, "NAMES") else brand, secs=SECONDS, shots="\n".join(short), words=words,
                        narr=json.dumps(narr, default=NP), sound=json.dumps(sound, default=NP))}], n=1100)
    rec = {"channel": brand, "file": fname, "commons_page": info["page"], "licence": info["licence"], "creator": info["creator"],
           "origin": info["origin"], "commons_plays_12_months": info["popularity"], "analysed_seconds": round(dur, 1),
           "youtube_performance": "NOT VERIFIED (no research YouTube key)", "cuts_found": n_cuts, "shots": res,
           "narration_measured": narr, "transcript_timed": words, "sound_estimates": sound,
           "whole_video": as_json(whole) or {"raw": whole}, "whole_seconds": secs}
    (d / "analysis.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=NP), encoding="utf-8")
    (d / "ATTRIBUTION.txt").write_text(f"Frames from \"{fname}\" by {info['creator']}, {info['licence']}, {info['page']}\n"
                                       "Kept small for reviewing this analysis only.\n", encoding="utf-8")
    return {"ok": True, "shots": len(res)}


summary = {}
for b, f, cat in VIDEOS:
    try:
        summary[b] = one(b, f, cat)
    except Exception as e:  # noqa: BLE001
        summary[b] = {"error": str(e)[:400]}
    log(b, summary[b])
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
shutil.rmtree(WORK, ignore_errors=True)

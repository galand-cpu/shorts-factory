"""Video job pipeline: script -> Kokoro voice -> HyperFrames render -> QA -> 720p preview.

Every job lives in output/<YYYY-MM-DD>-<slug>/ with job.json (state), script.json,
narration.wav, final.mp4 and preview.mp4. Nothing here publishes anything.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import subprocess
import traceback
from datetime import datetime
from pathlib import Path

from . import template

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output"
QUEUE = ROOT / "topics" / "queue"
USED = ROOT / "topics" / "used"
IDEAS = ROOT / "topics" / "ntm-ideas"   # Notice the Mind ideas waiting for MAKE/SKIP
HF = "hyperframes@0.9.23"
NPX = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
VOICE = os.environ.get("CPF_VOICE", "af_heart")
BRAND_VOICE = {"cpf": VOICE, "ntm": os.environ.get("NTM_VOICE", "am_michael"), "mot": "bm_george"}
MAX_SECONDS = {"cpf": 90.0, "ntm": 90.0, "mot": 60.5, "lab": 90.0, "tmrw": 90.0}   # Shorts may run to 3 min; NTM scripts are 100-140 words
LEAD_IN, GAP, TAIL = 0.35, 0.30, 1.6


class JobError(Exception):
    pass


def _run(cmd, cwd=None, timeout=1800, input_text=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout, input=input_text)
    if r.returncode != 0:
        raise JobError(f"{Path(cmd[0]).name} failed ({r.returncode}): {(r.stderr or r.stdout)[-800:]}")
    return r.stdout


def _duration(path: Path) -> float:
    return float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                       "-of", "csv=p=0", str(path)]).strip())


# ------------------------------------------------------------------ job state
def job_dir(job_id: str) -> Path:
    return OUTPUT / job_id


def social_copy(job_id: str) -> Path:
    """Instagram rejects the renderer's own H.264 stream ("ProcessingFailedError"), so social posts use a
    re-encode with plain settings Instagram accepts: Main profile, 2 s keyframes, 5 Mbps, AAC 48 kHz, faststart."""
    d = job_dir(job_id)
    out, src = d / "social.mp4", d / "final.mp4"
    if out.exists() and not src.exists():  # on GitHub only the social copy is kept between runs
        return out
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        tmp = d / "social.tmp.mp4"
        _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c:v", "libx264", "-profile:v", "main",
              "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
              "-b:v", "5M", "-maxrate", "5M", "-bufsize", "10M", "-c:a", "aac", "-ar", "48000", "-ac", "2",
              "-b:a", "128k", "-movflags", "+faststart", str(tmp)])
        tmp.replace(out)
    return out


def load_job(job_id: str) -> dict | None:
    p = job_dir(job_id) / "job.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save_job(job: dict) -> None:
    d = job_dir(job["job_id"])
    d.mkdir(parents=True, exist_ok=True)
    job["updated"] = datetime.now().isoformat(timespec="seconds")
    tmp = d / "job.json.tmp"
    tmp.write_text(json.dumps(job, indent=2), encoding="utf-8")
    tmp.replace(d / "job.json")


def find_by_code(code: str) -> dict | None:
    for p in OUTPUT.glob("*/job.json"):
        job = json.loads(p.read_text(encoding="utf-8"))
        if job.get("approve_code", "").upper() == code.upper():
            return job
    return None


def new_job(brand: str = "cpf", script: dict | None = None, extra: dict | None = None) -> dict:
    """Create a job. With `script`, that script is rendered instead of the next queued topic."""
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M") + ("" if brand == "cpf" else f"-{brand}")
    job_id = stamp
    while job_dir(job_id).exists():
        job_id = f"{stamp}-{secrets.token_hex(2)}"
    job = {"job_id": job_id, "brand": brand, "status": "queued", "step": "queued", "error": None,
           "approve_code": secrets.token_hex(3).upper(), "created": datetime.now().isoformat(timespec="seconds"),
           "given_script": script is not None, **(extra or {})}
    save_job(job)
    if script is not None:
        (job_dir(job_id) / "script.json").write_text(json.dumps(script, indent=2), encoding="utf-8")
    return job


# ------------------------------------------------------------------ Notice the Mind ideas
def save_idea(idea: dict) -> dict:
    """Store an idea + storyboard sent from the cloud engine. Same ideaId -> same code."""
    IDEAS.mkdir(parents=True, exist_ok=True)
    for p in IDEAS.glob("*.json"):
        old = json.loads(p.read_text(encoding="utf-8"))
        if old.get("ideaId") == idea.get("ideaId"):
            return old
    idea = dict(idea, code="I" + secrets.token_hex(2).upper(), status="waiting",
                received=datetime.now().isoformat(timespec="seconds"))
    validate_script(idea["script"])
    (IDEAS / f"{idea['code']}.json").write_text(json.dumps(idea, indent=2), encoding="utf-8")
    return idea


def load_idea(code: str) -> dict | None:
    p = IDEAS / f"{code.upper()}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def update_idea(idea: dict) -> None:
    (IDEAS / f"{idea['code']}.json").write_text(json.dumps(idea, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ script source
def next_script() -> tuple[dict, Path | None]:
    """Queue first (reviewed scripts), then Gemini free tier if a key is configured."""
    QUEUE.mkdir(parents=True, exist_ok=True)
    queued = sorted(QUEUE.glob("*.json"))
    if queued:
        return json.loads(queued[0].read_text(encoding="utf-8")), queued[0]
    if os.environ.get("GEMINI_API_KEY"):
        from .gemini import write_script  # imported only when a key exists
        return write_script(), None
    raise JobError("No script available: the queue in topics/queue is empty and no GEMINI_API_KEY is set.")


def validate_script(s: dict) -> None:
    if not s.get("slug") or not s.get("title") or not s.get("lines"):
        raise JobError("Script is missing slug, title or lines.")
    if s.get("explain"):      # The Mind Lab / Tomorrow Explained: checked by worker.explain
        from . import explain
        explain.validate(s, s.get("brand", "lab"))
        return
    if s.get("people"):      # a story episode: checked by worker.story
        from . import story
        story.validate(s, s.get("brand", "ntm"))
        return
    for ln in s["lines"]:
        for k in ("id", "say", "show", "scene"):
            if k not in ln:
                raise JobError(f"Script line {ln.get('id')} is missing '{k}'.")
        if ln["scene"].get("type") not in template.RENDERERS:
            raise JobError(f"Unknown scene type '{ln['scene'].get('type')}' in line {ln['id']}.")
    if s["lines"][-1]["scene"]["type"] != "end":
        raise JobError("The last line must be an 'end' scene.")


# ------------------------------------------------------------------ voice
def make_voice(script: dict, d: Path, voice: str = VOICE) -> tuple[Path, dict]:
    lines_dir = d / "voice"
    lines_dir.mkdir(exist_ok=True)
    timing, t = [], LEAD_IN
    for ln in script["lines"]:
        txt = lines_dir / f"{ln['id']}.txt"
        wav = lines_dir / f"{ln['id']}.wav"
        txt.write_text(ln["say"], encoding="utf-8")
        _run([NPX, "--yes", HF, "tts", str(txt), "--voice", voice, "--output", str(wav)], cwd=str(d), timeout=600)
        dur = _duration(wav)
        timing.append({"id": ln["id"], "start": round(t, 3), "duration": round(dur, 3)})
        t += dur + GAP
    total = t - GAP + TAIL
    inputs, filters, labels = [], [], []
    for i, item in enumerate(timing):
        inputs += ["-i", str(lines_dir / f"{item['id']}.wav")]
        ms = int(round(item["start"] * 1000))
        filters.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
        labels.append(f"[a{i}]")
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total:.3f},"
                   "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
    out = d / "narration.wav"
    _run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]",
          "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(out)])
    timing_doc = {"total": round(total, 3), "lines": timing}
    (d / "timing.json").write_text(json.dumps(timing_doc, indent=2), encoding="utf-8")
    return out, timing_doc


# ------------------------------------------------------------------ QA + preview
def qa(final: Path, max_s: float = 60.5, dark: bool = False, size: tuple = (1080, 1920)) -> dict:
    probe = json.loads(_run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                             "-show_entries", "format=duration", "-of", "json", str(final)]))
    v = [s for s in probe["streams"] if s["codec_type"] == "video"]
    a = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    dur = float(probe["format"]["duration"])
    problems = []
    if not v or (v[0]["width"], v[0]["height"]) != tuple(size):
        problems.append(f"video is not {size[0]}x{size[1]}")
    if not a:
        problems.append("no audio track")
    if not 15 <= dur <= max_s:
        problems.append(f"length {dur:.1f}s is outside 15-{max_s:.0f} s")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(final), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lufs = float(m[-1]) if m else None
    if lufs is None or not -18 <= lufs <= -9:
        problems.append(f"loudness {lufs} LUFS is outside -18 to -9")
    # black frames (> 0.5 s) and silent stretches (> 1.5 s) mean a broken render or a missing voice line
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(final), "-vf", "blackdetect=d=0.5:pix_th=0.04" + (":pic_th=0.999" if dark else ""),
                        "-af", "silencedetect=n=-45dB:d=1.5", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    blacks = re.findall(r"black_start:([\d.]+)", r.stderr)
    silences = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    if blacks:
        problems.append(f"black frames at {', '.join(blacks[:3])} s")
    if [x for x in silences if x < dur - 2.5]:  # the end card's closing tail is allowed to be quiet
        problems.append(f"silence at {', '.join(f'{x:.1f}' for x in silences[:3])} s")
    if problems:
        raise JobError("Quality check failed: " + "; ".join(problems))
    return {"duration_s": round(dur, 1), "lufs": lufs}


def make_preview(final: Path, d: Path) -> Path:
    prev = d / "preview.mp4"
    for crf in (30, 34, 38):
        _run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-vf", "scale=720:-2", "-c:v", "libx264",
              "-preset", "veryfast", "-crf", str(crf), "-c:a", "aac", "-b:a", "96k", str(prev)])
        if prev.stat().st_size < 9.5 * 1024 * 1024:
            return prev
    raise JobError("Could not make a preview under 10 MB for email.")


# ------------------------------------------------------------------ main
def run_job(job: dict) -> None:
    d = job_dir(job["job_id"])
    src = None
    try:
        job.update(status="running", step="script"); save_job(job)
        brand = job.get("brand", "cpf")
        if job.get("given_script"):
            script = json.loads((d / "script.json").read_text(encoding="utf-8"))
        else:
            script, src = next_script()
        validate_script(script)
        (d / "script.json").write_text(json.dumps(script, indent=2), encoding="utf-8")
        job.update(title=script["title"], summary=script.get("summary", ""), sources=script.get("sources", []),
                   slug=script["slug"])

        if script.get("explain"):      # The Mind Lab / Tomorrow Explained: Shorts or 5-10 minute videos
            from . import explain
            job["step"] = "explain"; save_job(job)
            final = d / "final.mp4"
            job.update(explain.make(script, brand, d), kind="explain", form=script["explain"], plot=script.get("topic", ""))
            job["step"] = "qa"; save_job(job)
            job.update(qa(final, 660.0 if script["explain"] == "long" else MAX_SECONDS.get(brand, 90.0), brand in ("tmrw", "cpf"), tuple(script["size"])))
            make_preview(final, d)
            job.update(status="ready", step="awaiting approval"); save_job(job)
            return
        if script.get("people"):
            from . import story
            job["step"] = "story"; save_job(job)
            final = d / "final.mp4"
            job.update(story.make(script, brand, d), kind="story", plot=script.get("plot", ""))
            job["step"] = "qa"; save_job(job)
            job.update(qa(final, MAX_SECONDS.get(brand, 60.5), bool(script.get("film"))))
            make_preview(final, d)
            job.update(status="ready", step="awaiting approval"); save_job(job)
            return

        job["step"] = "voice"; save_job(job)
        narration, timing = make_voice(script, d, BRAND_VOICE.get(brand, VOICE))

        job["step"] = "render"; save_job(job)
        proj = d / "project"
        template.build_project(script, timing, narration, proj, _duration(narration) - 0.01, brand=brand)
        try:
            _run([NPX, "--yes", HF, "check", "--json"], cwd=str(proj), timeout=900)
        except JobError:
            # a layout that fails the check in one style is rebuilt once in the lighter "mix" style
            old_mix = os.environ.get("STYLE_MIX")
            os.environ["STYLE_MIX"] = "mix"
            try:
                shutil.rmtree(proj, ignore_errors=True)
                template.build_project(script, timing, narration, proj, _duration(narration) - 0.01, brand=brand)
                _run([NPX, "--yes", HF, "check", "--json"], cwd=str(proj), timeout=900)
                job["style_fallback"] = "mix"
            finally:
                if old_mix is None:
                    os.environ.pop("STYLE_MIX", None)
                else:
                    os.environ["STYLE_MIX"] = old_mix
        final = d / "final.mp4"
        _run([NPX, "--yes", HF, "render", "--output", str(final)], cwd=str(proj), timeout=3600)

        job["step"] = "qa"; save_job(job)
        job.update(qa(final, MAX_SECONDS.get(brand, 60.5)))
        make_preview(final, d)

        if src is not None:  # consume the queued script only after a good video exists
            USED.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), USED / src.name)
        job.update(status="ready", step="awaiting approval"); save_job(job)
    except Exception as e:  # noqa: BLE001 - any failure must reach n8n as status=failed
        job.update(status="failed", error=str(e)[:1500])
        (d / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
        save_job(job)

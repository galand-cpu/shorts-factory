"""The reference library: one combined analysis per video we are allowed to study, saved once, compared with the rest.

Owner 2026-12-30: "one integrated intelligence system that learns from successful videos and continuously makes our
own content better". What goes in, and why only that:
- our OWN published videos (always ours to analyse), and
- files the owner puts in references/<brand>/inbox/ that we are AUTHORISED to analyse (made by us, licensed, or with
  the creator's permission), each optionally with a <name>.json beside it: {"url", "creator", "views", "likes",
  "comments", "permission"}.
Other creators' videos are never downloaded (YouTube and Instagram forbid it); their public numbers still come from
the daily research (worker/trends/breakouts.py).

Tools, run one after another to spare the laptop (low memory): watchreel (MIT, local: transcript, on-screen text,
hook, cuts, pace, loudness, loop) + our own grader worker/learning/av.py (picture changes, contrast, colour, music,
voice) + a colour palette from the key frames. Media stays on this machine; only the findings (text and numbers) go
in data/learning/<brand>/references.json, which the writers read.

  python -m worker.learning.reference <brand>            analyse everything new in references/<brand>/inbox
  python -m worker.learning.reference <brand> --report   rewrite the report from the library
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "references"                      # media: local only, never committed (see .gitignore)
DATA = ROOT / "data" / "learning"
WATCHREEL = shutil.which("watchreel") or str(Path.home() / ".local" / "bin" / "watchreel")
MODEL = os.environ.get("WATCHREEL_MODEL", "small")      # the small speech model fits this laptop's memory


def _lib_file(brand: str) -> Path:
    return DATA / brand / "references.json"


def load(brand: str) -> dict:
    """The channel's library. A damaged file is never treated as empty (that would wipe the library on the next save):
    the last good copy is used, and if both are unreadable the run stops."""
    f = _lib_file(brand)
    if not f.exists():
        return {"videos": {}}
    for x in (f, f.with_suffix(".json.bak")):
        try:
            lib = json.loads(x.read_text(encoding="utf-8"))
            if isinstance(lib, dict) and isinstance(lib.get("videos"), dict):
                return lib
        except (OSError, ValueError):
            continue
    raise RuntimeError(f"{f} is unreadable and so is its backup - stopped so the library is not overwritten")


def save(brand: str, lib: dict) -> None:
    """Written to a temporary file and swapped in (a crash mid-save cannot leave half a file); the previous version is kept
    as .bak; a save that would drop analysed videos is refused (the library only ever grows)."""
    f = _lib_file(brand)
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.exists():
        try:
            old = json.loads(f.read_text(encoding="utf-8"))
            lost = set(old.get("videos", {})) - set(lib.get("videos", {}))
            if lost:
                raise RuntimeError(f"refused: this save would remove {len(lost)} analysed videos from {f.name}")
            shutil.copyfile(f, f.with_suffix(".json.bak"))
        except ValueError:
            pass                                   # the current file is damaged: keep the existing .bak, write the good copy
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(lib, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)


def fingerprint(video: Path) -> str:
    """Same file = same id, whatever it is called, so a video is never analysed twice."""
    h = hashlib.sha256()
    with open(video, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def watch(video: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    if (out / "report.json").exists():      # already extracted: reuse the transcript, frames and text, never redo them
        return json.loads((out / "report.json").read_text(encoding="utf-8"))
    env = {**os.environ, "WATCHREEL_MODEL": MODEL}
    r = subprocess.run([WATCHREEL, str(video), "--mode", "reel", "--ocr", "--format", "json", "--out", str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=1800)
    rep = out / "report.json"
    if not rep.exists():
        raise RuntimeError(f"watchreel gave no report: {(r.stderr or r.stdout)[-300:]}")
    return json.loads(rep.read_text(encoding="utf-8"))


def palette(frames: list[Path], k: int = 5) -> list[str]:
    """The main colours of the key frames (k-means on a few thousand pixels): hex, most common first."""
    import cv2
    import numpy as np
    px = []
    for f in frames[:: max(1, len(frames) // 12)]:
        im = cv2.imread(str(f))
        if im is not None:
            px.append(cv2.resize(im, (48, 85)).reshape(-1, 3))
    if not px:
        return []
    x = np.concatenate(px).astype("float32")
    _, lab, cen = cv2.kmeans(x, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    order = np.argsort(-np.bincount(lab.ravel(), minlength=k))
    return ["#%02x%02x%02x" % tuple(int(v) for v in cen[i][::-1]) for i in order]


def _first(text_spans: list, upto: float) -> str:
    return " | ".join(str(s.get("text", "")).strip() for s in text_spans if float(s.get("start", 0)) <= upto)[:200]


def combine(meta: dict, wr: dict, av: dict, colours: list[str]) -> dict:
    """One record from all the tools: every field the owner listed, each from the tool that measures it."""
    reel, audio, m = wr.get("reel") or {}, (wr.get("audio") or {}).get("ratios") or {}, av.get("measured") or {}
    tr = wr.get("transcript") or []
    segs = tr.get("segments", tr) if isinstance(tr, dict) else tr
    words = " ".join(str(s.get("text", "")).strip() for s in segs)
    dur = float(reel.get("duration") or m.get("duration") or 0)
    last = [s for s in segs if float(s.get("start", 0)) >= dur - 5]
    ocr = wr.get("ocr") or []
    ocr = ocr.get("items", []) if isinstance(ocr, dict) else ocr
    hook = reel.get("hook") or {}
    return {
        **{k: meta.get(k) for k in ("url", "creator", "views", "likes", "comments", "permission", "source")},
        "engagement_rate": round((meta.get("likes", 0) + meta.get("comments", 0)) / meta["views"], 4) if meta.get("views") else None,
        "duration_s": round(dur, 1),
        "opening_hook": {"first_words": " ".join(words.split()[:14]), "speech_starts_s": hook.get("speech_starts"), "first_cut_s": hook.get("first_cut"),
                         "first_frame_text": hook.get("first_frame_text"), "first_text": _first(ocr, 1.0)},
        "narration": {"has_speech": wr.get("has_speech"), "words_per_minute": reel.get("words_per_minute"), "pauses": reel.get("pauses"),
                      "speech_share": audio.get("speech"), "voice_score": (av.get("scores") or {}).get("voice")},
        "music_and_sound": {"music_share": audio.get("music"), "noise_share": audio.get("noise"), "silence_share": audio.get("silence"),
                            "loudness": reel.get("loudness") or {"lufs": m.get("lufs"), "true_peak": m.get("true_peak")}, "music_score": (av.get("scores") or {}).get("music")},
        "visual": {"palette": colours, "contrast": m.get("contrast"), "brightness": m.get("brightness"), "colourfulness": m.get("colourfulness"),
                   "still_share": m.get("still_share"), "black_share": m.get("black_share")},
        "editing": {"hard_cuts": len(reel["cuts"]) if isinstance(reel.get("cuts"), list) else reel.get("cuts"), "cut_times_s": reel.get("cuts") if isinstance(reel.get("cuts"), list) else None, "cuts_per_10s": reel.get("cuts_per_10s"), "picture_changes_per_min": m.get("changes_per_min"),
                    "pacing_score": (av.get("scores") or {}).get("pacing"), "loops": reel.get("loops")},
        "captions": {"on_screen_text_share": reel.get("on_screen_text_share"), "word_by_word": reel.get("word_captions"), "lines": len(ocr)},
        "ending": {"last_words": None if meta.get("source") == "cc" else " ".join(str(s.get("text", "")).strip() for s in last)[-200:], "last_text": _first([s for s in ocr if float(s.get("start", 0)) >= dur - 5], 1e9),
                   "call_to_action": any(w in words.lower()[-160:] for w in ("follow", "subscribe", "comment", "share", "save", "link"))},
        "look_and_sound_grade": (av.get("look_sound") or {}).get("summary"),
        "transcript": words[:4000] if meta.get("source") != "cc" else None,      # never keep another creator's script
    }


def analyse(brand: str, video: Path, meta: dict | None = None, work: Path | None = None) -> tuple[str, dict, bool]:
    """-> (id, record, new?). An id already in the library is not analysed again."""
    from . import av as avmod
    lib = load(brand)
    vid = fingerprint(video)
    if vid in lib["videos"]:
        return vid, lib["videos"][vid], False
    meta = meta or {}
    work = work or (REFS / brand / "work" / vid)
    wr = watch(video, work)                                       # 1. transcript, on-screen text, hook, cuts, pace
    av = json.loads((work / "av.json").read_text(encoding="utf-8")) if (work / "av.json").exists() else avmod.inspect(video, None, brand, work / "av.json")      # 2. our grader
    frames = sorted((work / "frames").glob("*.jpg"))
    rec = {"id": vid, "file": video.name, "analysed": date.today().isoformat(), "brand": brand, **combine(meta, wr, av, palette(frames)),
           "key_frames": [str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f) for f in frames[:: max(1, len(frames) // 8)]]}
    lib["videos"][vid] = rec
    save(brand, lib)
    return vid, rec, True


def _cc(v: dict) -> bool:
    return v.get("source") == "cc"


def patterns(brand: str, cc: bool = False) -> list[str]:
    """What the stronger videos in the library share, compared with the rest. Never a claim that one thing caused the views."""
    vs = [v for v in load(brand)["videos"].values() if v.get("views") and _cc(v) == cc and v.get("role") != "footage"]      # our videos and CC references never mixed
    if len(vs) < 4:
        return [f"{len(vs)} reference videos with view counts: at least 4 are needed before comparing (no pattern claimed yet)"]
    vs.sort(key=lambda v: -v["views"])
    top, rest = vs[: len(vs) // 2], vs[len(vs) // 2:]

    def med(group, path):
        xs = []
        for v in group:
            x = v
            for p in path:
                x = (x or {}).get(p) if isinstance(x, dict) else None
            if isinstance(x, (int, float)) and not isinstance(x, bool):
                xs.append(x)
        return statistics.median(xs) if xs else None
    out = []
    for label, path in (("length (s)", ["duration_s"]), ("speech pace (words/min)", ["narration", "words_per_minute"]),
                        ("picture changes/min", ["editing", "picture_changes_per_min"]), ("on-screen text share", ["captions", "on_screen_text_share"]),
                        ("music share", ["music_and_sound", "music_share"]), ("contrast", ["visual", "contrast"])):
        a, b = med(top, path), med(rest, path)
        if a is not None and b is not None:
            out.append(f"{label}: median {a:.3g} on the stronger half vs {b:.3g} on the rest ({len(top)} vs {len(rest)} videos; a pattern, not proof)")
    return out


def remember(brand: str) -> list[dict]:
    """Owner 2026-12-30: 'i want information to stack and for it to keep remembering past info'. Each day's patterns are
    kept with their date (one snapshot a day, never deleted), so the library shows how the findings change over time."""
    lib = load(brand)
    snap = {"date": date.today().isoformat(), "videos": len(lib["videos"]), "patterns": patterns(brand),
            "cc_patterns": patterns(brand, cc=True), "cc_techniques": techniques(brand)}
    hist = [h for h in lib.get("history", []) if h["date"] != snap["date"]] + [snap]
    lib["history"] = hist
    save(brand, lib)
    return hist


def report(brand: str) -> Path:
    remember(brand)
    lib = load(brand)
    lines = [f"# Reference library - {brand} ({len(lib['videos'])} videos, {date.today().isoformat()})", "",
             "Only videos we are allowed to analyse: our own, and files the owner supplied with permission.", "", "## Patterns"]
    lines += [f"- {p}" for p in patterns(brand)] + ["", "## How the findings changed (kept every day)"]
    lines += [f"- {h['date']}: {h['videos']} videos; " + ("; ".join(h["patterns"])[:300] or "no patterns yet") for h in lib.get("history", [])[-14:]] + ["", "## Videos"]
    for v in sorted(lib["videos"].values(), key=lambda v: -(v.get("views") or 0)):
        if "opening_hook" not in v:      # a record without the full analysis is listed, not printed in detail
            lines += [f"### {v.get('file')} - incomplete record", ""]
            continue
        lines += [f"### {v.get('file')} - {v.get('creator') or 'ours'} - {v.get('views') or 'views unknown'} views",
                  f"- URL: {v.get('url') or '-'} | permission: {v.get('permission') or '-'} | length {v['duration_s']} s",
                  f"- Hook: \"{v['opening_hook']['first_words']}\" | first text: {v['opening_hook']['first_text'] or '-'}",
                  f"- Narration: speech {v['narration']['has_speech']}, {v['narration']['words_per_minute']} words/min, pauses {v['narration']['pauses']}",
                  f"- Sound: music share {v['music_and_sound']['music_share']}, loudness {v['music_and_sound']['loudness']}",
                  f"- Picture: palette {', '.join(v['visual']['palette'])}, contrast {v['visual']['contrast']}, colourfulness {v['visual']['colourfulness']}",
                  f"- Editing: {v['editing']['hard_cuts']} hard cuts, {v['editing']['picture_changes_per_min']} picture changes/min, loops {v['editing']['loops']}",
                  f"- Captions: text on {v['captions']['on_screen_text_share']} of frames, word-by-word {v['captions']['word_by_word']}",
                  f"- Ending: \"{v['ending']['last_words']}\" | call to action: {v['ending']['call_to_action']}",
                  f"- Grade: {v.get('look_and_sound_grade')}", ""]
    f = DATA / brand / "references.md"
    f.write_text("\n".join(lines), encoding="utf-8")
    return f


def techniques(brand: str) -> list[str]:
    """What THIS channel's Creative Commons references do, grouped by creative approach (fast-cut, slow cinematic,
    static illustrations, narrated, music-led ...). Several approaches can succeed; none is forced on every video."""
    vs = [v for v in load(brand)["videos"].values() if _cc(v) and "editing" in v and v.get("role") != "footage"]
    if not vs:
        return []

    def get(v, path):
        for p in path:
            v = v.get(p) if isinstance(v, dict) else None
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    groups = {}
    for v in vs:
        groups.setdefault(v.get("approach") or "unlabelled", []).append(v)
    out = []
    for name, g in sorted(groups.items(), key=lambda kv: -statistics.median([x.get("views") or 0 for x in kv[1]])):
        bits = []
        for label, path, fmt in (("narration", ["narration", "words_per_minute"], "{:.0f} words/min"),
                                 ("voice pauses", ["narration", "pauses", "count"], "{:.0f} pauses of 0.3 s+"),
                                 ("speech starts", ["opening_hook", "speech_starts_s"], "at {:.1f} s"),
                                 ("music", ["music_and_sound", "music_share"], "{:.0%} of the soundtrack"),
                                 ("loudness range", ["music_and_sound", "loudness", "range_lu"], "{:.1f} LU (dynamics)"),
                                 ("new pictures", ["editing", "picture_changes_per_min"], "{:.0f}/min"),
                                 ("still moments", ["visual", "still_share"], "{:.0%}"),
                                 ("text on screen", ["captions", "on_screen_text_share"], "{:.0%} of frames"),
                                 ("contrast", ["visual", "contrast"], "{:.0f}"), ("colourfulness", ["visual", "colourfulness"], "{:.0f}")):
            xs = [x for x in (get(v, path) for v in g) if x is not None]
            if xs:
                bits.append(f"{label} {fmt.format(statistics.median(xs))}")
        pop = statistics.median([x.get("views") or 0 for x in g])
        out.append(f"APPROACH '{name}' ({len(g)} studied video{'s' * (len(g) > 1)}, median popularity {pop:,.0f}): " + "; ".join(bits))
    return out


def directions(brand: str, writer: str = "") -> list[str]:
    """This channel's Creative Commons research turned into directions for the parts of a video the writer controls:
    hook, storytelling, narration (words, delivery, pauses), pacing/editing (lines = shots), sound (music mood) and
    visuals (what each line shows). Only THIS channel's library is read. Each line says how many studied videos it
    rests on and compares with the channel's own videos when they are measured - a hint, never a rule."""
    lib = load(brand)
    refs = [v for v in lib["videos"].values() if _cc(v) and "editing" in v and v.get("role") != "footage"]
    if not refs:
        return []
    own = [v for v in lib["videos"].values() if v.get("source") == "own"]

    def num(v, *path):
        for p in path:
            v = v.get(p) if isinstance(v, dict) else None
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    def med(vs, f):
        xs = [x for x in (f(v) for v in vs) if x is not None]
        return statistics.median(xs) if xs else None

    def cuts(v):
        h, d = num(v, "editing", "hard_cuts"), num(v, "duration_s")
        return h / d * 60 if h is not None and d else None
    n = len(refs)
    base = f"({n} studied video{'s' * (n > 1)})"
    ours = lambda f, fmt: (f" - ours now {fmt.format(med(own, f))}" if med(own, f) is not None else "")
    out = []
    ss = med(refs, lambda v: num(v, "opening_hook", "speech_starts_s"))
    first_text = sum(1 for v in refs if num(v, "opening_hook", "first_frame_text") or (v.get("opening_hook") or {}).get("first_frame_text"))
    if ss is not None:
        out.append(f"HOOK {base}: the voice comes in at {ss:.1f} s" + ours(lambda v: num(v, "opening_hook", "speech_starts_s"), "{:.1f} s")
                   + (f"; {first_text} of {n} put words on screen in the first frame" if first_text else "")
                   + ". For a Short keep the first line in the first 2 s; a long video can let the opening picture breathe.")
    talk = [v for v in refs if (v.get("narration") or {}).get("has_speech")]
    wpm = med(talk, lambda v: num(v, "narration", "words_per_minute"))
    if wpm is not None:
        pauses = med(talk, lambda v: (num(v, "narration", "pauses", "count") or 0) / (num(v, "duration_s") or 60) * 60)
        out.append(f"NARRATION {base}: {wpm:.0f} words a minute" + ours(lambda v: num(v, "narration", "words_per_minute"), "{:.0f}")
                   + ((f", about {pauses:.0f} deliberate pauses a minute - see RESEARCH TARGETS for the exact pauses to write" if writer == "explain" else
                       f", about {pauses:.0f} deliberate pauses a minute - give key lines a 'pause' of 0.5-0.8 s and a matching 'how' delivery note") if pauses and pauses >= 3
                      else ", almost no pauses - lines flow into each other"))
    elif refs:
        out.append(f"NARRATION {base}: the studied films tell the story without narration - let pictures and sound carry it, keep any words very few")
    c = med(refs, cuts)
    if c is not None:
        out.append(f"PACING AND EDITING {base}: {c:.1f} real cuts a minute" + ours(cuts, "{:.1f}")
                   + (" - in this format every line gets its own picture (channel rule), so match the rhythm with pauses and calmer pictures, not fewer lines" if writer == "explain" else
                      f" - in our scripts one line is one shot, so about {max(1, round(c))} line{'s' * (round(c) != 1)} a minute gives the same rhythm")
                   + ("; hold shots longer when the idea needs weight" if c < 8 else "; change the picture with each beat"))
    still = med(refs, lambda v: num(v, "visual", "still_share"))
    txt = med(refs, lambda v: num(v, "captions", "on_screen_text_share"))
    if still is not None or txt is not None:
        out.append(f"VISUALS AND ANIMATION {base}: " + (f"{still:.0%} of moments are held still pictures" if still is not None else "")
                   + (f"; words on screen in {txt:.0%} of frames" if txt is not None else "")
                   + (" - calm held illustrations with narration work here; choose 'view'/'items' that can stay on screen" if (still or 0) >= .5
                      else " - keep each line's picture moving (new 'view' or 'items' per beat)"))
    ms = med(refs, lambda v: num(v, "music_and_sound", "music_share"))
    lr = med(refs, lambda v: num(v, "music_and_sound", "loudness", "range_lu"))
    if ms is not None:
        out.append(f"SOUND DESIGN {base}: music under {ms:.0%} of the soundtrack" + ours(lambda v: num(v, "music_and_sound", "music_share"), "{:.0%}")
                   + (f", loudness range {lr:.0f} LU" if lr is not None else "")
                   + (" - this channel's music mood is fixed by its identity; for information only" if writer == "explain" else
                      " - pick a music mood that builds and falls with the story" if (lr or 0) > 8 else " - pick a steady music mood that sits under the voice"))
    styles = sorted({v.get("approach") for v in refs if v.get("approach")})
    endings = [bool((v.get("ending") or {}).get("call_to_action")) for v in refs]
    out.append(f"STORYTELLING {base}: approaches that worked here: {'; '.join(styles) or 'unlabelled'}"
               + (f"; {sum(endings)} of {n} end with a call to action" if endings else "") + " - pick the approach that fits this idea")
    return out


def text(brand: str, writer: str = "") -> str:
    """The block the writers get: patterns from the library (techniques only, never anyone's words)."""
    ps = [p for p in patterns(brand) if "needed" not in p]
    cc = [p for p in patterns(brand, cc=True) if "needed" not in p] + directions(brand, writer)
    out = ""
    if ps:
        out += "\nREFERENCE LIBRARY - OUR OWN VIDEOS (measured frame by frame and by ear; patterns, not proof):\n- " + "\n- ".join(ps) + "\n"
    if cc:
        out += ("\nREFERENCE LIBRARY - CREATIVE COMMONS VIDEOS IN THIS CHANNEL'S NICHE (studied with permission of their licence; "
                "techniques only; this channel's own research, no other channel's):\n- " + "\n- ".join(cc) + "\n")
    return out + ("This channel's own rules, format and audience always come first - use these only where they fit them. "
                  "Use these as techniques for THIS channel's own identity. Several approaches can succeed - pick the one that fits this video's idea, never force one editing style. Never reuse anyone's words, footage, music, characters or voice; "
                  "never repeat a recent video's idea.\n" if out else "")


SPOKEN_WPM = 155      # our narrators' speed, for estimating a script's length before it is voiced
PAUSE_MIN = .35       # a line "pause" at or above this leaves a silence the measurement counts as a pause (0.3 s+ gap)


def targets(brand: str, form: str = "short") -> dict:
    """What the explainer writer can actually control, as numbers the code checks after writing. Only THIS channel's
    Creative Commons references with narration are read. Returns {} when there is nothing measured to aim at.
    Not targeted, on purpose: delivery notes (our explainer narrators cannot use them), lines per minute (the format
    gives every line its own picture) and the music mood (fixed by the channel's identity)."""
    refs = [v for v in load(brand)["videos"].values() if _cc(v) and "editing" in v and v.get("role") != "footage"
            and (v.get("narration") or {}).get("has_speech")]
    ppm = []
    for v in refs:
        c, d = ((v.get("narration") or {}).get("pauses") or {}).get("count"), v.get("duration_s")
        if isinstance(c, (int, float)) and isinstance(d, (int, float)) and d > 0:
            ppm.append(c / d * 60)
    if not ppm:
        return {}
    return {"refs": len(refs), "pauses_per_min": round(statistics.median(ppm), 1), "form": form, "hook_words": 14 if form == "short" else 20}


def targets_text(t: dict) -> str:
    if not t:
        return ""
    short = t["form"] == "short"
    k = max(2, round(t["pauses_per_min"] * (130 / SPOKEN_WPM))) if short else None
    return ("\nRESEARCH TARGETS FOR THIS SCRIPT (measured on " + f"{t['refs']} licensed video{'s' * (t['refs'] > 1)} in this niche; the code checks them after you write):\n"
            f"- PAUSES: the studied narrators leave about {t['pauses_per_min']:.0f} deliberate pauses a minute. Every line has a \"pause\": the seconds of silence after it. "
            + (f"Give about {k} lines a pause of {PAUSE_MIN}-0.9 s " if short else f"Give about {t['pauses_per_min']:.0f} lines per minute of speech a pause of {PAUSE_MIN}-0.9 s ")
            + "- at least 2 of them 0.6-0.9 s: right after the hook and right before the turn or the takeaway - and keep every other line at 0.15-0.3 s so the key beats stand out.\n"
            f"- HOOK: the first line is at most {t['hook_words']} words, so the voice lands it in the first 2 seconds.\n")


def check(s: dict, t: dict) -> dict:
    """Did the script follow the targets? {target: {"want", "got", "met"}} plus "met"/"of". Measured on the script itself."""
    lines = s.get("lines") or []
    if not t or not lines:
        return {}
    words = sum(len(str(l.get("text", "")).split()) for l in lines)
    ps = [float(l.get("pause") or 0) for l in lines]
    minutes = max(.1, (words / SPOKEN_WPM * 60 + sum(ps)) / 60)
    want = t["pauses_per_min"] * minutes
    got = sum(p >= PAUSE_MIN for p in ps[:-1])      # the last line's pause is the ending, not a beat
    tol = max(1.5, want * .35)
    out = {"pauses": {"want": f"about {want:.0f} pauses of {PAUSE_MIN}+ s ({t['pauses_per_min']:.0f}/min over ~{minutes * 60:.0f} s)",
                      "got": f"{got} ({got / minutes:.1f}/min)", "met": abs(got - want) <= tol},
           "key_beats": {"want": "at least 2 pauses of 0.6-0.9 s", "got": f"{sum(.6 <= p <= .9 for p in ps)}", "met": sum(.6 <= p <= .9 for p in ps) >= 2},
           "quiet_elsewhere": {"want": "no pause over 1.0 s", "got": f"longest {max(ps):.2f} s", "met": max(ps) <= 1.0},
           "hook": {"want": f"first line at most {t['hook_words']} words", "got": f"{len(str(lines[0].get('text', '')).split())} words",
                    "met": len(str(lines[0].get("text", "")).split()) <= t["hook_words"]}}
    out["met"], out["of"] = sum(v["met"] for v in out.values() if isinstance(v, dict)), 4
    return out


def run_inbox(brand: str) -> list[str]:
    inbox = REFS / brand / "inbox"
    out = []
    for v in sorted(p for p in inbox.glob("*") if p.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")) if inbox.exists() else []:
        side = v.with_suffix(".json")
        meta = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
        if not meta.get("permission"):
            out.append(f"{v.name}: skipped - add a {side.name} with \"permission\" saying why we may analyse it")
            continue
        vid, rec, new = analyse(brand, v, meta)          # one at a time: the laptop has little free memory
        out.append(f"{v.name}: {'analysed' if new else 'already in the library'} ({vid})")
    report(brand)
    return out


if __name__ == "__main__":
    b = sys.argv[1]
    if "--report" in sys.argv:
        print(report(b))
    else:
        print("\n".join(run_inbox(b)) or "nothing in the inbox")

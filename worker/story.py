"""Story videos: a script with characters, places and shots -> voices, sound, HyperFrames project.

The art style is fixed (brand/story/*.js); every plot is new. A story is plain JSON:
  {slug, title, description, tags, hook, example, people:{a:{...}, b:{...}}, lines:[{who, text, how, pause, view, ...}]}
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "brand" / "story"
SFX = ROOT / "brand" / "sfx"
SR = 48000
VIEWS = {"ntm": {"two", "solo", "brain", "cards", "phone", "dream", "title", "check", "crowd", "clock", "split", "quiz", "news", "wild", "end", "head", "bed", "walk"},
         "cpf": {"talk", "two", "doc", "versus", "count", "list", "clock", "line", "test", "map", "msg", "clip", "quiz", "file", "end"},
         "mot": {"stairs", "push", "run", "fall", "getup", "crowd", "alone", "wall", "chain", "lift", "bed", "desk", "pop", "two", "close", "coach", "words", "count", "summit", "bye", "end", "lamp", "seed", "hill", "bridge", "door"}}
PLACES = {"ntm": {"office", "bedroom", "cafe", "kitchen", "livingroom", "street", "party", "gym", "classroom", "park", "elevator", "restaurant", "shop", "bus", "stage", "control"},
          "cpf": {"office", "desk", "meeting", "warehouse", "factory", "yard", "lab", "port"},
          "mot": {"track", "garage", "street", "hill", "bedroom", "kitchen"}}
MOODS = {"calm", "happy", "smug", "worried", "panic", "angry", "sad", "shocked", "bored", "thinking", "embarrassed"}
# character voice -> (Kokoro voice, speed). Qwen uses brand/voices/<name>.wav when it exists.
VOICES = {"cpf_narrator": ("bm_george", 1.04), "cpf_buyer": ("af_heart", 1.05), "cpf_rep": ("am_puck", 1.1), "cpf_plant": ("am_onyx", 1.05),
          "cpf_engineer": ("af_bella", 1.05), "cpf_driver": ("am_fenrir", 1.05), "ntm_narrator": ("bm_george", 1.04), "ntm_him": ("am_liam", 1.1),
          "ntm_her": ("af_nova", 1.1), "ntm_elder": ("bm_fable", 1.0), "ntm_boss": ("bm_george", 1.05), "ntm_friend": ("af_sky", 1.1), "ntm_brain": ("am_adam", 1.2),
          "mot_narrator": ("bm_george", .98), "mot_woman": ("af_heart", 1.0), "mot_coach": ("bf_emma", .98), "mot_young": ("am_liam", 1.05), "mot_dad": ("am_michael", .98)}


class StoryError(Exception):
    pass


# ------------------------------------------------------------------ one text for both ears and eyes
_SPELL = ["HDPE", "LLDPE", "LDPE", "PET", "PP", "PE", "ABS", "PVC", "PS", "PC", "MFI", "MFR", "COA", "FOB", "RFQ", "UV", "QC", "PO", "PCR", "ESCR", "DDP", "TDS", "SDS", "MOQ"]


def spoken(text: str) -> str:
    """What the voice reads. Captions keep the written form, so the two can never disagree."""
    from num2words import num2words as nw

    def words(s: str, money: bool = False) -> str:      # 1960 is a year; 1,960 and $1960 are amounts
        year = not money and re.fullmatch(r"(19|20)\d\d", s)
        s = s.replace(",", "")
        return nw(float(s)) if "." in s else (nw(int(s), to="year") if year else nw(int(s)))
    t = text.replace("—", ", ").replace("–", "-")
    t = re.sub(r"\$0?\.(\d\d)\b", lambda m: words(str(int(m[1]))) + " cents", t)
    t = re.sub(r"\$(\d[\d,]*)\.(\d\d)\b", lambda m: f"{words(m[1], True)} dollars and {words(str(int(m[2])))} cents" if int(m[2]) else words(m[1], True) + " dollars", t)
    t = re.sub(r"\$(\d[\d,]*)", lambda m: words(m[1], True) + (" dollar" if m[1] == "1" else " dollars"), t)
    t = re.sub(r"(\d[\d,.]*)\s*¢", lambda m: words(m[1]) + (" cent" if m[1] == "1" else " cents"), t)
    t = re.sub(r"(-?\d+)\s*-\s*(\d+)(?=\s*(°|%|g|days|hours))", r"\1 to \2", t)
    t = re.sub(r"-(\d+)\s*°C", lambda m: f"minus {words(m[1])} degrees", t)
    for a, b in ((r"°C", " degrees"), (r"g/10 ?min", "grams per ten minutes"), (r"\blbs?\b", "pounds"), (r"\bkg\b", "kilos"), (r"%", " percent"), (r"#", "number "), (r"&", "and")):
        t = re.sub(a, b, t)
    t = re.sub(r"(\d{1,2}):(\d\d)", lambda m: words(m[1]) + (" o'clock" if m[2] == "00" else (" oh " if int(m[2]) < 10 else " ") + words(str(int(m[2])))), t)
    t = re.sub(r"\d[\d,]*(?:\.\d+)?", lambda m: words(m[0].rstrip(",.")) + ("," if m[0].endswith(",") else "." if m[0].endswith(".") else ""), t)
    t = re.sub(r"\b(" + "|".join(_SPELL) + r")\b", lambda m: " ".join(m[1]), t)
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ checks
def _numbers(s: str) -> set[str]:
    return {m.replace(",", "").rstrip(".").lstrip("0") or "0" for m in re.findall(r"\d[\d,]*(?:\.\d+)?", str(s))}


FACES = (("panic", "panic|frantic|scream|alarm|terrif|shout"), ("angry", "angr|furious|annoy|irritat|stern|demand|snap"), ("sad", "sad|defeat|hurt|disappoint"), ("embarrassed", "embarrass|awkward|sheepish|caught"),
         ("shocked", "shock|surpris|stunned|disbelie|confus"), ("smug", "smug|sly|confiden|proud|triumph|deadpan|dry|sarcas"), ("worried", "worr|nervous|anxi|hesita|whisper|unsure|uneasy"), ("happy", "happ|cheer|warm|bright|relie|laugh|friendly|sweet|excited"), ("bored", "bored|flat|tired|monoton"), ("thinking", "think|curious|wonder|slow"))


def face(how: str, text: str, speaking: bool, n: int) -> str:
    for m, words in FACES:
        if re.search(words, how.lower()):
            return m
    if speaking:
        return "shocked" if text.endswith(("?!", "!")) else "thinking" if text.endswith("?") else "calm"
    return ("worried", "shocked", "thinking", "bored")[n % 4]      # the listener reacts too


INSTEAD = {"head": "brain", "bed": "solo", "split": "solo", "cards": "brain", "phone": "solo", "file": "two", "doc": "talk", "versus": "talk", "map": "line", "msg": "talk"}


def _repair(l: dict, brand: str) -> None:
    """A shot without its labels becomes a simpler shot: a good line is not thrown away for that."""
    need = {"head": 1, "bed": 1, "cards": 2, "phone": 1, "split": 2, "file": 2, "doc": 2, "versus": 2, "map": 2, "msg": 1}.get(l["view"], 0)
    if len([x for x in (l.get("items") or []) if str(x).strip()]) < need:
        l["view"] = INSTEAD[l["view"]]
    if brand == "cpf" and l.get("who") == "narr" and l["view"] in ("talk", "two"):      # the narrator is never seen
        l["view"] = "line"


def validate(s: dict, brand: str) -> dict:
    """Repair small slips, refuse anything that would look broken or claim an unsupported number."""
    if s.get("film"):      # an almost wordless film: worker/film.py owns the timing, the sound and the few words
        from . import film
        if s["film"].get("scene") not in film.TIMELINES:
            raise StoryError(f"unknown film {s['film'].get('scene')}")
        return s
    bad = []
    for k in ("slug", "title", "lines", "people"):
        if not s.get(k):
            raise StoryError(f"story has no {k}")
    s["slug"] = re.sub(r"[^a-z0-9]+", "-", s["slug"].lower()).strip("-")[:60]
    people, lines = s["people"], s["lines"]
    for p in people.values():      # a woman's voice never comes out of a beard
        if p.get("voice") in ("ntm_her", "ntm_friend", "cpf_buyer", "cpf_engineer"):
            p["beard"] = False
    if not 8 <= len(lines) <= 18:
        bad.append(f"{len(lines)} lines (needs 8-18)")
    for n, l in enumerate(lines):
        l["text"] = re.sub(r"\s+", " ", str(l.get("text", ""))).replace("*", "").strip()
        if not l["text"]:
            bad.append(f"line {n + 1} is empty")
        if len(l["text"].split()) > 22:
            bad.append(f"line {n + 1} is too long to say in one breath")
        if l.get("who") not in people and l.get("who") not in ("narr", "brain"):
            l["who"] = "narr"
        if l.get("view") not in VIEWS[brand]:
            l["view"] = {"ntm": "solo", "mot": "close"}.get(brand, "talk")
        if l.get("place") not in PLACES[brand]:
            l["place"] = next((x.get("place") for x in reversed(lines[:n]) if x.get("place") in PLACES[brand]), {"ntm": "livingroom", "mot": "hill"}.get(brand, "office"))
        _repair(l, brand)
        l["faces"] = {k: (v if v in MOODS else "calm") for k, v in (l.get("faces") or {}).items()}
        for k in {"two": ("a", "b"), "solo": (l.get("focus") or l["who"],), "dream": (l.get("focus") or "a",), "brain": ("brain",), "cards": ("brain",)}.get(l["view"], ()) if brand == "ntm" else ():
            if l["faces"].get(k, "calm") == "calm":      # a face that reacts, even when the writer forgot it
                l["faces"][k] = face(l.get("how", "") if k == l["who"] else "", l["text"], k == l["who"], n)
        if brand == "cpf":      # the split-flap board shows at most 8 characters
            if len(str((l.get("hud") or {}).get("value") or "")) > 8:
                l["hud"] = {}
            if l["view"] == "versus" and any(len(str(x).split("|", 1)[-1].strip()) > 8 for x in l.get("items") or []):
                l["view"] = "doc"      # a sheet of paper has room for longer values
        if brand == "cpf" and l["view"] in ("test", "line", "map", "file") and l.get("tone") not in ("good", "bad"):
            mark = f"{l.get('stamp') or ''} {l.get('big') or ''} {l['text']}".lower()
            l["tone"] = "bad" if re.search(r"crack|peel|fail|brittle|scrap|snap|wrong|reject|wet|broke|split|weak|shatter|missing|stopp|lost", mark) else "good" if l.get("stamp") else ""
        if l.get("phone") == "none":
            l["phone"] = ""
        l["items"] = [str(x)[:60] for x in (l.get("items") or [])]
        l["pause"] = min(1.0, max(0.05, float(l.get("pause") or 0.18)))
        if l["view"] == "quiz":
            l["pick"] = l.get("pick") if l.get("pick") in (1, 2) else 0
            if not l["pick"]:
                l["pause"] = 1.3      # time for the viewer to choose
        need = {"head": 1, "bed": 1, "cards": 2, "phone": 1, "title": 2, "check": 2, "split": 2, "doc": 2, "versus": 2, "list": 2, "map": 2, "msg": 1, "quiz": 2, "file": 2}.get(l["view"], 0)
        if len(l["items"]) < need:
            bad.append(f"line {n + 1} ({l['view']}) needs {need} items")
    if lines and lines[-1]["view"] not in ("end", "bye"):
        bad.append("the last line must use the end view")
    views = [l["view"] + str(l.get("art") or l.get("col") or l.get("from") or l.get("part") or l.get("at") or "") + ("!" if l.get("win") or l.get("slip") or l.get("reveal") else "") for l in lines]
    if len(set(views)) < {"ntm": 5, "mot": 6}.get(brand, 4):
        bad.append(f"only {len(set(views))} kinds of shot")
    if any(views[i] == views[i + 1] == views[i + 2] == views[i + 3] for i in range(len(views) - 3)):
        bad.append("four shots in a row look the same")
    words = sum(len(l["text"].split()) for l in lines)
    if not 45 <= words <= 135:
        bad.append(f"{words} words (needs 70-115)")
    if brand == "cpf":
        _check_numbers(s, bad)
        if not any("canpolymer" in l["text"].lower() for l in lines[-2:]):
            bad.append("the ending does not name CanPolymer")
    for n, l in enumerate(lines):
        if l["view"] == "list":
            subs = [x.split("|", 1)[1].strip().lower() for x in l["items"] if "|" in x]
            if len(subs) != len(set(subs)):
                bad.append(f"line {n + 1}: every row of the list needs its own reason")
    if brand == "cpf" and len(lines[-1]["text"].split()) < 6:
        bad.append("the last line must be one full natural sentence that names CanPolymer")
    if bad:
        raise StoryError("; ".join(bad))
    return s


def _check_numbers(s: dict, bad: list) -> None:
    """Totals are computed here, never trusted from the writer; spoken figures must exist in the facts or be computed."""
    known = set()
    for f in s.get("facts", []):
        known |= _numbers(f)
    for n, l in enumerate(s["lines"]):
        if l["view"] == "count":
            q = l.get("count") or {}
            try:
                times, each = int(q["times"]), float(q["each"])
            except (KeyError, TypeError, ValueError):
                bad.append(f"line {n + 1}: count needs times and each")
                continue
            if not 3 <= times <= 400 or each <= 0:
                bad.append(f"line {n + 1}: count must repeat 3 to 400 times (it adds up something that grows); use talk or versus for a single number")
            total = round(times * each, 2)
            q.update(times=times, each=int(each) if each == int(each) else each)
            known |= _numbers(f"{total:g}") | _numbers(f"{total:.0f}") | _numbers(str(times)) | _numbers(f"{each:g}")
            l["count"] = q
    for c in s.get("math", []):          # e.g. {"left": "0.58 + 0.05 + 0.02", "equals": "0.65"}
        expr = str(c.get("left", ""))
        if not re.fullmatch(r"[\d\s.+\-*/(),]+", expr):
            bad.append(f"unreadable sum: {expr[:40]}")
            continue
        try:
            val = eval(expr.replace(",", ""), {"__builtins__": {}})  # noqa: S307 - digits and + - * / ( ) only, checked above
        except Exception:  # noqa: BLE001
            bad.append(f"broken sum: {expr[:40]}")
            continue
        want = float(re.sub(r"[^\d.\-]", "", str(c.get("equals", "nan"))) or "nan")
        if not abs(val - want) <= max(0.011, abs(val) * 0.002):
            bad.append(f"wrong sum: {expr} is {val:g}, not {c.get('equals')}")
        known |= _numbers(expr) | _numbers(str(c.get("equals")))
    cents = {str(int(round(float(k) * 100))) for k in known if re.fullmatch(r"\.\d\d?", k)}
    known |= cents | {str(i) for i in range(0, 13)}
    for n, l in enumerate(s["lines"]):
        miss = _numbers(l["text"]) - known
        if miss:
            bad.append(f"line {n + 1} says {', '.join(sorted(miss))}, which is not in the facts")


# ------------------------------------------------------------------ voices
def _run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        raise StoryError(f"{Path(str(cmd[0])).name} failed: {(r.stderr or r.stdout)[-600:]}")
    return r.stdout


def cast(s: dict, brand: str, who: str) -> str:
    if who == "narr":
        return f"{brand}_narrator"
    if who == "brain":
        return "ntm_brain"
    v = (s["people"].get(who) or {}).get("voice", "")
    if v in VOICES and v.startswith(brand):
        return v
    return {"cpf": {"a": "cpf_buyer", "b": "cpf_rep"}, "ntm": {"a": "ntm_him", "b": "ntm_her"}, "mot": {"a": "mot_young", "b": "mot_coach"}}[brand].get(who, f"{brand}_narrator")


def _kokoro(jobs: list[dict], d: Path) -> None:
    from .pipeline import HF, NPX
    for j in jobs:
        txt = d / f"{j['id']}.txt"
        txt.write_text(j["say"], encoding="utf-8")
        voice, speed = j.get("kv") or VOICES[j["voice"]]
        _run([NPX, "--yes", HF, "tts", str(txt), "--voice", voice, "--speed", str(speed), "--output", str(d / f"{j['id']}.wav")], cwd=str(d), timeout=600)


def _qwen(jobs: list[dict], d: Path) -> None:
    """Expressive voices. Runs in its own Python environment so its packages can't disturb the worker's."""
    py = os.environ.get("QWEN_PY", "")
    if not py or not Path(py).exists():
        raise StoryError("Qwen voices are not set up here")
    (d / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not any(x in k for x in ("TOKEN", "GATEWAY", "SECRET"))}
    _run([py, str(ROOT / "worker" / "flow_say.py"), "episode", str(d)], env=env, timeout=5400)


def make_voices(s: dict, brand: str, d: Path) -> str:
    d.mkdir(parents=True, exist_ok=True)
    jobs = [{"id": f"{i:02d}", "say": spoken(l["text"]), "voice": cast(s, brand, l["who"]), "how": l.get("how", "")} for i, l in enumerate(s["lines"])]
    try:
        from .learning import voice as voice_reg
        default = voice_reg.engine(brand) if brand in voice_reg.DEFAULTS else "qwen"      # the channel's fixed primary voice
    except Exception:  # noqa: BLE001
        default = "qwen"
    engine = os.environ.get("STORY_VOICE", default)
    if engine == "qwen":
        try:
            _qwen(jobs, d)
            return "qwen"
        except Exception as e:  # noqa: BLE001 - never miss a video because the better voice is unavailable
            print("Qwen voices unavailable, using Kokoro:", " ".join(str(e).split())[-300:], flush=True)
    kv = None
    try:      # the channel's chosen Kokoro narrator (data/learning/<brand>/voice.json) speaks the narration
        from .learning import voice as voice_reg
        kv = voice_reg.kokoro(brand, VOICES.get(f"{brand}_narrator", ("bm_george", 1.0)))
        for j in jobs:
            if j["voice"] == f"{brand}_narrator":
                j["kv"] = kv
    except Exception:  # noqa: BLE001
        pass
    _kokoro(jobs, d)
    return f"kokoro:{kv[0]}" if kv else "kokoro"      # which Kokoro voice, so the learning engine can tell primary from backup


# ------------------------------------------------------------------ sound: voice + effects + quiet original music
def _load(p: Path) -> np.ndarray:
    x, sr = sf.read(str(p), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    return x if sr == SR else np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype("float32")


def music(total: float, mood: str, seed: int) -> np.ndarray:
    """A soft bed made from sine waves, so it is ours: 'tense' = low pulse + minor drone, 'playful' = plucks, 'warm' = slow chords."""
    n, rng = int(total * SR), np.random.default_rng(seed)
    t, y = np.arange(n) / SR, np.zeros(n, "float32")
    root = float(rng.choice([55.0, 58.27, 61.74, 65.41]))
    semis = lambda k: root * 2 ** (k / 12)

    def note(at, f, length, vol, attack=.008):
        i = int(at * SR)
        m = min(n - i, int(length * SR))
        if m <= 0:
            return
        q = np.arange(m) / SR
        env = np.minimum(1, q / attack) * np.exp(-q * 4.2 / length)
        y[i:i + m] += (vol * env * (np.sin(2 * np.pi * f * q) + .35 * np.sin(4 * np.pi * f * q) + .12 * np.sin(6 * np.pi * f * q))).astype("float32")
    if mood == "playful":
        beat, scale = .29, [12, 14, 16, 19, 21, 24, 26, 28]
        pat = [int(rng.integers(0, 8)) for _ in range(8)]
        for k in range(int(total / beat)):
            if k % 8 in (0, 2, 3, 5, 6):
                note(k * beat, semis(scale[(pat[k % 8] + (k // 16) % 2) % 8] + 12), .42, .16)
            if k % 4 == 0:
                note(k * beat, semis([0, 9, 5, 7][(k // 8) % 4]), .7, .30)
    elif mood == "drive":      # a pulse that grows: low notes first, then drums, then the lift near the end
        beat = float(rng.choice([.5, .52, .545]))
        prog = [[0, 8, 3, 10], [0, 3, 8, 10], [0, 10, 8, 3]][int(rng.integers(3))]
        for k in range(int(total / (beat / 2))):
            at, pos = k * beat / 2, k * beat / 2 / total
            ch = prog[int(at / (beat * 4)) % 4]
            note(at, semis(ch), .24, .20 + .10 * pos)
            if pos > .12:
                note(at, semis(ch + [24, 31, 27, 36][k % 4]), .5, .05 + .06 * pos)
            if k % 8 == 0:
                for q in (12, 19, 24):
                    note(at, semis(ch + q), beat * 4, .03 + .05 * pos)
            if pos > .25 and k % 2 == 0:
                m = int(.22 * SR)
                i = int(at * SR)
                j = min(len(y) - i, m)
                if j > 0:
                    q = np.arange(j) / SR
                    y[i:i + j] += (np.sin(2 * np.pi * (48 * q + 9 * (1 - np.exp(-q * 30)))) * np.exp(-q * 16) * (.30 + .35 * pos)).astype("float32")
            if pos > .45 and k % 4 == 2:
                i = int(at * SR)
                j = min(len(y) - i, int(.12 * SR))
                if j > 0:
                    y[i:i + j] += (rng.standard_normal(j) * np.exp(-np.arange(j) / SR * 38) * .10).astype("float32")
    elif mood == "warm":
        for k in range(int(total / 2.6) + 1):
            for iv in ([0, 7, 12, 16], [9, 12, 16, 21], [5, 12, 17, 21], [7, 14, 19, 23])[k % 4]:
                note(k * 2.6, semis(iv + 12), 3.4, .10, .35)
    else:
        y += (.10 * np.sin(2 * np.pi * root * t) * (.75 + .25 * np.sin(2 * np.pi * .11 * t)) + .05 * np.sin(2 * np.pi * semis(7) * t) + .04 * np.sin(2 * np.pi * semis(15) * t) * (.5 + .5 * np.sin(2 * np.pi * .07 * t))).astype("float32")
        beat = float(rng.choice([.46, .5, .54]))
        for k in range(int(total / beat)):
            if k % 4 in (0, 1):
                note(k * beat, root, .34, .34)
            if k % 8 == 6:
                note(k * beat, semis([27, 24, 26, 22][(k // 8) % 4]), 1.1, .07)
    fade = np.minimum(1, np.minimum(t / .6, (total - t) / 1.2)).clip(0, 1)
    return (y * fade / max(1e-6, float(np.abs(y).max()))).astype("float32")


HITS = {"quiz": ("whoosh", -.05, .35), "news": ("impact", 0, .25), "file": ("whoosh", -.1, .3), "title": ("impact", 0, .32), "doc": ("whoosh", -.1, .3), "versus": ("flaps", .95, .6), "cards": ("whoosh", -.05, .35), "count": ("truck", 0, .4), "end": ("whoosh", -.1, .3),
        "line": ("clank", 1.1, .4), "test": ("impact", 1.0, .4), "dream": ("whoosh", -.1, .35), "split": ("whoosh", -.05, .35), "list": ("whoosh", -.1, .25), "msg": ("whoosh", -.05, .25), "crowd": ("impact", 0, .25),
        "head": ("whoosh", -.1, .3), "bed": ("whoosh", -.1, .2), "brain": ("whoosh", -.1, .2)}


def mot_hits(l: dict, prev: dict, dur: float = 3.0) -> list:
    """Sounds for the stick man, timed to what the picture does (see VIEW in brand/story/mot.js)."""
    v = l["view"]
    if v == "fall":
        return [("impact", .77, .6)]
    if v == "wall":
        n = int(l.get("hits") or 2)
        beat = min(1.2, max(.35, (dur - 1.1) / n)) if l.get("win") else .62      # same sum as wallBeat in mot.js
        return [("impact", beat * (i + .6) - .1, .4) for i in range(n)] + ([("impact", beat * n - .1, .7)] if l.get("win") else [])
    if v == "chain":
        return [("clank", .4, .55)] if l.get("win") else [("clank", .1, .18)]
    if v == "pop" and l.get("out") != 0:
        return [("whoosh", 0, .45), ("impact", .2, .3)]
    if v == "lift":
        return [("clank", .35, .4)]
    if v == "bridge":
        return [("impact", .65, .4)] if l.get("part") == "lay" else [("whoosh", .4, .4)] if l.get("part") == "drop" else [("whoosh", -.08, .25)] if l.get("part") == "cross" else []
    if v in ("lamp", "hill") and l.get("reveal") or v == "seed" and l.get("part") in ("roots", "tree") or v == "door" and l.get("part") == "reveal":
        return [("whoosh", .3, .45)]      # the big pull back
    if v == "push" and l.get("slip"):
        return [("whoosh", 0, .4)]
    return [("whoosh", -.08, .28)] if v != prev["view"] and v in ("coach", "words", "summit", "bye", "end", "crowd", "run", "count") else []


def riser(sec: float = 1.2) -> np.ndarray:
    """A soft rising swell made here (no file): a sine glide and airy noise that grow, then stop on the cue."""
    n = int(sec * SR)
    k = np.linspace(0, 1, n, dtype="float64")
    tone = np.sin(2 * np.pi * np.cumsum(180 + 520 * k ** 2) / SR)
    air = np.convolve(np.random.default_rng(11).normal(0, 1, n), np.ones(9) / 9, "same")
    y = (tone * .5 + air * .35 * k) * k ** 2.2
    return (y / max(1e-9, float(np.abs(y).max())) * .9).astype("float32")


def mix(s: dict, brand: str, vdir: Path, out: Path) -> dict:
    lines, t, clips, loud = s["lines"], .12, [], []
    for i in range(len(lines)):      # how loud each line was spoken, so a whisper can stay quieter than a shout
        x = _load(vdir / f"{i:02d}.wav")
        lv = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, "same"))
        loud.append(20 * np.log10(float(np.sqrt((lv[lv > lv.max() * .1] ** 2).mean())) + 1e-9) if len(x) and lv.max() > 0 else -60.0)
    mid = float(np.median(loud))
    for i, l in enumerate(lines):
        src, dst = vdir / f"{i:02d}.wav", vdir / f"{i:02d}c.wav"
        fx = "highpass=f=380,lowpass=f=3300,acompressor=threshold=-20dB:ratio=4," if l.get("phone") == "hand" and brand == "cpf" else ""
        gain = -21 + .45 * max(-12, min(8, loud[i] - mid)) - loud[i]
        cut = "silenceremove=start_periods=1:start_threshold=-52dB:start_silence=0.05"
        _run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"aresample=48000,volume={gain:.2f}dB,{cut},afade=t=in:d=0.012,areverse,{cut},afade=t=in:d=0.05,areverse,{fx}alimiter=limit=0.8:level=false,aresample=48000", str(dst)])
        x = _load(dst)
        if len(x) < .15 * SR:
            raise StoryError(f"line {i + 1} has no voice")
        clips.append((t, x))
        t += len(x) / SR + max(.04, l["pause"] - .1)      # line endings keep 0.05 s of their own on each side
    total = round(t - lines[-1]["pause"] + 1.3, 2)
    n = int(total * SR)
    voice, fx = np.zeros(n, "float32"), np.zeros(n, "float32")

    def put(buf, at, x, v=1.0):
        i = max(0, int(at * SR))
        m = min(n - i, len(x))
        if m > 0:
            buf[i:i + m] += x[:m] * v
    for at, x in clips:
        put(voice, at, x)
    prev = None
    for i, l in enumerate(lines):
        at, hud = clips[i][0], (l.get("hud") or {}).get("value")
        if i == 0:
            put(fx, 0, _load(SFX / "impact.wav"), .35)
        elif brand == "mot":
            for f, off, v in mot_hits(l, lines[i - 1], (clips[i + 1][0] if i + 1 < len(clips) else total) - at):
                put(fx, at + off, _load(SFX / f"{f}.wav"), v)
            continue
        elif s.get("cine"):
            pass
        elif l["view"] in HITS and l["view"] != lines[i - 1]["view"]:
            f, off, v = HITS[l["view"]]
            put(fx, at + off, _load(SFX / f"{f}.wav"), v if not (f == "truck" and (l.get("count") or {}).get("item", "truck") != "truck") else .12)
        if hud and prev and hud != prev:
            put(fx, at - .1, _load(SFX / "flaps.wav"), .7)
        if l["view"] == "clock":
            put(fx, at, _load(SFX / "clock.wav")[: int((len(clips[i][1]) / SR + l["pause"]) * SR)], .5)
        prev = hud or prev
    if s.get("cine"):      # sound locked to the camera's cuts (whip = whoosh, smash = hit, a riser leads into the payoff light)
        from .cine import sounds
        for i, f, off, v in sounds(s["cine"]):
            put(fx, clips[i][0] + off, riser() if f == "riser" else _load(SFX / f"{f}.wav"), v)
    bed = music(total, s.get("music") or {"ntm": "playful", "mot": "drive"}.get(brand, "tense"), sum(map(ord, s["slug"])))
    room = np.convolve(np.random.default_rng(3).normal(0, 1, n), np.ones(24) / 24, "same")
    bed = bed + (.035 * room / max(1e-9, float(np.abs(room).std()))).astype("float32")      # room sound: pauses are never dead silent
    win = int(.12 * SR)
    level = np.convolve(np.abs(voice)[::64], np.ones(win // 64) / (win // 64), "same")
    duck = np.interp(np.arange(n), np.arange(len(level)) * 64, 1 - .55 * np.clip(level / .03, 0, 1))
    y = voice + fx + bed * duck.astype("float32") * (.085 if brand == "ntm" else .10)
    raw = out.with_name("mix-raw.wav")
    sf.write(str(raw), np.clip(y * .8, -1, 1), SR, subtype="PCM_16")
    _run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-ac", "2", "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(out)])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])      # land every episode on the same loudness
    if abs(lufs + 14) > .3:
        tmp = out.with_name("mix-level.wav")
        _run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-af", f"volume={-14 - lufs:.2f}dB,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "pcm_s16le", str(tmp)])
        shutil.move(str(tmp), str(out))
    return {"total": total, "lines": [{"who": l["who"], "say": l["text"], "s": round(clips[i][0], 3), "d": round(len(clips[i][1]) / SR, 3)} for i, l in enumerate(lines)]}


# ------------------------------------------------------------------ project
def footage(s: dict, brand: str) -> None:
    """Real footage for "clip" shots. Without a library (or a match) the shot becomes a normal drawn one."""
    from . import assets
    used = []
    for l in s["lines"]:
        if l["view"] != "clip":
            continue
        row = None
        try:
            row = assets.find(brand, l.get("query") or l.get("big") or "factory") or assets.usable(brand, video=s["slug"])
        except (Exception, SystemExit) as e:  # noqa: BLE001 - a library problem never stops a video
            print("footage:", type(e).__name__, str(e)[:120], flush=True)
        if row and row["file"] not in used:
            l["file"] = row["file"]
            used.append(row["file"])
        else:
            l["view"] = "talk"
    if used:
        s["description"] = s.get("description", "") + "\n\n" + assets.credits(used)


def build(s: dict, brand: str, timing: dict, narration: Path, proj: Path) -> None:
    a = proj / "assets"
    a.mkdir(parents=True, exist_ok=True)
    look = "film" if s.get("film") else brand
    for f in ("kit.js", f"{look}.js"):
        shutil.copy(KIT / f, a / f)
    shutil.copy(narration, a / "narration.wav")
    total, vid = timing["total"], ""
    bg = KIT / "pellets_bg.mp4"
    if brand == "cpf" and bg.exists():      # resin pellets behind the see-through cards
        # same resin pellets, a different colour mood each episode
        _run(["ffmpeg", "-v", "error", "-y", "-i", str(bg), "-an", "-vf", f"hue=h={(0, 24, -28, 60, 180)[int(s.get('theme') or 0) % 5]}", "-c:v", "libx264", "-crf", "20", "-g", "30", "-pix_fmt", "yuv420p", str(a / "bg.mp4")])
        vid = f'<video id="bg" class="clip" src="assets/bg.mp4" data-start="0" data-duration="{min(total, 41.5):.2f}" data-track-index="9" muted playsinline style="position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:0"></video>'
    from .assets import LIB
    for i, l in enumerate(s["lines"]):
        if l.get("view") == "clip" and l.get("file"):
            at = timing["lines"][i]["s"] - .1
            end = timing["lines"][i + 1]["s"] - .1 if i + 1 < len(timing["lines"]) else total
            _run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "3", "-i", str(LIB / l["file"]), "-t", f"{end - at:.2f}", "-an", "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30", "-c:v", "libx264", "-crf", "20", "-g", "30", str(a / f"clip{i}.mp4")])
            vid += f'<video id="clip{i}" class="clip" src="assets/clip{i}.mp4" data-start="{max(0, at):.3f}" data-duration="{end - max(0, at):.3f}" data-track-index="{50 + i}" muted playsinline style="position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:1"></video>'
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    (proj / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","assets":"assets"}}', encoding="utf-8")
    (proj / "index.html").write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:1080px;height:1920px;overflow:hidden;background:#000}}#root{{position:relative;width:1080px;height:1920px;overflow:hidden}}#cv{{position:absolute;left:0;top:0;z-index:9}}
.f{{position:absolute;left:0;top:0;opacity:0.001;font-size:8px}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
{vid}<canvas id="cv" width="1080" height="1920"></canvas>
<span class="f" style="font-family:Oswald;font-weight:700" data-layout-ignore>a</span><span class="f" style="font-family:Montserrat;font-weight:800" data-layout-ignore>a</span>
<audio id="narration" class="clip" src="assets/narration.wav" data-start="0" data-duration="{total}" data-track-index="4" data-volume="1" data-audio-group="voiceover"></audio>
</div>
<script>const LINES={js(timing["lines"])};const STORY={js(s)};</script>
<script src="assets/{look}.js"></script><script src="assets/kit.js"></script>
<script>const tl=gsap.timeline({{paused:true}}),clk={{t:0}};tl.to(clk,{{t:{total},duration:{total},ease:"none",onUpdate:()=>paint(tl.time())}},0);window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;</script>
</body></html>''', encoding="utf-8")


def looks_ok(video: Path, timing: dict) -> dict:
    """Automatic picture check: every shot must show something, and neighbouring shots must not be the same picture."""
    import io
    from PIL import Image
    pics = []
    for l in timing["lines"]:
        at = l["s"] + min(1.6, l["d"] * .7)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=90:160", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
        pics.append(np.asarray(Image.open(io.BytesIO(r.stdout)).convert("RGB"), dtype="float32"))
    dark = float(np.mean([p.mean() for p in pics])) < 60      # the black line style changes fewer pixels per shot
    flat = [i + 1 for i, p in enumerate(pics) if p[:105].std() < 9]
    if flat:
        raise StoryError(f"shot {flat} is almost empty")
    diff = [float(np.abs(a - b).mean()) for a, b in zip(pics, pics[1:])]
    if sum(d > (5 if dark else 12) for d in diff) < len(diff) * .5:
        raise StoryError("too many shots look the same")
    return {"shots": len(pics), "shot_change": round(float(np.mean(diff)), 1)}


def make(s: dict, brand: str, d: Path) -> dict:
    """Story -> d/final.mp4 (before the shared QA in pipeline.run_job). Raises if any check fails."""
    from .pipeline import HF, NPX
    if s.get("film"):
        from . import film
        return film.make(s, brand, d)
    (d / "voice").mkdir(parents=True, exist_ok=True)
    if brand == "ntm" and not s.get("cine"):      # the cinematographer: a camera move, transition and effect per line
        from . import cine
        s["cine"] = cine.plan(s, brand)
        cine.remember(s, brand)
    engine = make_voices(s, brand, d / "voice")
    timing = mix(s, brand, d / "voice", d / "narration.wav")
    (d / "timing.json").write_text(json.dumps(timing, indent=1), encoding="utf-8")
    shutil.rmtree(d / "project", ignore_errors=True)
    footage(s, brand)
    (d / "script.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    build(s, brand, timing, d / "narration.wav", d / "project")
    _run([NPX, "--yes", HF, "check", "--json"], cwd=str(d / "project"), timeout=900)
    _run([NPX, "--yes", HF, "render", *(["--fps", "60"] if brand in ("mot", "ntm") else []), "--output", str(d / "final.mp4")], cwd=str(d / "project"), timeout=3600)
    return {"voice_engine": engine, **looks_ok(d / "final.mp4", timing)}


if __name__ == "__main__":      # python -m worker.story <brand> <story.json> <folder>: voices + project, no render
    brand_, src_, dir_ = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    st = validate(json.loads(src_.read_text(encoding="utf-8")), brand_)
    eng = make_voices(st, brand_, dir_ / "voice")
    tm = mix(st, brand_, dir_ / "voice", dir_ / "narration.wav")
    build(st, brand_, tm, dir_ / "narration.wav", dir_ / "project")
    print(eng, tm["total"], "s", [x["s"] for x in tm["lines"]])

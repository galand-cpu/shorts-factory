"""ONE-OFF PILOT (owner approved 2026-12-31): can Gemini's free video understanding study successful videos in depth, and
how accurate is it against what our own tools measured?  Runs once in GitHub Actions on branch gemini-pilot; writes only
an artifact (pilot-out/). Never commits, never touches production files.

- Competitor breakouts and our own published videos: passed as PUBLIC YouTube URLs (Google's documented feature; nothing
  is downloaded by us).
- Creative Commons references: downloaded from Wikimedia Commons / Internet Archive (their licences allow it), uploaded
  to the Gemini Files API, deleted from Gemini and from disk right after.
- Quota protection: a pinned model that the script writers never use (they use gemini-flash-latest, gemini-flash-lite-latest,
  Gemma); at most MAX_REQUESTS; the pilot stops at the first 429 (limit reached). Free key, project without billing.
- Copyright: the prompt asks for craft techniques only, at most 12 words of quoted speech, and never who a voice belongs to.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://generativelanguage.googleapis.com"
WRITER_MODELS = {"gemini-flash-latest", "gemini-flash-lite-latest"}
PREFER = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-pro"]
MAX_REQUESTS = 40
OUT = Path("pilot-out")
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
S, N, B, I = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "BOOLEAN"}, {"type": "INTEGER"}


def obj(props: dict, req: list | None = None) -> dict:
    return {"type": "OBJECT", "properties": props, "required": req or list(props)}


SCHEMA = obj({
    "duration_s": N,
    "hook": obj({"first_spoken_words": S, "first_words_at_s": N, "on_screen_first_3s": S, "text_on_screen_in_first_frame": B,
                 "hook_type": S, "why_it_hooks": S}),
    "story": obj({"structure": S, "beats": {"type": "ARRAY", "items": obj({"t": N, "beat": S})}, "ending": S, "call_to_action": B}),
    "narration": obj({"has_narration": B, "voice_description": S, "delivery": S, "words_per_minute_estimate": N, "pauses": S}),
    "visuals": obj({"style": S, "animation": S, "colour": S, "characters": S, "on_screen_text_share_estimate": N, "still_share_estimate": N}),
    "editing": obj({"hard_cuts_count": I, "picture_changes_per_minute": N, "scene_changes_s": {"type": "ARRAY", "items": N}, "rhythm": S}),
    "sound": obj({"music_present": B, "music_share_estimate": N, "music_enters_s": N, "music_mood": S,
                  "sound_effects": {"type": "ARRAY", "items": obj({"t": N, "what": S})}, "atmosphere": S}),
    "techniques": {"type": "ARRAY", "items": obj({"technique": S, "where_s": N, "why_it_works": S})},
    "confidence": S,
})

PROMPT = """You are a film editor studying HOW this video is made, so that a different creator can learn the craft and make
ORIGINAL work. Watch and listen to the whole video and answer in the JSON schema.
Rules: describe techniques, never reproduce the content. Quote at most 12 words of speech (first_spoken_words only).
Do not transcribe. Do not say whose voice it is or name any voice actor; describe the voice only (e.g. "warm adult male, fast").
Times are seconds from the start. hard_cuts_count = instant cuts between shots; picture_changes_per_minute also counts
animated scene changes. Shares are 0-1 of the running time. music_enters_s = -1 if there is no music. If you are unsure of a
value, give your best estimate and lower 'confidence' (high / medium / low) - never invent details you did not see or hear."""


def call(method: str, url: str, body=None, headers=None, raw: bytes | None = None, timeout=600):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    h = {"x-goog-api-key": KEY, **({"Content-Type": "application/json"} if body is not None else {}), **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.headers, r.read()


class Limit(Exception):
    pass


def pick_model() -> str:
    _, b = call("GET", f"{API}/v1beta/models?pageSize=1000")
    names = {m["name"].split("/", 1)[1] for m in json.loads(b)["models"] if "generateContent" in m.get("supportedGenerationMethods", [])}
    for m in PREFER:
        if m in names and m not in WRITER_MODELS:
            return m
    raise SystemExit("no pinned video model outside the writers' chain is available - pilot stopped (nothing spent)")


def upload(path: Path, mime: str) -> dict:
    size = path.stat().st_size
    h, _ = call("POST", f"{API}/upload/v1beta/files", {"file": {"display_name": path.name}},
                {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                 "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": mime})
    _, b = call("POST", h["X-Goog-Upload-URL"], raw=path.read_bytes(),
                headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize", "Content-Length": str(size)}, timeout=1200)
    f = json.loads(b)["file"]
    for _ in range(120):                                  # wait until Gemini has processed the video
        if f.get("state") == "ACTIVE":
            return f
        if f.get("state") == "FAILED":
            raise RuntimeError("Gemini could not process the file")
        time.sleep(5)
        _, b = call("GET", f"{API}/v1beta/{f['name']}")
        f = json.loads(b)
    raise RuntimeError("file still processing after 10 minutes")


def ask(model: str, part: dict, long: bool) -> tuple[dict, dict]:
    body = {"contents": [{"parts": [part, {"text": PROMPT}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", "responseSchema": SCHEMA,
                                 **({"mediaResolution": "MEDIA_RESOLUTION_LOW"} if long else {})}}
    try:
        _, b = call("POST", f"{API}/v1beta/models/{model}:generateContent", body)
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:400]
        if e.code in (402, 429):       # 402 = no free quota / credits: stop at once, never retry
            raise Limit(f"HTTP {e.code}: {msg}")
        raise RuntimeError(f"HTTP {e.code}: {msg}")
    d = json.loads(b)
    txt = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
    return json.loads(txt), d.get("usageMetadata", {})


def main() -> None:
    if not KEY:
        raise SystemExit("no GEMINI_API_KEY")
    OUT.mkdir(exist_ok=True)
    inp = json.loads(Path("pilot/inputs.json").read_text(encoding="utf-8"))
    model = pick_model()
    print("model:", model, "(the writers use", ", ".join(sorted(WRITER_MODELS)), "+ Gemma)", flush=True)
    items = [("competitor", x) for x in inp["competitors"]] + [("own", x) for x in inp["own"]] + [("cc", x) for x in inp["cc"]]
    done, used, stopped = [], 0, None
    for n, (kind, x) in enumerate(items):
        if used >= MAX_REQUESTS:
            stopped = f"request cap {MAX_REQUESTS} reached"
            break
        secs = x.get("seconds") or (x.get("measured") or {}).get("duration_s") or 0
        long = secs > 300
        rec = {"kind": kind, **{k: x.get(k) for k in ("brand", "title", "url", "creator", "why", "ratio", "views", "normal", "age_days", "subs", "seconds")},
               "measured": x.get("measured"), "measured_by": x.get("source")}
        tmp, fobj, t0 = None, None, time.time()
        try:
            if kind == "cc":
                tmp = Path(f"/tmp/cc-{n}{Path(x['url'].split('?')[0]).suffix or '.mp4'}")
                with urllib.request.urlopen(urllib.request.Request(x["url"], headers={"User-Agent": "video-research-pilot/1.0 (licence-checked CC study)"}), timeout=600) as r, open(tmp, "wb") as fh:
                    got = 0
                    while chunk := r.read(1 << 20):
                        got += len(chunk)
                        if got > 1 << 30:
                            raise RuntimeError("file over 1 GB - skipped")
                        fh.write(chunk)
                fobj = upload(tmp, "video/webm" if tmp.suffix == ".webm" else "video/mp4")
                part = {"file_data": {"mime_type": fobj["mimeType"], "file_uri": fobj["uri"]}}
            else:
                part = {"file_data": {"file_uri": x["url"]}}
            used += 1
            rec["gemini"], rec["usage"] = ask(model, part, long)
        except urllib.error.HTTPError as e:
            rec["error"] = f"HTTP {e.code} at upload: {e.read().decode(errors='replace')[:300]}"
            if e.code in (402, 429):
                stopped = "Gemini refused the upload (free limit or no credits) - pilot stopped at once"
        except Limit as e:
            rec["error"] = f"limit reached: {str(e)[:300]}"
            stopped = "Gemini refused (free limit or no credits) - pilot stopped at once"
        except Exception as e:  # noqa: BLE001 - recorded, the pilot goes on
            rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        finally:
            if fobj:
                try:
                    call("DELETE", f"{API}/v1beta/{fobj['name']}")
                    rec["gemini_file_deleted"] = True
                except Exception:  # noqa: BLE001 - Gemini deletes uploads by itself after 48 h
                    rec["gemini_file_deleted"] = "auto-deleted by Gemini within 48 h"
            if tmp and tmp.exists():
                tmp.unlink()
                rec["local_file_deleted"] = True
        rec["seconds_taken"] = round(time.time() - t0)
        done.append(rec)
        (OUT / "results.json").write_text(json.dumps({"model": model, "requests": used, "stopped": stopped, "items": done}, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{n + 1}/{len(items)} {kind} {x['brand']} {str(x.get('title'))[:50]!r}: {'ok' if 'gemini' in rec else rec.get('error', '')[:120]} "
              f"({rec['seconds_taken']} s, tokens {rec.get('usage', {}).get('totalTokenCount')})", flush=True)
        if stopped:
            break
        time.sleep(60 if long else 20)                    # stay well under the free per-minute limits
    print("DONE", used, "requests;", stopped or "all items attempted", flush=True)


if __name__ == "__main__":
    sys.exit(main())

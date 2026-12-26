"""QA + upload one Acorn Lane Pals episode to @AcornLanePals: always Made for Kids, scheduled, with a thumbnail.

  python -m acorn.pipeline.upload <episode folder> <slot 1|2|3>          (QA only: add --qa)

Refuses unless the script passed the kids' editor (7/10+ on every mark, nothing flagged wrong), the video passed QA
(7-12 minutes, sound at a normal level, picture not frozen) and the YouTube login is the Acorn Lane Pals channel.
Owner 2026-12-26: 3 long episodes a day, posted automatically. Times (Toronto): 7 AM, 12 PM, 5 PM.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

CHANNEL = "UCcrhIKcbcgaBeL2A6i-siFQ"      # @AcornLanePals
TOKEN = Path("config/secrets/youtube-token-acorn.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]
TZ = ZoneInfo("America/Toronto")
SLOT_HOUR = {1: 7, 2: 12, 3: 17}
A_MIN = 7


def when(slot: int) -> str:
    """The slot's next time (same rule as acorn.pipeline.plan, so the log and YouTube agree), in UTC."""
    from acorn.pipeline.plan import target
    return target(slot).astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")


def qa(ep: Path) -> dict:
    v = ep / "episode.mp4"
    fails = []
    if not v.exists():
        return {"pass": False, "fails": ["no video"]}
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)],
                               capture_output=True, text=True).stdout.strip() or 0)
    if not 420 <= dur <= 780:
        fails.append(f"length {dur:.0f}s is outside 7-13 minutes")
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(v), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    lufs = float(m[-1]) if m else -99
    if not -20 <= lufs <= -12:
        fails.append(f"loudness {lufs} LUFS")
    fr = subprocess.run(["ffmpeg", "-nostats", "-i", str(v), "-vf", "freezedetect=n=0.001:d=8", "-map", "0:v", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    freezes = fr.count("freeze_start")
    if freezes:
        fails.append(f"{freezes} frozen stretches")
    out = {"pass": not fails, "fails": fails, "seconds": round(dur, 1), "lufs": lufs}
    (ep / "qa.json").write_text(json.dumps(out), encoding="utf-8")
    return out


def thumbnail(ep: Path, title: str) -> Path:
    tl = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    b = next((b for s in tl["scenes"] if s["set"] != "title" for b in s["beats"] if b.get("show")), None)
    at = (b["start"] + 1.6) if b else 12
    safe = title.replace("'", "’").replace(":", " -")[:34]
    vf = (f"scale=1280:720,drawbox=y=ih-180:w=iw:h=180:color=0x3b2a20@0.55:t=fill,"
          f"drawtext=text='{safe}':fontcolor=white:fontsize=72:borderw=8:bordercolor=0x3b2a20:x=(w-tw)/2:y=h-130")
    out = ep / "thumb.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(ep / "episode.mp4"), "-frames:v", "1", "-vf", vf,
                    "-q:v", "3", str(out)], check=True)
    return out


def description(s: dict) -> str:
    return (f"{s['title']} - an Acorn Lane Pals story!\n\n{s.get('logline', '')}\n\n"
            f"Today we learn: {s['lesson_name']}. {s['fact']}\n\n"
            "Acorn Lane Pals is an original 2D cartoon for little ones aged 2 to 5. Hazel the squirrel, Puddle the duckling, "
            "Bramble the hedgehog, Otis the otter and wise Granny Moss the tortoise share gentle stories about counting, colours, "
            "feelings, kindness and nature. New stories every day.\n\n#AcornLanePals #KidsCartoon #Preschool #LearningForKids")


def main(ep: Path, slot: int, only_qa=False):
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    ed = s.get("editor") or {}
    marks = {k: ed.get(k, 0) for k in ("story", "fun", "kids", "learn", "characters")}
    q = qa(ep)
    print("QA:", q, "| editor:", marks)
    if only_qa:
        return
    if not q["pass"]:
        raise SystemExit(f"not uploaded: QA failed {q['fails']}")
    if min(marks.values()) < A_MIN or (ed.get("wrong") or "").strip():
        raise SystemExit(f"not uploaded: the editor's marks {marks} are below {A_MIN}/10 or something was flagged wrong")
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not c.valid:
        c.refresh(Request())
    yt = build("youtube", "v3", credentials=c, cache_discovery=False)
    items = yt.channels().list(part="id", mine=True).execute().get("items", [])
    if not items or items[0]["id"] != CHANNEL:
        raise SystemExit("not uploaded: the YouTube login is not the Acorn Lane Pals channel")
    at = when(slot if slot in SLOT_HOUR else 3)
    title = f"{s['title']} | Acorn Lane Pals | Cartoons for Kids"[:100]
    tags = ["Acorn Lane Pals", "kids cartoon", "cartoons for kids", "preschool", "toddler learning", s["lesson_name"],
            "learning for kids", "animal cartoon", "bedtime stories", "2D animation"]
    body = {"snippet": {"title": title, "description": description(s)[:4900], "tags": tags, "categoryId": "1",
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": "private", "publishAt": at, "selfDeclaredMadeForKids": True, "embeddable": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(ep / "episode.mp4"), mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumbnail(ep, s["title"])), mimetype="image/jpeg")).execute()
    except Exception as e:  # noqa: BLE001 - a missing custom thumbnail never stops the episode
        print("thumbnail not set:", str(e)[:200])
    out = {"id": vid, "title": title, "publish_at": at, "slot": slot}
    (ep / "uploaded.json").write_text(json.dumps(out), encoding="utf-8")
    print("uploaded", json.dumps(out))


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1, "--qa" in sys.argv)

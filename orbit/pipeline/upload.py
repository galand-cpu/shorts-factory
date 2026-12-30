"""Upload a finished Little Orbit episode and its Shorts to @LittleOrbitCrew, always Made for Kids, scheduled.

  python -m orbit.pipeline.upload <episode folder> <folder with short-*.mp4>

Refuses unless: the episode passed QA (qa.json pass), the script passed the A+ editor (7/10+ on every mark, recorded
in script.json), and the YouTube login belongs to the Little Orbit channel. Owner 2026-12-23: post automatically.
Times (Toronto): Short 1 at 12:00, the episode at 17:00, Short 2 at 19:00, on the next day those times are free."""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

CHANNEL = "UCdgS_2Qhu6188cmdnrwB4xg"      # @LittleOrbitCrew
TOKEN = Path("config/secrets/youtube-token-orbit.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]
TZ = ZoneInfo("America/Toronto")
A_MIN = 7


def creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not c.valid:
        c.refresh(Request())
    return c


EPISODE_HOUR = {"first": 17, "second": 10}      # 2 long episodes a day: 5 PM (with the 2 Shorts at noon and 7 PM) and 10 AM


def when(hour: int) -> str:
    """The next time at this Toronto hour that is at least 90 minutes away, in UTC."""
    now = datetime.now(TZ)
    t = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    while t < now + timedelta(minutes=90):
        t += timedelta(days=1)
    return t.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")


def thumbnail(ep: Path, title: str) -> Path:
    """A frame of the crew at the mission place with the episode title in the show's font."""
    T = json.loads((ep / 'assets' / 'timing.json').read_text(encoding='utf-8'))
    s = next((x for x in T['shots'] if x['kind'] == 'talk' and x.get('set') not in (None, 'station')), T['shots'][1])
    at = s['start'] + 2.2      # the establishing wide of the mission place
    font = (ep / 'assets' / 'fonts' / 'orbit.ttf').as_posix().replace(':', '\\:')
    safe = title.replace("'", "’").replace(':', ' -')[:38]
    out = ep / 'thumb.jpg'
    vf = (f"scale=1280:720,drawbox=y=ih-210:w=iw:h=210:color=0x0b1040@0.55:t=fill,"
          f"drawtext=fontfile='{font}':text='{safe}':fontcolor=white:fontsize=78:borderw=8:bordercolor=0x16205a:x=(w-tw)/2:y=h-150,"
          f"drawtext=fontfile='{font}':text='LITTLE ORBIT':fontcolor=0xffd23f:fontsize=58:borderw=7:bordercolor=0x16205a:x=40:y=30")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{at:.2f}", '-i', str(ep / 'final.mp4'), '-frames:v', '1', '-vf', vf, '-q:v', '3', str(out)], check=True)
    return out


def put(yt, video: Path, title: str, desc: str, tags: list, at: str, thumb: Path | None = None) -> dict:
    from googleapiclient.http import MediaFileUpload
    body = {"snippet": {"title": title[:100], "description": desc[:4900], "tags": tags[:15], "categoryId": "1", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": "private", "publishAt": at, "selfDeclaredMadeForKids": True, "embeddable": True}}
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if thumb:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
        except Exception as e:  # noqa: BLE001 - a missing custom thumbnail never stops the episode
            print("thumbnail not set:", str(e)[:200])
    st = resp.get("status", {})
    print(f"uploaded {vid} '{title}' public at {at}, made for kids: {st.get('selfDeclaredMadeForKids')}")
    return {"id": vid, "title": title, "publish_at": at}


def description(sc: dict, short: bool = False) -> str:
    g = sc.get('guest') or {}
    lead = ' and '.join(x.title() for x in sc.get('lead') or [])
    head = (f"{sc['title']} - a Little Orbit {'moment' if short else 'adventure'}!\n\n" + (sc.get('logline') or '') +
            f"\n\nToday {lead} lead{'s' if len(sc.get('lead') or []) == 1 else ''} the mission" + (f" with a new friend, {g.get('name', '').title()}" if g.get('name') else '') + ".")
    return (head + f"\n\nWhat we learn: {sc.get('idea', '')}\nOrbit Fact: {sc.get('fact', '')}\n\n"
            "Little Orbit is an original 3D cartoon for kids aged 3-10: Captain Zoomi, Kiko, Tumble, Pip, Bolt, Professor Hoot and Dot "
            "fly the Star Hopper on missions to help new friends, play guessing games and sing along.\n\n#LittleOrbit #KidsCartoon #LearningForKids")


if __name__ == '__main__':
    ep, shorts_dir = Path(sys.argv[1]), Path(sys.argv[2])
    qa = json.loads((ep / 'qa.json').read_text())
    sc = json.loads((ep / 'script.json').read_text(encoding='utf-8'))
    ed = sc.get('editor') or {}
    marks = {k: ed.get(k, 0) for k in ('story', 'fun', 'kids', 'learn', 'characters')}
    if not qa.get('pass'):
        raise SystemExit(f"not uploaded: QA failed {qa.get('fails')}")
    if min(marks.values()) < A_MIN:
        raise SystemExit(f"not uploaded: the editor's marks {marks} are below {A_MIN}/10")
    from worker.learning import av      # owner 2026-12-30: nothing goes up without a passed look-and-sound grade
    ok, why = av.passed_file(ep / 'av.json')
    if not ok:
        raise SystemExit(f"not uploaded: {why}")
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=creds(), cache_discovery=False)
    items = yt.channels().list(part="id", mine=True).execute().get("items", [])
    if not items or items[0]["id"] != CHANNEL:
        raise SystemExit("not uploaded: the YouTube login is not the Little Orbit channel")
    tags = ["Little Orbit", "kids cartoon", "cartoons for kids", "learning for kids", "preschool", sc.get('place', ''), "3D animation", "kids songs", "science for kids"]
    out = {"episode": put(yt, ep / 'final.mp4', f"{sc['title']} | Little Orbit", description(sc), tags, when(EPISODE_HOUR[os.environ.get("ORBIT_SLOT", "first")]), thumbnail(ep, sc['title']))}
    meta = {x['kind']: x for x in json.loads((ep / 'shorts.json').read_text()) } if (ep / 'shorts.json').exists() else {}
    for kind, hour in (('game', 12), ('song', 19)):
        f = next(shorts_dir.rglob(f"short-{kind}.mp4"), None)
        if f and not av.passed_file(f.with_suffix('.av.json'))[0]:
            print(f"Short {kind} not uploaded: {av.passed_file(f.with_suffix('.av.json'))[1]}")
            f = None
        if f:
            if not meta:
                meta = {x['kind']: x for x in json.loads(next(shorts_dir.rglob('shorts.json')).read_text())}
            t = meta.get(kind, {}).get('title') or f"{sc['title']} | Little Orbit"
            out[kind] = put(yt, f, (t + " #shorts")[:100], description(sc, True), tags + ["shorts"], when(hour))
    (ep / 'uploaded.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))

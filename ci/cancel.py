"""Cancel scheduled (not yet public) videos so they stay PRIVATE - nothing is deleted, and each one can be made public
again in YouTube Studio. The freed slot is remade by the next run of that channel.
Run by .github/workflows/cancel-videos.yml:  python -m ci.cancel ntm:VIDEOID acorn:VIDEOID ...
A video that is already public is refused (owner 2026-12-30: scrap only the unpublished ones).
Move instead of cancel:  python -m ci.cancel --at 2026-12-31T00:00:00Z ntm:VIDEOID   (owner 2026-12-30: "move it to 7 pm tonight")."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _extra_logins() -> None:
    """Same as ci/run.py: the newer channels' logins travel inside worker.env (YT_TOKEN_<BRAND>_B64). Kept here so this
    small workflow needs no factory packages."""
    import base64
    env = ROOT / "config" / "secrets" / "worker.env"
    if not env.exists():
        return
    for ln in env.read_text(encoding="utf-8").splitlines():
        for brand in ("mot", "lab", "tmrw"):
            out = ROOT / "config" / "secrets" / f"youtube-token-{brand}.json"
            if ln.startswith(f"YT_TOKEN_{brand.upper()}_B64=") and not out.exists():
                out.write_bytes(base64.b64decode(ln.split("=", 1)[1].strip()))


def _mark_job(vid: str) -> None:
    for p in (ROOT / "output").glob("*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j.get("youtube_id") == vid:
            j.update(privacy="private", publish_at="", cancelled=True)
            for k in ("ig_status", "fb_status"):
                if j.get(k) == "waiting":
                    j[k] = "cancelled"
            p.write_text(json.dumps(j, indent=2), encoding="utf-8")


def _mark_kids(brand: str, vid: str) -> None:
    f = ROOT / brand / "history.json"
    log = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    for h in log:
        ids = [h.get("youtube"), h.get("short")] if brand == "acorn" else list((h.get("youtube") or {}).values())
        if vid in ids:
            h.setdefault("cancelled", []).append(vid)
    f.write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")


def _move_job(vid: str, at: str) -> None:
    from zoneinfo import ZoneInfo
    for p in (ROOT / "output").glob("*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j.get("youtube_id") == vid:
            j["publish_at"] = at
            for k in ("ig_due", "fb_due"):      # Instagram/Facebook follow the YouTube time
                if j.get(k):
                    j[k] = at
            if j.get("slot"):      # the posting-time learner credits the views to the new hour
                j["slot"] = datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone(ZoneInfo("America/Toronto")).strftime("%H:00")
            p.write_text(json.dumps(j, indent=2), encoding="utf-8")


def move(brand: str, vid: str, at: str) -> str:
    from googleapiclient.discovery import build
    from worker import youtube
    when = datetime.fromisoformat(at.replace("Z", "+00:00"))
    if when <= datetime.now(timezone.utc):
        return f"{brand} {vid}: new time {at} is in the past - nothing done"
    yt = build("youtube", "v3", credentials=youtube._creds(brand), cache_discovery=False)
    cur = yt.videos().list(part="status,snippet", id=vid).execute().get("items", [])
    if not cur:
        return f"{brand} {vid}: not found on this channel - nothing done"
    st = cur[0]["status"]
    if st.get("privacyStatus") == "public":
        return f"{brand} {vid}: already PUBLIC - left alone"
    if not st.get("publishAt"):
        return f"{brand} {vid}: not scheduled (cancelled or never scheduled) - left alone"
    youtube.move_scheduled(vid, brand, at)
    if brand not in ("acorn", "orbit"):
        _move_job(vid, at)
    return f"{brand} {vid}: moved from {st['publishAt']} to {at} ('{cur[0]['snippet']['title'][:60]}')"


def cancel(brand: str, vid: str) -> str:
    from googleapiclient.discovery import build
    from worker import youtube
    yt = build("youtube", "v3", credentials=youtube._creds(brand), cache_discovery=False)
    cur = yt.videos().list(part="status,snippet", id=vid).execute().get("items", [])
    if not cur:
        return f"{brand} {vid}: not found on this channel - nothing done"
    st = cur[0]["status"]
    if st.get("privacyStatus") == "public":
        return f"{brand} {vid}: already PUBLIC - left alone"
    at = st.get("publishAt")
    if at and datetime.fromisoformat(at.replace("Z", "+00:00")) <= datetime.now(timezone.utc):
        return f"{brand} {vid}: its publish time has passed - left alone"
    youtube.cancel_scheduled(vid, brand)
    (_mark_kids if brand in ("acorn", "orbit") else lambda b, v: _mark_job(v))(brand, vid)
    return f"{brand} {vid}: cancelled, stays private ('{cur[0]['snippet']['title'][:60]}')"


if __name__ == "__main__":
    _extra_logins()
    bad, args, at = 0, sys.argv[1:], ""
    if args[:1] == ["--at"]:
        at, args = args[1], args[2:]
    for arg in " ".join(args).replace(",", " ").split():
        brand, _, vid = arg.partition(":")
        try:
            print(move(brand.strip(), vid.strip(), at) if at else cancel(brand.strip(), vid.strip()), flush=True)
        except Exception as e:  # noqa: BLE001
            bad += 1
            print(f"{brand} {vid}: FAILED {type(e).__name__}: {str(e)[:200]}", flush=True)
    sys.exit(1 if bad else 0)

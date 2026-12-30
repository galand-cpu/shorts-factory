"""Cancel scheduled (not yet public) videos so they stay PRIVATE - nothing is deleted, and each one can be made public
again in YouTube Studio. The freed slot is remade by the next run of that channel.
Run by .github/workflows/cancel-videos.yml:  python -m ci.cancel ntm:VIDEOID acorn:VIDEOID ...
A video that is already public is refused (owner 2026-12-30: scrap only the unpublished ones)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _mark_job(vid: str) -> None:
    from worker import pipeline
    for p in pipeline.OUTPUT.glob("*/job.json"):
        j = pipeline.load_job(p.parent.name)
        if j and j.get("youtube_id") == vid:
            j.update(privacy="private", publish_at="", cancelled=True)
            for k in ("ig_status", "fb_status"):
                if j.get(k) == "waiting":
                    j[k] = "cancelled"
            pipeline.save_job(j)


def _mark_kids(brand: str, vid: str) -> None:
    f = ROOT / brand / "history.json"
    log = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    for h in log:
        ids = [h.get("youtube"), h.get("short")] if brand == "acorn" else list((h.get("youtube") or {}).values())
        if vid in ids:
            h.setdefault("cancelled", []).append(vid)
    f.write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")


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
    from ci import run
    run._extra_logins()
    bad = 0
    for arg in " ".join(sys.argv[1:]).replace(",", " ").split():
        brand, _, vid = arg.partition(":")
        try:
            print(cancel(brand.strip(), vid.strip()), flush=True)
        except Exception as e:  # noqa: BLE001
            bad += 1
            print(f"{brand} {vid}: FAILED {type(e).__name__}: {str(e)[:200]}", flush=True)
    sys.exit(1 if bad else 0)

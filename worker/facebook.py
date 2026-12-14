"""Post a finished video to a brand's Facebook Page as a Reel (Pages API, resumable upload).

Settings in config/secrets/worker.env (git-ignored): FB_PAGE_ID, FB_PAGE_TOKEN - saved by bin/save-meta-token.ps1.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from .instagram import _call, key

API = "https://graph.facebook.com/v27.0"


class NotConnected(Exception):
    pass


def _cfg(brand: str = "ntm") -> tuple[str, str]:
    pid, tok = (os.environ.get(key(k, brand), "").strip() for k in ("FB_PAGE_ID", "FB_PAGE_TOKEN"))
    if not (pid and tok):
        raise NotConnected(f"Facebook Page ({brand}) is not connected yet.")
    return pid, tok


def connected(brand: str = "ntm") -> bool:
    try:
        _cfg(brand)
        return True
    except NotConnected:
        return False


def post_reel(video: Path, description: str, brand: str = "ntm") -> dict:
    pid, tok = _cfg(brand)
    start = _call("POST", f"{API}/{pid}/video_reels", tok, data={"upload_phase": "start"})
    vid = start["video_id"]
    data = video.read_bytes()
    _call("POST", start.get("upload_url") or f"https://rupload.facebook.com/video-upload/v27.0/{vid}", tok,
          headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(data))}, body=data)
    _call("POST", f"{API}/{pid}/video_reels", tok, data={"upload_phase": "finish", "video_id": vid,
                                                       "video_state": "PUBLISHED", "description": description[:2200]})
    for _ in range(60):
        st = _call("GET", f"{API}/{vid}?fields=status", tok).get("status", {})
        if st.get("video_status") in ("ready", "published") or st.get("publishing_phase", {}).get("status") == "complete":
            break
        if st.get("video_status") == "error":
            raise RuntimeError(f"Facebook could not process the video: {st}")
        time.sleep(10)
    return {"fb_video_id": vid, "fb_url": f"https://www.facebook.com/reel/{vid}"}

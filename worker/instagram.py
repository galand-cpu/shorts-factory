"""Post a finished video to Instagram as a Reel (Instagram API, resumable upload - no public hosting needed).

Settings live in config/secrets/worker.env (git-ignored): IG_TOKEN, IG_USER_ID, IG_API.
Save them with bin/save-instagram-token.ps1 (reads the token from your clipboard, never prints it).
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path


class NotConnected(Exception):
    pass


def key(name: str, brand: str = "ntm") -> str:
    """Notice the Mind uses the plain keys (IG_TOKEN ...); other brands add a suffix (IG_TOKEN_CPF ...)."""
    return name if brand == "ntm" else f"{name}_{brand.upper()}"


def _cfg(brand: str = "ntm") -> tuple[str, str, str]:
    tok, uid, api = (os.environ.get(key(k, brand), "").strip() for k in ("IG_TOKEN", "IG_USER_ID", "IG_API"))
    if not (tok and uid and api):
        raise NotConnected(f"Instagram ({brand}) is not connected yet.")
    return tok, uid, api


def connected(brand: str = "ntm") -> bool:
    try:
        _cfg(brand)
        return True
    except NotConnected:
        return False


def _call(method: str, url: str, tok: str, data: dict | None = None, headers: dict | None = None, body: bytes | None = None) -> dict:
    h = {"Authorization": f"Bearer {tok}"}
    h.update(headers or {})
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"Instagram API {e.code}: {detail}") from None


def post_reel(video: Path, caption: str, brand: str = "ntm", audio: dict | None = None) -> dict:
    """audio = {"audio_id", "audio_volume", "video_volume"}: a track from Instagram's licensed library (worker/trends), or None."""
    tok, uid, api = _cfg(brand)
    extra = {"audio_configuration": json.dumps({k: audio[k] for k in ("audio_id", "audio_volume", "video_volume") if audio.get(k)})} if audio and audio.get("audio_id") else {}
    data = video.read_bytes()
    # 1+2. create a resumable Reel container and upload the bytes. Instagram's upload host fails at random
    # ("ProcessingFailedError" for a file that works a minute later), so retry with a fresh container.
    for attempt in range(1, 7):
        try:
            c = _call("POST", f"{api}/{uid}/media", tok, data={"media_type": "REELS", "upload_type": "resumable",
                                                               "caption": caption[:2200], "share_to_feed": "true", **extra})
        except RuntimeError as e:
            if not extra:
                raise
            print(f"Instagram refused the trend track ({str(e)[:120]}); posting with the video's own sound", flush=True)
            extra = {}          # music is a bonus: never lose the post over it
            c = _call("POST", f"{api}/{uid}/media", tok, data={"media_type": "REELS", "upload_type": "resumable",
                                                               "caption": caption[:2200], "share_to_feed": "true"})
        cid, upload_uri = c["id"], c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{api.rsplit('/', 1)[-1]}/{c['id']}"
        try:
            _call("POST", upload_uri, tok, headers={"offset": "0", "file_size": str(len(data)),
                                                    "Authorization": f"OAuth {tok}"}, body=data)
            break
        except RuntimeError:
            if attempt == 6:
                raise
            time.sleep(15 * attempt)
    # 3. wait for Instagram to process it
    for _ in range(60):
        st = _call("GET", f"{api}/{cid}?fields=status_code,status", tok)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing took longer than 10 minutes")
    # 4. publish
    p = _call("POST", f"{api}/{uid}/media_publish", tok, data={"creation_id": cid})
    mid = p["id"]
    link = _call("GET", f"{api}/{mid}?fields=permalink", tok).get("permalink", "")
    return {"ig_media_id": mid, "ig_url": link}


def refresh_if_needed() -> str:
    """Instagram-login tokens last 60 days; refresh them when older than ~20 days. System-user tokens never expire."""
    tok, _, api = _cfg()
    if not tok.startswith("IG") or "graph.instagram.com" not in api:
        return "no refresh needed"
    from pathlib import Path as _P
    stamp = _P(__file__).resolve().parent.parent / "config" / "secrets" / "ig-refreshed.txt"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < 20 * 86400:
        return "fresh"
    r = _call("GET", f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token", tok)
    new = r.get("access_token")
    if new and new != tok:
        env = _P(__file__).resolve().parent.parent / "config" / "secrets" / "worker.env"
        lines = [l for l in env.read_text(encoding="utf-8").splitlines() if not l.startswith("IG_TOKEN=")]
        env.write_text("\n".join(lines + [f"IG_TOKEN={new}"]) + "\n", encoding="utf-8")
        os.environ["IG_TOKEN"] = new
    stamp.write_text(time.strftime("%Y-%m-%d"), encoding="utf-8")
    return "refreshed"

"""YouTube upload for approved videos.

One-time sign-in per channel (run by you, opens a browser):
    python -m worker.youtube --auth              CanPolymer channel
    python -m worker.youtube --auth --brand ntm  Notice the Mind channel (pick that channel when asked)
needs config/secrets/youtube-client.json (an OAuth "Desktop app" client from your
Google Cloud project, consent screen set to "In production" so the token does not
expire after 7 days). The token is saved to config/secrets/youtube-token.json.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "config" / "secrets"
CLIENT = SECRETS / "youtube-client.json"
TOKEN = SECRETS / "youtube-token.json"


def token_path(brand: str = "cpf") -> Path:
    return TOKEN if brand == "cpf" else SECRETS / f"youtube-token-{brand}.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
# Autopilot brands also need to edit their own videos (cancel a scheduled publish).
BRAND_SCOPES = {"cpf": SCOPES + ["https://www.googleapis.com/auth/youtube"], "ntm": SCOPES + ["https://www.googleapis.com/auth/youtube"],
                "mot": SCOPES + ["https://www.googleapis.com/auth/youtube"], "lab": SCOPES + ["https://www.googleapis.com/auth/youtube"],
                "tmrw": SCOPES + ["https://www.googleapis.com/auth/youtube"],
                "acorn": SCOPES + ["https://www.googleapis.com/auth/youtube"], "orbit": SCOPES + ["https://www.googleapis.com/auth/youtube"]}
CATEGORY = {"lab": "27", "tmrw": "28", "cpf": "28"}      # Education; Science & Technology


# Uploads for these brands are refused unless the token belongs to this exact channel.
EXPECTED_CHANNEL = {"lab": "UCUYLlzp_m2931g0ix86luZg", "tmrw": "UCUXXPRIujnpr0UBOVZAkkPA", "mot": "UCKDi11InZ1pPW_7Y6Zg3DrA", "ntm": "UC434X68q4v_NdAbisom1WjA", "cpf": "UCvPkiR4ZlZWGGJVk3qN5eBw"}   # @canpolymer brand channel since 2026-12-18 (before: personal channel UCvXLAcE27tCBbN7VuhTH4mQ)


def check_channel(brand: str) -> str:
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=_creds(brand), cache_discovery=False)
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    cid = items[0]["id"] if items else ""
    want = EXPECTED_CHANNEL.get(brand)
    if want and cid != want:
        name = items[0]["snippet"]["title"] if items else "no channel"
        raise NotConnected(f"YouTube ({brand}) is connected to '{name}', not the right channel. "
                           f"Run 'python -m worker.youtube --auth --brand {brand}' and pick the right channel.")
    return cid


def scopes(brand: str = "cpf") -> list[str]:
    return BRAND_SCOPES.get(brand, SCOPES)


class NotConnected(Exception):
    pass


def _creds(brand: str = "cpf"):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    tok = token_path(brand)
    if not tok.exists():
        flag = "" if brand == "cpf" else f" --brand {brand}"
        raise NotConnected(f"YouTube ({brand}) is not connected yet: run 'python -m worker.youtube --auth{flag}' once.")
    creds = Credentials.from_authorized_user_file(str(tok), scopes(brand))
    if not creds.valid:
        creds.refresh(Request())
        tok.write_text(creds.to_json(), encoding="utf-8")
    return creds


def upload(video: Path, title: str, description: str, tags: list[str], privacy: str = "private",
           brand: str = "cpf", publish_at: str | None = None) -> dict:
    """publish_at (ISO 8601, UTC): upload private and let YouTube make it public at that time."""
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    yt = build("youtube", "v3", credentials=_creds(brand), cache_discovery=False)
    body = {
        "snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15], "categoryId": CATEGORY.get(brand, "27")},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    if publish_at:
        body["status"].update(privacyStatus="private", publishAt=publish_at)
    check_channel(brand)
    dup = already_uploaded(yt, title)
    if dup:          # a run that was stopped before saving its record must not upload the same video again
        st = yt.videos().list(part="status", id=dup).execute()["items"][0]["status"]
        print(f"YouTube: '{title[:60]}' is already on the channel ({dup}); not uploaded again", flush=True)
        return {"youtube_id": dup, "youtube_url": f"https://youtube.com/shorts/{dup}", "privacy": st.get("privacyStatus", privacy),
                "publish_at": st.get("publishAt", ""), "duplicate_prevented": True}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    st = resp.get("status", {})
    return {"youtube_id": vid, "youtube_url": f"https://youtube.com/shorts/{vid}",
            "privacy": st.get("privacyStatus", privacy), "publish_at": st.get("publishAt", "")}


DUP_DAYS = 3


def _norm(t: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]+", " ", t.lower().replace("#shorts", "")).strip()


def already_uploaded(yt, title: str, days: int = DUP_DAYS) -> str | None:
    """The id of a video with the same title uploaded to this channel in the last `days` days, else None.
    Costs 2 of the 10,000 daily API units. If the check itself fails the upload goes ahead (never lose a post)."""
    from datetime import datetime, timedelta, timezone
    try:
        up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        items = yt.playlistItems().list(part="snippet", playlistId=up, maxResults=25).execute().get("items", [])
    except Exception as e:  # noqa: BLE001
        print(f"YouTube duplicate check skipped ({type(e).__name__})", flush=True)
        return None
    since = datetime.now(timezone.utc) - timedelta(days=days)
    hits = [it["snippet"]["resourceId"]["videoId"] for it in items
            if datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00")) >= since and _norm(it["snippet"]["title"]) == _norm(title)]
    if len(hits) <= 1:
        return hits[0] if hits else None
    # several copies (e.g. the owner kept one and hid the rest): point at the one that is public or scheduled to go public
    try:
        st = {v["id"]: v["status"] for v in yt.videos().list(part="status", id=",".join(hits)).execute().get("items", [])}
        live = [h for h in hits if st.get(h, {}).get("privacyStatus") == "public" or st.get(h, {}).get("publishAt")]
        return (live or hits)[0]
    except Exception:  # noqa: BLE001
        return hits[0]


def cancel_scheduled(video_id: str, brand: str) -> dict:
    """Keep a scheduled video private: clear its publishAt."""
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=_creds(brand), cache_discovery=False)
    cur = yt.videos().list(part="status", id=video_id).execute().get("items", [])
    if not cur:
        raise ValueError(f"video {video_id} not found on the {brand} channel")
    status = {k: v for k, v in cur[0]["status"].items() if k in ("privacyStatus", "embeddable", "license",
              "publicStatsViewable", "selfDeclaredMadeForKids")}
    status["privacyStatus"] = "private"
    status["publishAt"] = None          # must be cleared explicitly, or YouTube still publishes it at the old time (seen 2026-12-24)
    yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()
    return {"youtube_id": video_id, "privacy": "private", "cancelled": True}


def move_scheduled(video_id: str, brand: str, publish_at: str) -> dict:
    """Give a scheduled (still private) video a new publish time, e.g. "2026-12-31T00:00:00Z". It stays private until then."""
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=_creds(brand), cache_discovery=False)
    cur = yt.videos().list(part="status", id=video_id).execute().get("items", [])
    if not cur:
        raise ValueError(f"video {video_id} not found on the {brand} channel")
    status = {k: v for k, v in cur[0]["status"].items() if k in ("embeddable", "license",
              "publicStatsViewable", "selfDeclaredMadeForKids")}
    status.update(privacyStatus="private", publishAt=publish_at)
    yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()
    return {"youtube_id": video_id, "privacy": "private", "publish_at": publish_at}


def set_public(video_id: str, brand: str) -> dict:
    """Make an uploaded private video public now (CanPolymer approval)."""
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=_creds(brand), cache_discovery=False)
    cur = yt.videos().list(part="status", id=video_id).execute().get("items", [])
    if not cur:
        raise ValueError(f"video {video_id} not found on the {brand} channel")
    status = {k: v for k, v in cur[0]["status"].items() if k in ("embeddable", "license",
              "publicStatsViewable", "selfDeclaredMadeForKids")}
    status["privacyStatus"] = "public"
    yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()
    return {"youtube_id": video_id, "privacy": "public"}


def authorize(brand: str = "cpf") -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow
    if not CLIENT.exists():
        sys.exit(f"Missing {CLIENT}. Download your OAuth Desktop client JSON there first.")
    SECRETS.mkdir(parents=True, exist_ok=True)
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), scopes(brand))
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    tok = token_path(brand)
    tok.write_text(creds.to_json(), encoding="utf-8")
    os.chmod(tok, 0o600)
    try:
        check_channel(brand)
    except NotConnected as e:
        tok.unlink()
        sys.exit(str(e) + " (token discarded)")
    print(f"YouTube ({brand}) connected to the right channel. Token saved (not shown).")


if __name__ == "__main__":
    if "--auth" in sys.argv:
        authorize(sys.argv[sys.argv.index("--brand") + 1] if "--brand" in sys.argv else "cpf")
    else:
        print(__doc__)

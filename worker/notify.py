"""Phone notifications (ntfy) for the autopilot, and the Cancel button behind them.

The topic name is private: it lives in config/secrets/worker.env as NTFY_TOPIC (git-ignored).
Cancel taps are posted by the ntfy app to <topic>-cancel; poll_cancels() reads them.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEEN = ROOT / "output" / "_ntfy-seen.json"   # committed state on GitHub (message ids only)


def _topic() -> str:
    t = os.environ.get("NTFY_TOPIC", "").strip()
    if not t:
        raise RuntimeError("NTFY_TOPIC is not set in config/secrets/worker.env")
    return t


def send(title: str, message: str, tags: str = "brain", actions: str = "", click: str = "", priority: str = "") -> None:
    headers = {"Title": title.encode("utf-8").decode("latin-1", "ignore"), "Tags": tags}
    if actions:
        headers["Actions"] = actions
    if click:
        headers["Click"] = click
    if priority:
        headers["Priority"] = priority
    req = urllib.request.Request(f"https://ntfy.sh/{_topic()}", data=message.encode("utf-8"), headers=headers, method="POST")
    urllib.request.urlopen(req, timeout=20).read()


def scheduled(title: str, video_id: str, when_local: str) -> None:
    cancel = f"https://ntfy.sh/{_topic()}-cancel"
    send(f"Goes live {when_local}: {title}",
         "Uploaded and scheduled. Do nothing and it goes public automatically.\n"
         "Tap Cancel to keep it private.",
         tags="clapper",
         actions=(f"view, Preview, https://studio.youtube.com/video/{video_id}/edit; "
                  f"http, Cancel, {cancel}, method=POST, body=CANCEL {video_id}, clear=true"),
         click=f"https://studio.youtube.com/video/{video_id}/edit")


def poll_cancels(since: str = "12h", suffix: str = "cancel", words: tuple = ("CANCEL",)) -> list[tuple]:
    """(message id, WORD, argument) taps not handled yet, read from <topic>-<suffix>."""
    url = f"https://ntfy.sh/{_topic()}-{suffix}/json?poll=1&since={since}"
    lines = urllib.request.urlopen(url, timeout=20).read().decode("utf-8").splitlines()
    seen = set(json.loads(SEEN.read_text(encoding="utf-8"))) if SEEN.exists() else set()
    out = []
    for ln in lines:
        try:
            m = json.loads(ln)
        except ValueError:
            continue
        msg = (m.get("message") or "").strip().split()
        if m.get("event") == "message" and m.get("id") not in seen and len(msg) == 2 and msg[0].upper() in words:
            out.append((m["id"], msg[0].upper(), msg[1]))
    return out


def mark_seen(msg_id: str) -> None:
    seen = set(json.loads(SEEN.read_text(encoding="utf-8"))) if SEEN.exists() else set()
    seen.add(msg_id)
    SEEN.write_text(json.dumps(sorted(seen)[-500:]), encoding="utf-8")


def approval_request(title: str, code: str, video_id: str) -> None:
    """CanPolymer: the video is uploaded private; Approve makes it public and posts it to Instagram/Facebook."""
    topic = f"https://ntfy.sh/{_topic()}-approve"
    studio = f"https://studio.youtube.com/video/{video_id}/edit"
    send(f"CanPolymer video to approve: {title}",
         f"Code {code}. It is on YouTube as PRIVATE. Tap Preview to watch it, then Approve to make it public "
         "(it also goes to Instagram and Facebook) or Reject to keep it private.",
         tags="factory", priority="high", click=studio,
         actions=(f"view, Preview, {studio}; "
                  f"http, Approve, {topic}, method=POST, body=APPROVE {code}, clear=true; "
                  f"http, Reject, {topic}, method=POST, body=REJECT {code}, clear=true"))

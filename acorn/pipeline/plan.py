"""Which of today's 3 Acorn Lane Pals slots still need an episode, and the episode log.

  python -m acorn.pipeline.plan                -> prints the missing slots, e.g. [1, 2, 3]
  python -m acorn.pipeline.plan remember <ep>  -> adds the uploaded episode to acorn/history.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "acorn" / "history.json"
TZ = ZoneInfo("America/Toronto")
SLOT_HOUR = {1: 7, 2: 12, 3: 17}


def target(slot: int, now: datetime | None = None) -> datetime:
    """The next time this slot goes up: its Toronto hour today if that is 45+ minutes away, else tomorrow."""
    now = now or datetime.now(TZ)
    t = now.replace(hour=SLOT_HOUR[slot], minute=0, second=0, microsecond=0)
    if t < now + timedelta(minutes=45):
        t += timedelta(days=1)
    return t


def history() -> list:
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def missing(now: datetime | None = None) -> list[int]:
    done = {h.get("for") for h in history()}
    return [s for s in SLOT_HOUR if target(s, now).strftime("%Y-%m-%d %H") not in done]


def remember(ep: Path):
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    up = json.loads((ep / "uploaded.json").read_text(encoding="utf-8"))
    at = datetime.strptime(up["publish_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=ZoneInfo("UTC")).astimezone(TZ)
    log = history()
    log.append({"for": target(up["slot"], at - timedelta(minutes=46)).strftime("%Y-%m-%d %H"), "publish_at": up["publish_at"],
                "youtube": up["id"], "title": s["title"], "lesson": s["lesson"], "lead": s["lead"], "place": s["place"],
                "editor": s.get("editor")})
    HISTORY.write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "remember":
        remember(Path(sys.argv[2]))
    else:
        print(json.dumps(missing()))

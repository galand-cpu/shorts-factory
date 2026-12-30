"""Which of the day's 3 Acorn Lane Pals slots still need making, when each video goes up, and the episode log.
Each slot = 1 long episode (7 AM, 12 PM, 5 PM Toronto) + 1 Short cut from it (9 AM, 2 PM, 7 PM). Owner 2026-12-26.

  python -m acorn.pipeline.plan                -> the slots still missing, e.g. [1, 2, 3]
  python -m acorn.pipeline.plan remember <ep>  -> adds the uploaded episode + Short to acorn/history.json
ACORN_TODAY=1 -> today's slots: one whose time has passed goes up as soon as it is ready (staggered), not tomorrow.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "acorn" / "history.json"
TZ = ZoneInfo("America/Toronto")
SLOT_HOUR = {1: 7, 2: 12, 3: 17}
SHORT_AFTER = timedelta(hours=2)
LEAD = timedelta(minutes=45)


def _today() -> bool:
    return os.environ.get("ACORN_TODAY", "") in ("1", "true", "yes")


def nominal(slot: int, now: datetime | None = None, today: bool | None = None) -> datetime:
    """The slot's own clock time this run works for: today's (today mode) or the next one at least 45 min away."""
    now = now or datetime.now(TZ)
    today = _today() if today is None else today
    t = now.replace(hour=SLOT_HOUR[slot], minute=0, second=0, microsecond=0)
    if not today and t < now + LEAD:
        t += timedelta(days=1)
    return t


def key(slot: int, now: datetime | None = None, today: bool | None = None) -> str:
    return nominal(slot, now, today).strftime("%Y-%m-%d %H")


def publish(for_key: str, slot: int, kind: str = "long", now: datetime | None = None) -> datetime:
    """When this video goes public. for_key is the slot's date+hour fixed by the plan step ("2026-12-26 12").
    Its time already passed or too close -> soon, long ones 40 min apart, each Short 20 min after its long one."""
    now = now or datetime.now(TZ)
    t = datetime.strptime(for_key, "%Y-%m-%d %H").replace(tzinfo=TZ) + (SHORT_AFTER if kind == "short" else timedelta(0))
    soon = now + LEAD + timedelta(minutes=40 * (slot - 1) + (20 if kind == "short" else 0))
    return t if t >= now + LEAD else soon


def todo(now: datetime | None = None, today: bool | None = None) -> list[dict]:
    """The plan step's answer: [{"slot": 1, "for": "2026-12-26 07"}, ...] for every slot still missing."""
    return [{"slot": s, "for": key(s, now, today)} for s in missing(now, today)]


def history() -> list:
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def missing(now: datetime | None = None, today: bool | None = None) -> list[int]:
    done = {h.get("for") for h in history() if h.get("youtube") not in (h.get("cancelled") or [])}      # a cancelled episode's slot is made again
    return [s for s in SLOT_HOUR if key(s, now, today) not in done]


def remember(ep: Path):
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    up = json.loads((ep / "uploaded.json").read_text(encoding="utf-8"))
    sh = json.loads((ep / "uploaded-short.json").read_text(encoding="utf-8")) if (ep / "uploaded-short.json").exists() else {}
    log = history()
    log.append({"for": up["for"], "publish_at": up["publish_at"], "youtube": up["id"], "short": sh.get("id"),
                "short_at": sh.get("publish_at"), "title": s["title"], "lesson": s["lesson"], "lead": s["lead"],
                "place": s["place"], "editor": s.get("editor")})
    HISTORY.write_text(json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "remember":
        remember(Path(sys.argv[2]))
    else:
        print(json.dumps(todo()))

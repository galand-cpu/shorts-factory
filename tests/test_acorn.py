"""Acorn Lane Pals: 3 long + 3 Shorts a day, today mode, Short picker, card fixes (no network, no AI)."""
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from acorn.pipeline import plan, short, write  # noqa: E402

TZ = ZoneInfo("America/Toronto")
plan.HISTORY = Path(os.devnull + "-none")      # empty log

# evening run makes tomorrow's three; Shorts 2 h after each
now = datetime(2026, 12, 26, 19, 40, tzinfo=TZ)
t = plan.todo(now, today=False)
assert [x["for"] for x in t] == ["2026-12-27 07", "2026-12-27 12", "2026-12-27 17"], t
assert plan.publish("2026-12-27 12", 2, "short", now).hour == 14
# today mode at 11:00: 7 AM slot is still made for today and posts soon; later slots keep their times
now = datetime(2026, 12, 26, 11, 0, tzinfo=TZ)
t = plan.todo(now, today=True)
assert [x["for"] for x in t] == ["2026-12-26 07", "2026-12-26 12", "2026-12-26 17"], t
assert plan.publish("2026-12-26 07", 1, "long", now) == datetime(2026, 12, 26, 11, 45, tzinfo=TZ)
assert plan.publish("2026-12-26 07", 1, "short", now) == datetime(2026, 12, 26, 12, 5, tzinfo=TZ)
assert plan.publish("2026-12-26 17", 3, "long", now).hour == 17
# a slot fixed at plan time never rolls to tomorrow when the upload runs late
late = datetime(2026, 12, 26, 11, 50, tzinfo=TZ)
assert plan.publish("2026-12-26 12", 2, "long", late).day == 26

# Short picker: whole lines, 30-58 s, inside one scene, prefers the scene with most cards
beats = [{"start": 10 + 6 * i, "end": 15 + 6 * i, "show": {"kind": "count"} if i % 2 else None} for i in range(12)]
tl = {"duration": 100, "scenes": [{"set": "title", "start": 0, "end": 5.5, "beats": []},
                                  {"set": "lane", "start": 5.5, "end": 90, "beats": beats}]}
st, en = short.moment(tl)
assert 30 <= en - st <= 58 and st >= 5.5, (st, en)

# cards: no picture -> word card; pair with no pictures dropped
assert write.fix_show({"kind": "item", "text": "shadow"}) == {"kind": "item", "text": "shadow"}
assert write.fix_show({"kind": "pair", "word_a": "tall", "word_b": "short"}) is None
print("acorn ok")

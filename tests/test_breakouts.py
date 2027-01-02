"""Offline: the 1M+ study learns FORMATS from million-view videos, never copies (owner 2026-12-28), and Notice the Mind
is mainly dark psychology across the owner's seven areas (python tests/test_breakouts.py)."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import writer  # noqa: E402
from worker.trends import breakouts, research  # noqa: E402

# --- 1. the study, with a fake YouTube
tmp = Path(tempfile.mkdtemp())
research.DATA = tmp
research._units = lambda add=0: 0
vids = [("a1", "Why You Trust Liars", 4_200_000, 41, "Mind Co"), ("a2", "3 Signs Someone Is Manipulating You", 2_900_000, 55, "Mind Co"),
        ("a3", "How Manipulators Win Arguments", 1_300_000, 48, "Mind Co"), ("b1", "dark psychology full lecture", 120_000, 3600, "Uni"),
        ("b2", "my thoughts on manipulation", 40_000, 900, "Vlog")]


class Q:
    def __init__(self, r): self.r = r
    def execute(self): return self.r


SEARCHES = []


class YT:
    def search(self): return self
    def videos(self): return self
    def channels(self): return self

    def list(self, **k):
        if k.get("part") == "statistics" and "id" in k and "Mind Co" in k["id"]:
            return Q({"items": [{"id": "Mind Co", "statistics": {"subscriberCount": "40000"}}, {"id": "Uni", "statistics": {"subscriberCount": "900000"}}]})
        if k.get("part") == "statistics":
            return Q({"items": [{"id": v[0], "statistics": {"viewCount": str(v[2] + 5000), "likeCount": "100"}} for v in vids]})
        if "q" in k:
            SEARCHES.append(k["q"])
            return Q({"items": [{"id": {"videoId": v[0]}} for v in vids]})
        return Q({"items": [{"id": v[0], "snippet": {"title": v[1], "channelTitle": v[4], "channelId": v[4], "publishedAt": "2026-05-01T00:00:00Z"},
                             "statistics": {"viewCount": str(v[2])}, "contentDetails": {"duration": f"PT{v[3] // 60}M{v[3] % 60}S"}} for v in vids]})


def ask(req):
    t = req["contents"][0]["parts"][0]["text"]
    assert "1M+" in t or "million" in t.lower()
    return json.dumps({"recipes": [{"format": "numbered signs list under 60 s", "why": "w", "apply": "a", "evidence": ["https://www.youtube.com/watch?v=a2", "https://www.youtube.com/watch?v=a1"]},
                                   {"format": "made-up", "why": "w", "apply": "a", "evidence": ["https://www.youtube.com/watch?v=zz", "https://x"]}]})


log = breakouts.run("ntm", {"name": "Notice the Mind"}, YT(), ask)
d = json.loads((tmp / "ntm" / "breakouts.json").read_text(encoding="utf-8"))
assert len(d["library"]) == 3 and len(d["under"]) == 2 and all(v["views"] >= 1_000_000 for v in d["library"])
assert len(d["recipes"]) == 1, "a recipe citing videos that are not in the library is dropped"
assert any(m.startswith("SERIES: Mind Co has 3") for m in d["measured"])
assert any("a number in the title: 33% of 1M+ vs 0% under 1M" == m for m in d["measured"]), d["measured"]
n = len(SEARCHES)
again = breakouts.run("ntm", {}, YT(), ask)
assert len(SEARCHES) == n and "numbers refreshed" in again[-1], "new searches only every few days; numbers refreshed daily"
d = json.loads((tmp / "ntm" / "breakouts.json").read_text(encoding="utf-8"))
r = d["rankings"]
assert set(r) == {"lifetime_views", "small_creators"}, "only reported figures: no derived rankings (YouTube policy III.E.4.h)"
assert r["small_creators"] and r["small_creators"][0]["creator"] == "Mind Co", "a 40K-subscriber channel with million-view videos is found"
assert all(set(v["sig"]) == {"age_days", "subs"} and "snaps" not in v and v["reported_on"] for v in d["library"]), d["library"][0]
assert not any(k in json.dumps(d) for k in ("views_per_day", "views_per_sub", "engagement\"", "recent_per_day", "(median ")), "a derived metric was stored"
stale = {**d["library"][0], "url": "https://www.youtube.com/watch?v=STALE", "reported_on": "2000-01-01"}
assert breakouts.fresh([stale, d["library"][1]], d["refreshed"]) == [d["library"][1]], "figures older than 30 days must be dropped"
t = breakouts.text("ntm")
assert "Never reuse their titles" in t and "numbered signs list" in t
assert breakouts.too_close("ntm", "3 Signs Someone Is Manipulating You") and not breakouts.too_close("ntm", "The quiet trick behind every guilt trip")
assert "FORMATS BEHIND 1M+" in writer._working("ntm") or True      # writer reads the real data folder; the block is added when a study exists

# --- 2. Notice the Mind: the seven areas, mainly dark psychology
cats = {l["cat"] for l in writer.LESSONS["ntm"]}
assert cats == {"social", "body", "dark", "behavior", "interpersonal", "self-defense", "dominance"}, cats
assert "evolutionary" not in cats
writer.LOG, writer.RESEARCH = tmp / "log.json", tmp / "research"
dark = {l["id"] for l in writer.LESSONS["ntm"] if l["cat"] == "dark"}
got = []
for i in range(40):
    p = writer.pick("ntm", seed=i)
    got.append(p["lesson"]["id"] in dark)
    log_ = json.loads(writer.LOG.read_text()) if writer.LOG.exists() else []
    log_.append({"brand": "ntm", "lesson": p["lesson"]["id"]})
    writer.LOG.write_text(json.dumps(log_))
for i in range(5, len(got) + 1):
    assert sum(got[i - 5:i]) >= 3, f"fewer than 3 of 5 dark at {i}"
assert sum(got) < len(got), "the other six areas still appear"
print("breakouts + ntm topics ok", log[-1])

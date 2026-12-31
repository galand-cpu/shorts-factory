"""Offline: the daily learning engine (owner 2026-12-29) - own-video measurement + honest scores, fixed voices that
change only on evidence, versioned profiles with revert, no repeated openings, and the daily report
(python tests/test_learning.py)."""
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import writer  # noqa: E402
from worker.learning import av, daily, profile, voice  # noqa: E402

tmp = Path(tempfile.mkdtemp())
for m in (voice, profile, daily):
    m.DATA = tmp / "learning"

# 1. measure a real (synthetic) video: picture + tone, two shots
v = tmp / "v.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=270x480:rate=30:duration=3", "-f", "lavfi", "-i", "color=c=red:size=270x480:rate=30:duration=3",
                "-f", "lavfi", "-i", "sine=frequency=330:duration=6", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", str(v)], check=True)
m = av.measure(v, "mot")
assert not m["missing"], m["missing"]
assert 5.5 < m["duration"] < 6.5 and m["shots"] == 2 and m["lufs"] < 0 and m["contrast"] > 0
r = av.score(m, {"editor": {"hook": 8, "turn": 7, "fresh": 9}}, "mot")
assert set(r["scores"]) >= {"audio", "pacing", "visual", "music", "hook", "story", "originality"} and "voice" not in r["scores"], "no voice on Unstoppable Steps"
assert r["scores"]["hook"] == 8 and r["no_evidence"] == []
r2 = av.score({"duration": 30}, {}, "ntm")
assert r2["overall"] is None and "voice" in r2["no_evidence"], "no evidence -> no score, never a guessed one"

# 2. the voice stays unless our own numbers prove the backup better
assert voice.load("ntm")["primary"]["id"] == "bm_lewis" and voice.load("mot")["primary"] is None
jobs = [{"voice_engine": "kokoro:bm_lewis", "views_72h": 1000} for _ in range(12)] + [{"voice_engine": "kokoro:bm_george", "views_72h": 1100} for _ in range(12)]
e = voice.evaluate("ntm", jobs)
assert not e["changed"] and "did not beat" in e["decision"]
e = voice.evaluate("ntm", [{"voice_engine": "kokoro:bm_lewis", "views_72h": 1000}] * 3 + [{"voice_engine": "kokoro:bm_george", "views_72h": 9000}] * 3)
assert not e["changed"] and "not enough evidence" in e["decision"]
e = voice.evaluate("ntm", [{"voice_engine": "kokoro:bm_lewis", "views_72h": 1000}] * 10 + [{"voice_engine": "kokoro:bm_george", "views_72h": 1500}] * 10)
assert e["changed"] and voice.load("ntm")["primary"]["id"] == "bm_george" and voice.engine("ntm") == "kokoro"
voice.revert("ntm")
assert voice.load("ntm")["primary"]["id"] == "bm_lewis"
assert voice.used({"voice_engine": "kokoro:am_onyx"}, "cpf") == "primary" and voice.used({"voice_engine": "kokoro:bm_george"}, "cpf") == "backup"

# 3. versioned profile: add, keep, retire, revert; fixed owner rules always stay
p, ch = profile.update("mot", [{"rule": "A", "evidence": "x", "kind": "t"}], "day 1")
assert p["version"] == 1 and ch == ["added: A (because x)"] and "STRICT: one person only" in p["fixed"][0]
p, ch = profile.update("mot", [{"rule": "A", "evidence": "y", "kind": "t"}], "day 2")
assert p["version"] == 1 and ch == [], "no new evidence -> no new version"
p, ch = profile.update("mot", [{"rule": "B", "evidence": "z", "kind": "t"}], "day 3")
assert p["version"] == 2 and any(c.startswith("retired: A") for c in ch)
p = profile.revert("mot", 1)
assert [r["rule"] for r in p["learned"]] == ["A"] and p["version"] == 3
assert "CHANNEL PRODUCTION PROFILE v3" in profile.text("mot")

# 4. what worked on our own channel (top half vs bottom half by views)
own = [{"views_72h": 3000 if i % 2 else 500, "av": {"measured": {"cuts_per_min": 20 if i % 2 else 5}}} for i in range(10)]
w = daily.what_worked("ntm", own)
assert w and "faster cutting" in w[0]["rule"]
assert daily.what_worked("ntm", own[:4]) == [], "too few videos -> nothing learned"

# 5. never the same opening or title again, in other words
writer.LOG = tmp / "story-log.json"
writer.LOG.write_text(json.dumps([{"brand": "ntm", "title": "Why Liars Smile", "hook_words": sorted(writer._words("Why do liars smile right after they lie to you")), "title_words": []}]))
assert writer.same_opening("ntm", "Why do liars always smile right after they lie?")
assert not writer.same_opening("ntm", "Your memory can be rewritten by one question")
assert not writer.same_opening("mot", "Why do liars smile right after they lie to you"), "other channels do not count"

# 6. the daily report is written with the honest limits section
f = daily.report([{"brand": "mot", "top": {}, "profile": profile.load("mot"), "own": 0, "measured": 0, "with_views": 0, "scores": {}, "voice": voice.evaluate("mot", []),
                   "music": [], "new_creators": [], "changes": []}])
t = f.read_text(encoding="utf-8")
assert "## Unstoppable Steps" in t and "## Limits (honest)" in t and "kept by rule: no voice" in t
print("learning engine ok")

# 7. every channel is in the learning cycle; kids casts and Unstoppable Steps never get a voice switch
assert set(daily.BRANDS) == {"ntm", "mot", "cpf", "lab", "tmrw", "orbit", "acorn"}
for b in daily.BRANDS:
    assert profile.FIXED.get(b), f"{b} has the owner's fixed rules"
assert voice.load("lab")["primary"]["id"] == "lab_narr_a" and voice.load("tmrw")["backup"]["id"] == "am_michael"
assert "kept by rule" in voice.evaluate("acorn", [])["decision"] and voice.evaluate("orbit", [])["changed"] is False
from worker.trends import breakouts  # noqa: E402
assert all(b in breakouts.QUERIES for b in daily.BRANDS)
assert av.score({"wpm": 120, "first_word_s": 2.0}, {}, "acorn")["scores"]["voice"] == 10, "kids shows speak slower"
assert av.score({"wpm": 120, "first_word_s": 2.0}, {}, "ntm")["scores"]["voice"] < 10

# 8. kids records come from the shows' own logs, with their measured scores
root = tmp / "repo"
(root / "acorn").mkdir(parents=True)
(root / "acorn" / "history.json").write_text(json.dumps([{"youtube": "A1", "publish_at": "2026-12-01T12:00:00Z", "short": "S1", "short_at": "2026-12-01T14:00:00Z", "title": "Ep"}]))
(root / "orbit").mkdir()
(root / "orbit" / "history.json").write_text(json.dumps([{"title": "Ob", "youtube": {"episode": "O1", "game": "O2"}, "publish": {"episode": "2026-12-02T22:00:00Z"}}]))
(daily.DATA / "acorn" / "av").mkdir(parents=True)
(daily.DATA / "acorn" / "av" / "A1.json").write_text(json.dumps({"overall": 8.1, "scores": {"audio": 10}, "measured": {}}))
daily.ROOT = root
k = daily.own_videos("acorn")
assert [x["youtube_id"] for x in k] == ["A1", "S1"] and k[0]["av"]["overall"] == 8.1
assert [x["youtube_id"] for x in daily.own_videos("orbit")] == ["O1", "O2"]

# 9. at most 2 new-channel studies a day, oldest first
(root / "data" / "research" / "lab").mkdir(parents=True)
(root / "data" / "research" / "lab" / "breakouts.json").write_text(json.dumps({"date": date.today().isoformat()}))
d = daily.due_studies()
assert len(d) == 2 and "lab" not in d
print("all channels ok")

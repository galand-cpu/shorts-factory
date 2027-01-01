"""Creative Commons research: trusted + original sources only, licence checks, popularity, footage vs story,
per-channel libraries, no scripts kept, media deleted."""
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.learning import ccsources as C  # noqa: E402
from worker.learning import reference as R  # noqa: E402

# 1. Internet Archive: trusted original publishers only; re-uploads and NC refused
O = C.origin_ia
assert O({"metadata": {"collection": ["nasa"], "title": "Mars explained"}})[0]
assert O({"metadata": {"collection": "prelinger", "title": "Plastics"}})[0]
assert O({"metadata": {"collection": ["opensource_movies"], "title": "Big Buck Bunny", "licenseurl": "http://creativecommons.org/licenses/by/3.0/"}})[0]
assert not O({"metadata": {"collection": ["opensource_movies"], "title": "Teen Titans: The Lost Episode", "licenseurl": "http://creativecommons.org/licenses/by/3.0/"}})[0], \
    "an uploader-declared CC licence on someone else's show is never trusted"
assert not O({"metadata": {"collection": ["opensource_movies"], "title": "Big Buck Bunny", "licenseurl": "http://creativecommons.org/licenses/by-nc/3.0/"}})[0]
assert not O({"metadata": {"collection": ["nasa"], "title": "Apollo compilation reupload"}})[0]


def em(lic, credit="", artist="", cats=""):
    return {"LicenseShortName": {"value": lic}, "Credit": {"value": credit}, "Artist": {"value": artist}, "Categories": {"value": cats}}


# 2. Commons: free licences only; original uploads or reviewed imports; re-uploads and footage refused
OC = C.origin_commons
assert "original creator" in OC(em("CC BY 4.0", "Own work", "Jane Animator"), "How habits form")[1]
assert "licence-reviewed" in OC(em("CC BY 3.0", '<a href="https://youtube.com/x">YouTube</a>', "Some Studio", "License review passed"), "Robots")[1]
assert not OC(em("CC BY-NC 4.0", "Own work", "A"), "x")[0]
assert not OC(em("CC BY-ND 2.0", "Own work", "A"), "x")[0]
assert not OC(em("Fair use", "Own work", "A"), "x")[0]
assert not OC(em("CC BY 4.0", "Own work", "A"), "Cartoon full episode reupload")[0], "re-uploads refused"
assert not OC(em("CC BY 4.0", "Own work", "A"), "City timelapse b-roll")[0], "footage refused"
assert not OC(em("CC BY 4.0", "", ""), "Nice video")[0], "unknown creator and source: originality cannot be checked"

# 3. footage vs story after analysis
assert not C.is_story({"narration": {"has_speech": False}, "music_and_sound": {"music_share": 0}, "editing": {"picture_changes_per_min": 30}})[0]
slow = {"narration": {"has_speech": True, "words_per_minute": 130}, "editing": {"picture_changes_per_min": 1, "hard_cuts": 0},
        "visual": {"still_share": .8}, "duration_s": 120}
assert C.is_story(slow)[0], "few cuts / static pictures with strong narration is a valid approach, never rejected"
assert C.approach(slow) == "slow cinematic static illustrations, narrated"
assert C.is_story({"narration": {"has_speech": False}, "music_and_sound": {"music_share": .7}, "editing": {"picture_changes_per_min": 3}})[0]
assert C.approach({"narration": {"has_speech": True, "words_per_minute": 150}, "editing": {"picture_changes_per_min": 40}}).startswith("fast-cut")
# real cuts decide the pace: animated motion inside one shot is not a cut (Big Buck Bunny: 15 cuts/min; NASA explainer: 3.5)
assert C.approach({"duration_s": 600, "editing": {"hard_cuts": 150, "picture_changes_per_min": 58}, "music_and_sound": {"music_share": .86}}) == "fast-cut, music-led"
assert C.approach({"duration_s": 102, "narration": {"has_speech": True, "words_per_minute": 145}, "editing": {"hard_cuts": 6, "picture_changes_per_min": 37}}).startswith("slow cinematic")
assert "sparse dialogue" in C.approach({"duration_s": 630, "narration": {"has_speech": True, "words_per_minute": 45}, "editing": {"hard_cuts": 82}, "music_and_sound": {"music_share": .7}})

# 4. every channel has its own categories and films; nothing shared
seen, films = {}, {}
for b, cat in C.CATEGORIES.items():
    assert cat["commons"] or cat["ia"], b
    for w in cat["commons"]:
        assert w not in seen, (w, b, seen.get(w))
        seen[w] = b
    for q in cat["ia"]:
        for f in re.findall(r'"([^"]+)"|\b(Spring|Hero|Charge|Caminandes)\b', q):
            f = f[0] or f[1]
            if f.lower() == "what is":
                continue
            assert f not in films, ("the same film is used by two channels", f, b, films.get(f))
            films[f] = b
assert set(C.CATEGORIES) == {"ntm", "lab", "tmrw", "cpf", "mot", "orbit", "acorn"}

# 5. own videos, CC references and footage never mixed; no CC transcript or ending words kept
R.DATA = Path(tempfile.mkdtemp())
lib = R.load("tmrw")
base = {"duration_s": 30, "narration": {"words_per_minute": 150}, "editing": {"picture_changes_per_min": 20},
        "captions": {"on_screen_text_share": .5}, "music_and_sound": {"music_share": .3}, "visual": {"contrast": 40, "colourfulness": 30}}
for i in range(4):
    lib["videos"][f"o{i}"] = {**base, "source": "own", "views": 10 * (i + 1)}
    lib["videos"][f"c{i}"] = {**base, "source": "cc", "role": "reference", "views": 100000 * (i + 1), "editing": {"picture_changes_per_min": 40 + i},
                              "approach": "fast-cut, narrated" if i < 2 else "slow cinematic, narrated"}
lib["videos"]["f1"] = {**base, "source": "cc", "role": "footage", "views": 9 ** 9, "editing": {"picture_changes_per_min": 999}}
R.save("tmrw", lib)
own, cc = R.patterns("tmrw"), R.patterns("tmrw", cc=True)
assert any("picture changes/min: median 20 on the stronger half vs 20" in p for p in own), own
assert any("picture changes/min" in p and "42" in p for p in cc) and not any("999" in p for p in cc), cc
tq = R.techniques("tmrw")
assert len(tq) == 2 and any("'slow cinematic, narrated' (2 studied videos" in t for t in tq) and not any("999" in t for t in tq), tq
txt = R.text("tmrw")
assert "OUR OWN VIDEOS" in txt and "CREATIVE COMMONS" in txt and "Never reuse" in txt
assert R.text("lab") == "", "one channel's research never shows up in another's"
rec = R.combine({"source": "cc"}, {"transcript": {"segments": [{"start": 0, "text": "their exact words"}]}, "reel": {"duration": 3}}, {}, [])
assert rec["transcript"] is None and rec["ending"]["last_words"] is None, "never keep another creator's script"

# 6. run(): media deleted even when the analysis fails; refused items remembered with the reason
made = []
C.find = lambda b: [{"src": "ia", "id": "x1", "title": "Test film", "popularity": 50000, "unit": "downloads", "category": "q"},
                    {"src": "ia", "id": "bad", "title": "Bad", "popularity": 90000, "unit": "downloads", "category": "q"}]
C.resolve = lambda c: (None, "uploader is not a trusted original publisher") if c["id"] == "bad" else \
    ({"url": "https://archive.org/download/x1/a.mp4", "licence": "public domain", "origin": "original publisher (nasa)", "page": "p1", "creator": "NASA", "popularity": 50000}, "")


class FakeResp:
    def __init__(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def read(self, n=-1): return b""


C.urllib.request.urlopen = lambda *a, **k: FakeResp()
orig = R.analyse


def boom(brand, f, meta, work=None):
    made.append(f.parent)
    raise RuntimeError("analysis failed")


R.analyse = boom
C.production_running = lambda: None
C._free_ram_mb = lambda: 10 ** 6
out = C.run("tmrw", 1, log=lambda *_: None)
assert "not finished" in out[0] and made and not made[0].exists(), "temporary media is always deleted"
sk = R.load("tmrw")["cc_skipped"]
assert "x1" in sk and "trusted" in sk["bad"], "a real failure is recorded with its reason"
R.analyse = orig
# 7. relevance: a search hit must really be about the channel's category
assert C.relevant("injection molding process", "Injection moulding of a plastic part")
assert not C.relevant("psychology animation", "JackJohnsonNew.ogv", "music video by a fan")
assert C.relevant("body language explained", "Body language in negotiations")

# 8. lessons + report: per channel, with publisher, popularity, licence, approach, resources, failures
rich = {"narration": {"has_speech": True, "words_per_minute": 128, "pauses": {"count": 9}}, "opening_hook": {"speech_starts_s": 0.2},
        "music_and_sound": {"music_share": .6, "loudness": {"range_lu": 11}}, "editing": {"picture_changes_per_min": 3},
        "visual": {"still_share": .7, "palette": ["#112233", "#445566"], "contrast": 40, "colourfulness": 20}, "captions": {"on_screen_text_share": .1}}
ls = C.lessons(rich, {"wpm": 160, "cpm": 50})
assert any("128 words/min (ours 160)" in x and "calm" in x for x in ls) and any("still pictures" in x for x in ls) and any("swells" in x for x in ls), ls
lib = R.load("tmrw")
lib["videos"]["c0"].update({"title": "Rocket explainer", "creator": "NASA", "licence": "public domain", "origin": "original publisher (nasa)",
                            "source_site": "Internet Archive", "popularity_unit": "downloads", "role": "reference", "resources": {"peak_memory_mb": 410}})
lib["cc_failures"] = [{"date": "2026-12-31", "title": "Big film", "reason": "postponed: only 200 MB of memory free", "retry": True}]
R.save("tmrw", lib)
rep = C.report().read_text(encoding="utf-8")
assert "## Tomorrow Explained" in rep and "Rocket explainer" in rep and "Publisher: NASA" in rep and "peak memory 410 MB" in rep
assert "What this channel can learn" in rep and "retried next run" in rep and "## The Mind Lab" in rep, rep[:600]
# 9. a named film must be that film; a copy of a CC BY film is labelled as a copy
assert "Archive copy" in C.origin_ia({"metadata": {"collection": ["opensource_movies"], "title": "Sprite Fright Open Movie", "uploader": "someone@x.org",
                                                    "licenseurl": "https://creativecommons.org/licenses/by/4.0/"}})[1]
f = C.CATEGORIES["mot"]["films"]
assert not any(re.match(re.escape(x) + r"(\b|$)", "A Case of Spring Fever", re.I) for x in f) and any(re.match(re.escape(x) + r"(\b|$)", "Spring - Blender Open Movie", re.I) for x in f)
# 10. retry queue: temporary failures (rate limits, low memory) are retried first next run; given up after RETRY_MAX
R.DATA = Path(tempfile.mkdtemp())
C.find = lambda b: [{"src": "commons", "id": "File:R.webm", "title": "R", "popularity": None, "unit": "plays", "category": "x"}]
C.resolve = lambda c: (None, "could not be checked (HTTP Error 429: Too Many Requests)")
C.run("lab", 1, log=lambda *_: None)
q = R.load("lab")["cc_retry"]
assert q["File:R.webm"]["attempts"] == 1 and "429" in q["File:R.webm"]["last"]
C.find = lambda b: []                                      # gone from search: still retried from the queue
seen = []
C.resolve = lambda c: (seen.append(c["id"]), (None, "could not be checked (HTTP Error 429)"))[1]
for _ in range(C.RETRY_MAX - 1):
    C.run("lab", 1, log=lambda *_: None)
assert seen == ["File:R.webm"] * (C.RETRY_MAX - 1) and "File:R.webm" not in R.load("lab")["cc_retry"]
assert "gave up after 5 attempts" in R.load("lab")["cc_skipped"]["File:R.webm"]

# 11. waiting for memory / production before a video; postponed into the retry queue, never dropped
C._free_ram_mb = lambda: 100
waits = []
PMAX = C.LIMITS["pause_max_min"]
assert "only 100 MB" in C.wait_for_room(log=lambda *_: None, sleep=lambda s: (waits.append(s), C.LIMITS.update(pause_max_min=0)))
C.LIMITS["pause_max_min"] = PMAX
C._free_ram_mb = lambda: 10 ** 6
C.production_running = lambda: "blender.exe (pid 1)"
C.LIMITS["pause_max_min"] = 0
assert "video production running" in C.wait_for_room(log=lambda *_: None, sleep=lambda s: None)
C.LIMITS["pause_max_min"] = PMAX
C.production_running = lambda: None
assert C.wait_for_room(log=lambda *_: None, sleep=lambda s: None) is None

# 12. the library only grows: a damaged file falls back to its backup; a save that drops videos is refused
R.DATA = Path(tempfile.mkdtemp())
R.save("acorn", {"videos": {"a": {}}})
R.save("acorn", {"videos": {"a": {}, "b": {}}})
try:
    R.save("acorn", {"videos": {}})
    raise AssertionError("a save that empties the library must be refused")
except RuntimeError as e:
    assert "would remove 2" in str(e)
R._lib_file("acorn").write_text("{broken", encoding="utf-8")
assert set(R.load("acorn")["videos"]) == {"a"}, "the last good copy is used"
R._lib_file("acorn").with_suffix(".json.bak").write_text("{broken", encoding="utf-8")
try:
    R.load("acorn")
    raise AssertionError("both unreadable: must stop, never start an empty library")
except RuntimeError:
    pass

# 13. pause -> automatic resume -> stop, on a real child process
import subprocess as sp
import psutil
child = sp.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
C.production_running = lambda: None
mon = C._Monitor()
C.LIMITS.update(pause_free_mb=10 ** 9, resume_free_mb=10 ** 9 + 1)          # "too little memory": must pause
mon.start()
import time as _t
_t.sleep(3)
assert psutil.Process(child.pid).status() == psutil.STATUS_STOPPED, "WatchReel/FFmpeg are paused when memory is low"
C.LIMITS.update(pause_free_mb=0, resume_free_mb=0)                         # memory is back: must resume by itself
_t.sleep(3)
assert psutil.Process(child.pid).status() != psutil.STATUS_STOPPED, "resumed automatically"
C.LIMITS["max_mb"] = 1                                                     # research over its own limit: stopped, memory freed
_t.sleep(3)
mon.stop()
assert child.poll() is not None and "limit 1" in mon.stopped and mon.paused_s >= 2, (mon.stopped, mon.paused_s)
C.LIMITS.update(max_mb=1200, pause_free_mb=300, resume_free_mb=600)
# 14. what counts as video production on the laptop: Blender itself and factory jobs - not the Blender MCP helper
assert C.PRODUCTION_NAMES.search("blender.exe") and not C.PRODUCTION_NAMES.search("uv.exe") and not C.PRODUCTION_NAMES.search("mcp-for-blender.exe")
assert not C.PRODUCTION.search("uv.exe tool uvx mcp-for-blender") and C.PRODUCTION.search("python -m uvicorn worker.app:app --port 8000")
assert C.LIMITS["pause_max_min"] * 2 + 20 <= 60, "wait + pause + analysis always fit inside the nightly's per-channel limit"
# 15. research becomes directions for the writer's own script fields, per channel, never crossing channels
R.DATA = Path(tempfile.mkdtemp())
ref = {"source": "cc", "role": "reference", "duration_s": 120, "approach": "slow cinematic, narrated", "views": 9000,
       "opening_hook": {"speech_starts_s": 3.0}, "narration": {"has_speech": True, "words_per_minute": 140, "pauses": {"count": 20}},
       "editing": {"hard_cuts": 4}, "visual": {"still_share": .7}, "captions": {"on_screen_text_share": .3},
       "music_and_sound": {"music_share": .2, "loudness": {"range_lu": 4}}, "ending": {"call_to_action": False}}
R.save("lab", {"videos": {"r1": ref, "o1": {"source": "own", "narration": {"words_per_minute": 175}, "duration_s": 60, "editing": {"hard_cuts": 20}}}})
R.save("mot", {"videos": {"m1": {**ref, "approach": "fast-cut, music-led", "narration": {"has_speech": False}, "editing": {"hard_cuts": 30},
                                 "music_and_sound": {"music_share": .9, "loudness": {"range_lu": 20}}}}})
d = R.directions("lab")
need = ("HOOK", "NARRATION", "PACING AND EDITING", "VISUALS AND ANIMATION", "SOUND DESIGN", "STORYTELLING")
assert all(any(x.startswith(k) for x in d) for k in need), d
assert any("140 words a minute - ours now 175" in x for x in d) and any("about 2 lines a minute" in x for x in d), d
assert any("held still pictures" in x and "calm held" in x for x in d)
lab_txt, mot_txt = R.text("lab"), R.text("mot")
assert "fast-cut, music-led" not in lab_txt and "slow cinematic, narrated" not in mot_txt, "never another channel's style"
assert "own rules, format and audience always come first" in lab_txt and R.text("ntm") == ""
assert any("without narration" in x for x in R.directions("mot"))

# 16. licences: trusted publishers' NC/ND items refused too; attribution recorded
assert not C.origin_ia({"metadata": {"collection": ["nasa"], "title": "X", "licenseurl": "http://creativecommons.org/licenses/by-nc-nd/3.0/"}})[0]
assert not C.origin_commons(em("CC BY-NC-SA 4.0", "Own work", "TED-Ed"), "TED-Ed lesson")[0]
assert C.origin_commons(em("CC BY-SA 4.0", "Own work", "A"), "x")[0] and C.origin_commons(em("Public domain", "Own work", "A"), "x")[0]
assert "attribution" in open(C.__file__, encoding="utf-8").read()
print("cc research ok")

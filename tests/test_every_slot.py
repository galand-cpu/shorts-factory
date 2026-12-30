"""Offline: every channel makes its full daily count (owner, 2026-12-25).
1. each channel runs as its own parallel job with its own queue (no more cancelled waiting runs)
2. a channel that falls behind makes up to 2 Shorts in one run, never more; the targets themselves don't change
3. a failed or 7/10-rejected Short gets one more try in the same run
4. a failed long video is tried again in the next run (it used to count as made)
5. Instagram finds a video's file among several channel artifacts from one run"""
import io
import json
import os
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("CPF_TOKEN", "test")
from ci import run as R  # noqa: E402


def fake_root(jobs: list[dict], live: dict) -> Path:
    t = Path(tempfile.mkdtemp())
    (t / "brand" / "story").mkdir(parents=True)
    (t / "brand" / "story" / "live.json").write_text(json.dumps(live))
    (t / "brand" / "story" / "longform.json").write_text(json.dumps({"lab": "daily"}))
    for i, j in enumerate(jobs):
        d = t / "output" / f"{date.today().isoformat()}-{i:04d}-{j['brand']}"
        d.mkdir(parents=True)
        (d / "job.json").write_text(json.dumps(j))
    return t


def runs_left():
    assert R.runs_left_today(0) == 10      # 00:23 ... 18:23
    assert R.runs_left_today(12) == 4      # 12:23, 14:23, 16:23, 18:23
    assert R.runs_left_today(18) == 1
    assert R.runs_left_today(22) == 1      # never 0: a late run still counts as one


def catch_up_only_when_behind():
    old = R.ROOT
    try:
        R.ROOT = fake_root([{"brand": "mot", "kind": "story", "status": "published"},
                            {"brand": "mot", "kind": "story", "status": "rejected"},
                            {"brand": "mot", "kind": "story", "status": "failed"}], {"mot": 3, "ntm": 3, "lab": 2})
        assert R.shorts_owed("mot") == 2                 # rejected and failed don't count as made
        assert R.shorts_this_run("mot", hour=8) == 1     # plenty of runs left: the normal 1 per run
        assert R.shorts_this_run("mot", hour=18) == 2    # last run, 2 owed: catch up, but never more than 2
        assert R.shorts_this_run("ntm", hour=18) == 2    # 3 owed at the last run: still at most 2
        R.ROOT = fake_root([{"brand": "lab", "kind": "explain", "status": "published"}] * 2, {"lab": 2})
        assert R.shorts_this_run("lab", hour=18) == 0    # target met: nothing extra is ever made
    finally:
        R.ROOT = old


def retry_after_a_rejected_try():
    calls = []
    old = R.produce_story, R.shorts_this_run, R.ROOT
    R.REMAKE_PAUSE_S = 0
    try:
        R.ROOT = fake_root([], {"mot": 3})
        R.shorts_this_run = lambda b, hour=None: 1
        R.produce_story = lambda b: calls.append(b) or len(calls) > 1     # first try rejected, second passes
        assert R.produce_shorts("mot") == 1 and len(calls) == 2
        calls.clear()
        R.produce_story = lambda b: calls.append(b) or False              # every try fails: remade right away, up to 3 extra goes (owner 2026-12-30)
        assert R.produce_shorts("mot") == 0 and len(calls) == 1 + R.REMAKES
        calls.clear()
        R.shorts_this_run = lambda b, hour=None: 2
        R.produce_story = lambda b: calls.append(b) or True
        assert R.produce_shorts("mot") == 2 and len(calls) == 2           # behind: 2 made, no extra
        calls.clear()
        R.shorts_this_run = lambda b, hour=None: 0
        assert R.produce_shorts("mot") == 0 and not calls                 # target met: nothing made
    finally:
        R.produce_story, R.shorts_this_run, R.ROOT = old


def failed_long_video_is_retried():
    src = (ROOT / "ci" / "run.py").read_text(encoding="utf-8")
    block = src[src.index("def produce_explain"):src.index("def produce_story")]
    done = src[src.index("def long_done"):src.index("def longs_owed")]      # the count moved into long_done() (2026-12-30)
    assert 'j.get("form") == "long"' in done and 'j.get("status") in ("ready", "published")' in done and "long_done(brand)" in block
    assert "produce_shorts(brand)" in block and "time_for_more()" in block


def media_found_among_channel_artifacts():
    def zip_with(name):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr(f"{name}/social.mp4", b"video")
        return b.getvalue()
    arts = {"artifacts": [{"name": "media-9-ntm", "archive_download_url": "ntm"},
                          {"name": "media-9-mot", "archive_download_url": "mot"}]}
    t = Path(tempfile.mkdtemp())
    (t / "output").mkdir()
    old = R.ROOT, R._download_artifact, R.urllib.request.urlopen, R.pipeline.job_dir, dict(os.environ)
    try:
        R.ROOT = t
        R.pipeline.job_dir = lambda jid: t / "output" / jid
        R._download_artifact = lambda url, hdr: zip_with("2026-12-25-1054-mot" if url == "mot" else "2026-12-25-1027-ntm")
        R.urllib.request.urlopen = lambda req, timeout=30: io.BytesIO(json.dumps(arts).encode())
        os.environ.update(GITHUB_REPOSITORY="x/y", GITHUB_TOKEN="t")
        R.fetch_media({"job_id": "2026-12-25-1054-mot", "media_run": "9"})
        assert (t / "output" / "2026-12-25-1054-mot" / "social.mp4").exists()      # used to stop at the first artifact
    finally:
        R.ROOT, R._download_artifact, R.urllib.request.urlopen, R.pipeline.job_dir = old[:4]
        os.environ.clear(); os.environ.update(old[4])


def workflow_runs_channels_side_by_side():
    import yaml
    wf = (ROOT / ".github" / "workflows" / "factory.yml").read_text(encoding="utf-8")
    job = yaml.safe_load(wf)["jobs"]["run"]
    assert '["lab","tmrw","cpf","ntm","mot"]' in job["strategy"]["matrix"]["brand"]
    assert job["strategy"]["fail-fast"] is False                       # one channel failing never stops the others
    assert "matrix.brand" in job["concurrency"]["group"]               # each channel has its own queue
    assert "matrix.brand" in job["env"]["ONLY_BRAND"]
    assert job["timeout-minutes"] < 180
    assert "media-${{ github.run_id }}${{ matrix.brand" in wf          # one video artifact per channel, no name clash
    assert "strategy.job-index" in wf                                  # staggered starts for the one-at-a-time free AI
    live = json.loads((ROOT / "brand" / "story" / "live.json").read_text(encoding="utf-8"))
    assert live == {"ntm": 3, "cpf": 1, "mot": 3, "lab": 2, "tmrw": 2}  # the daily targets are unchanged


for t in (runs_left, catch_up_only_when_behind, retry_after_a_rejected_try, failed_long_video_is_retried,
          media_found_among_channel_artifacts, workflow_runs_channels_side_by_side):
    t()
    print("ok", t.__name__)
print("every slot filled (parallel channels, catch-up, retry, long retry, media lookup): all checks passed")

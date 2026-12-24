"""Offline: today's duplicate-upload bugs (2026-12-24) cannot happen again.
1. a changed file outside the records no longer blocks the save (pull --autostash)
2. the records are saved straight after each upload (a run stopped later keeps them)
3. a title already on the channel in the last 3 days is not uploaded again
4. cancelling a scheduled video clears its publish time"""
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("CPF_TOKEN", "test")


def git(cwd, *a):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stderr)
    return r.stdout


def checkpoint_survives_dirty_files():
    from ci import run as R
    t = Path(tempfile.mkdtemp())
    remote, a, b = t / "remote.git", t / "a", t / "b"
    git(t, "init", "-q", "--bare", "-b", "main", str(remote))
    git(t, "clone", "-q", str(remote), str(a))
    for d in (a,):
        git(d, "config", "user.email", "t@t"), git(d, "config", "user.name", "t")
    (a / "output").mkdir(); (a / "brand" / "explain").mkdir(parents=True); (a / "data").mkdir()
    (a / "data" / "x.json").write_text("1"); (a / "output" / ".keep").write_text("")
    git(a, "add", "-A"); git(a, "commit", "-qm", "init"); git(a, "push", "-q", "origin", "HEAD:main")
    git(t, "clone", "-q", str(remote), str(b)); git(b, "config", "user.email", "t@t"); git(b, "config", "user.name", "t")
    (b / "output" / "other.json").write_text("someone else's run"); git(b, "add", "-A"); git(b, "commit", "-qm", "other"); git(b, "push", "-q")
    # run A: uploaded a video, its record is new, AND a file outside the records is changed (what blocked the save today)
    (a / "output" / "2026-12-24-0620-mot").mkdir()
    (a / "output" / "2026-12-24-0620-mot" / "job.json").write_text('{"youtube_id": "GlS9uLKozeU"}')
    (a / "data" / "x.json").write_text("changed, not a record")
    old = R.ROOT, dict(os.environ)
    R.ROOT = a
    os.environ.update(GITHUB_ACTIONS="true", GITHUB_REF_NAME="main", TASK="produce", GITHUB_RUN_ID="1")
    try:
        assert R.checkpoint("2026-12-24-0620-mot")
    finally:
        R.ROOT = old[0]; os.environ.clear(); os.environ.update(old[1])
    files = git(t, "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "main")
    assert "output/2026-12-24-0620-mot/job.json" in files and "output/other.json" in files, files
    assert (a / "data" / "x.json").read_text() == "changed, not a record"        # the other change is kept, not committed
    assert "status: 2026-12-24-0620-mot uploaded" in git(t, "--git-dir", str(remote), "log", "-1", "--format=%s", "main")
    print("  record saved right after upload, even with another changed file and a newer remote")


def workflow_save_uses_autostash():
    y = (ROOT / ".github/workflows/factory.yml").read_text(encoding="utf-8")
    assert "git pull -q --rebase --autostash -X theirs" in y and "git add -A output topics brand/explain" in y
    print("  end-of-run save: --autostash + topic banks")


class Exec:
    def __init__(self, v): self.v = v
    def execute(self): return self.v


class FakeYT:
    def __init__(self, uploads):
        self.uploads, self.inserted, self.updated = uploads, [], []
    def channels(self): return self
    def playlistItems(self): return self
    def videos(self): return self
    def list(self, part="", **k):
        if "mine" in k:
            return Exec({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        if "playlistId" in k:
            return Exec({"items": [{"snippet": {"title": t, "publishedAt": d, "resourceId": {"videoId": i}}} for i, t, d in self.uploads]})
        return Exec({"items": [{"status": {"privacyStatus": "private", "publishAt": "2026-12-24T22:00:00Z", "embeddable": True}}]})
    def insert(self, **k):
        self.inserted.append(k); raise AssertionError("must not upload a duplicate")
    def update(self, part, body):
        self.updated.append(body); return Exec({})


def duplicate_guard():
    from worker import youtube
    now = datetime.now(timezone.utc)
    iso = lambda d: (now - timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
    yt = FakeYT([("QREWVDL0eU0", "HDPE Moulding Shrinkage: What to Expect #Shorts", iso(0.2)), ("OLD", "What one tiny flame can do #Shorts", iso(9))])
    assert youtube.already_uploaded(yt, "HDPE moulding shrinkage - what to expect") == "QREWVDL0eU0"
    assert youtube.already_uploaded(yt, "What one tiny flame can do #Shorts") is None          # 9 days ago: a fair re-use
    assert youtube.already_uploaded(yt, "A brand new title") is None
    class Statuses(FakeYT):          # 2 copies: the newest is hidden by the owner -> point at the public one
        def list(self, part="", **k):
            if "id" in k and "," in k["id"]:
                return Exec({"items": [{"id": "HIDDEN", "status": {"privacyStatus": "private"}}, {"id": "QREWVDL0eU0", "status": {"privacyStatus": "public"}}]})
            return super().list(part, **k)
    two = Statuses([("HIDDEN", "HDPE Moulding Shrinkage: What to Expect #Shorts", iso(0.1)), ("QREWVDL0eU0", "HDPE Moulding Shrinkage: What to Expect #Shorts", iso(0.3))])
    assert youtube.already_uploaded(two, "HDPE Moulding Shrinkage: What to Expect") == "QREWVDL0eU0"
    import googleapiclient.discovery as gd
    orig_build, orig_creds, orig_check = gd.build, youtube._creds, youtube.check_channel
    gd.build = lambda *a, **k: yt
    youtube._creds = lambda b: None
    youtube.check_channel = lambda b: None
    try:
        res = youtube.upload(Path("nothing.mp4"), "HDPE Moulding Shrinkage: What to Expect #Shorts", "d", [], brand="cpf", publish_at="2026-12-25T14:00:00Z")
        assert res["duplicate_prevented"] and res["youtube_id"] == "QREWVDL0eU0" and not yt.inserted
        youtube.cancel_scheduled("h7PwAQAowoU", "cpf")
        st = yt.updated[-1]["status"]
        assert st["privacyStatus"] == "private" and "publishAt" in st and st["publishAt"] is None
    finally:
        gd.build, youtube._creds, youtube.check_channel = orig_build, orig_creds, orig_check
    print("  same title in the last 3 days -> the existing video is reused, nothing uploaded; cancel clears the publish time")


if __name__ == "__main__":
    workflow_save_uses_autostash()
    duplicate_guard()
    checkpoint_survives_dirty_files()
    print("save fix (autostash, save after upload, duplicate guard, cancel clears time): all checks passed")

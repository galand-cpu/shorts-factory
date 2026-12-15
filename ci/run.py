"""GitHub Actions driver: does what the laptop's n8n flows did, so videos are made with the laptop off.

  python -m ci.run produce   make up to one Notice the Mind and one CanPolymer video (3 a day each)
  python -m ci.run poll      phone taps (Cancel / Approve / Reject) and due Instagram + Facebook posts
  python -m ci.run test      render one queued CanPolymer script, no cloud, no uploads (smoke test)

The worker API runs in-process (FastAPI TestClient): same endpoints and rules as on the laptop.
Secrets come from GitHub Secrets via config/secrets/ (written by the workflow, never committed).
Run logs are public, so every secret value is masked first and messages stay short.
"""
from __future__ import annotations

import io
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "config" / "secrets"
GH = bool(os.environ.get("GITHUB_ACTIONS"))


def _mask_secrets() -> None:
    vals = []
    env = SECRETS / "worker.env"
    if env.exists():
        for ln in env.read_text(encoding="utf-8").splitlines():
            if "=" in ln and not ln.lstrip().startswith("#"):
                vals.append(ln.split("=", 1)[1].strip())
    for f in SECRETS.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        d = d.get("installed", d.get("web", d))
        vals += [str(v) for k, v in d.items() if k in ("token", "refresh_token", "client_secret", "client_id")]
    vals.append(os.environ.get("GATEWAY_TOKEN", ""))
    if GH:
        for v in vals:
            if v and len(v) >= 6 and not v.lower().startswith("http") and v not in ("0", "1"):
                print(f"::add-mask::{v}", flush=True)


_mask_secrets()
os.environ["WORKER_TOKEN"] = secrets.token_urlsafe(24)   # in-process only

from fastapi.testclient import TestClient  # noqa: E402
from worker import app as A, notify, pipeline, youtube  # noqa: E402

C = TestClient(A.app, headers={"X-CPF-Token": os.environ["WORKER_TOKEN"]})
NEW_MEDIA = ROOT / "output" / "_new_media.txt"   # job ids whose social.mp4 this run uploads as an artifact


def log(*a) -> None:
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def ping(title: str, msg: str, tags: str = "warning") -> None:
    try:
        notify.send(title, msg, tags=tags)
    except Exception as e:  # noqa: BLE001
        log("ntfy failed:", type(e).__name__)


def api(method: str, path: str, **kw) -> dict:
    r = C.request(method, path, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json()


def gateway(path: str, body: dict, timeout: int = 330, tries: int = 3) -> dict:
    """The cloud n8n (ideas, scripts) via its token-protected gateway. Gemini is sometimes briefly
    overloaded (the cloud answers 500/503), so retry a few times, 90 s apart."""
    for i in range(tries):
        try:
            return _gateway_once(path, body, timeout)
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                raise
            log(f"cloud busy ({e.code}) on {path}, retrying in 90 s")
            time.sleep(90)


def _gateway_once(path: str, body: dict, timeout: int) -> dict:
    req = urllib.request.Request(os.environ["GATEWAY_URL"].rstrip("/") + "/" + path, method="POST",
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json",
                                          "X-GH-Gateway": os.environ["GATEWAY_TOKEN"]})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read().decode("utf-8") or "{}"
    d = json.loads(txt)
    return d[0] if isinstance(d, list) and d else d


def wait_job(job_id: str, hours: float = 2.5) -> dict:
    """The render runs on a worker thread; wait for it (the laptop flow polled every few minutes)."""
    end = time.time() + hours * 3600
    last = ""
    while time.time() < end:
        j = api("GET", f"/jobs/{job_id}")
        if j["status"] in ("ready", "failed"):
            return j
        if j.get("step") != last:
            last = j.get("step")
            log(f"  {job_id}: {last}")
        time.sleep(15)
    raise RuntimeError(f"{job_id} still '{j.get('status')}' at '{j.get('step')}' after {hours} h")


def keep_media(job_id: str) -> None:
    """social.mp4 survives between runs as a GitHub artifact; remember which run holds it."""
    pipeline.social_copy(job_id)
    job = pipeline.load_job(job_id)
    job["media_run"] = os.environ.get("GITHUB_RUN_ID", "")
    pipeline.save_job(job)
    with NEW_MEDIA.open("a", encoding="utf-8") as f:
        f.write(job_id + "\n")


# ------------------------------------------------------------------ Notice the Mind (was NTM 03)
def produce_ntm() -> None:
    st = api("GET", "/auto/today", params={"brand": "ntm", "max": 3})
    if st["done"]:
        log(f"NTM: nothing to do (made today {st['made_today']}, waiting {st['waiting']})")
        return
    for attempt in range(5):  # a rejected idea is retried right away, at most 5 per run
        nxt = gateway("ntm-next", {})
        if not nxt.get("has_idea"):
            log("NTM: no idea waiting in the cloud")
            return
        idea, gate = nxt["idea"], nxt.get("gate") or {}
        if gate.get("passed"):
            break
        gateway("ntm-status", {"ideaId": idea["ideaId"], "status": "auto-skipped"})
        ping("Idea skipped by the quality gate",
             f"{idea.get('title','')}\n{gate.get('reasons','')}\n{gate.get('problems') or ''}\nTrying the next idea now.",
             tags="wastebasket")
        log(f"NTM: idea skipped by gate (attempt {attempt + 1})")
    else:
        return
    saved = api("POST", "/ideas", json=idea)
    r = api("POST", f"/ideas/{saved['code']}/make", json={})
    gateway("ntm-status", {"ideaId": r["ideaId"], "status": "making"})
    log(f"NTM: rendering {r['job_id']} - {idea.get('title','')}")
    job = wait_job(r["job_id"])
    if job["status"] != "ready":
        log("error:", str(job.get("error"))[-1200:])
        ping("Notice the Mind video failed", f"{job['job_id']} failed at '{job.get('step')}': {str(job.get('error'))[:300]}")
        raise RuntimeError(f"NTM job failed at {job.get('step')}")
    res = api("POST", f"/auto/{job['job_id']}/schedule",
              json={"slots": ["08:00", "13:00", "19:00"], "min_hours": 5})
    keep_media(job["job_id"])
    gateway("ntm-status", {"ideaId": res.get("ideaId") or r["ideaId"], "status": "scheduled"})
    log(f"NTM: scheduled {res.get('youtube_id')} for {res.get('publish_at')}")


# ------------------------------------------------------------------ CanPolymer (was CPF 01 + CPF 02)
def produce_cpf(upload: bool = True) -> None:
    from datetime import date
    made = [j for j in (json.loads(p.read_text(encoding="utf-8"))
                        for p in (ROOT / "output").glob(f"{date.today().isoformat()}-*/job.json"))
            if j.get("brand") == "cpf" and j.get("status") != "failed"]
    if len(made) >= 3:
        log(f"CPF: nothing to do (made today {len(made)})")
        return
    q = api("GET", "/queue/cpf")
    if q["need"] and upload:
        try:
            s = gateway("cpf-script", {"titles": q["titles"]})
            if s.get("script"):
                log("CPF: queued new script", api("POST", "/queue/cpf", json=s["script"]).get("queued"))
        except Exception as e:  # noqa: BLE001 - production carries on from the queue
            log("CPF: script writer unavailable:", str(e)[:200])
    r = api("POST", "/jobs", json={"mode": "daily"})
    log(f"CPF: rendering {r['job_id']}")
    job = wait_job(r["job_id"])
    if job["status"] != "ready":
        log("error:", str(job.get("error"))[-1200:])
        err = pipeline.job_dir(job["job_id"]) / "error.log"
        if err.exists():
            log(err.read_text(encoding="utf-8")[-2500:])
        if upload:
            ping("CanPolymer video failed", f"{job['job_id']} failed at '{job.get('step')}': {str(job.get('error'))[:300]}")
        raise RuntimeError(f"CPF job failed at {job.get('step')}")
    log(f"CPF: ready - {job.get('title')} (QA ok)")
    if not upload:
        return
    s = json.loads((pipeline.job_dir(job["job_id"]) / "script.json").read_text(encoding="utf-8"))
    res = youtube.upload(pipeline.job_dir(job["job_id"]) / "final.mp4", s["title"][:90] + " #Shorts",
                         (s.get("description") or s.get("summary", "")) + "\n\n" + A.FOOTER["cpf"],
                         s.get("tags", []), "private", brand="cpf")
    job = pipeline.load_job(job["job_id"])
    job.update(status="awaiting", step="awaiting approval (phone)", **res)
    pipeline.save_job(job)
    keep_media(job["job_id"])
    notify.approval_request(s["title"], job["approve_code"], res["youtube_id"])
    log(f"CPF: uploaded private {res['youtube_id']}, approval request sent (code {job['approve_code']})")


# ------------------------------------------------------------------ phone taps + social posts (was NTM 04)
def fetch_media(job: dict) -> None:
    """Download the artifact holding this job's social.mp4 (GitHub keeps them 7 days)."""
    d = pipeline.job_dir(job["job_id"])
    if (d / "social.mp4").exists() or not job.get("media_run"):
        return
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    hdr = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}
    url = f"https://api.github.com/repos/{repo}/actions/runs/{job['media_run']}/artifacts"
    arts = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30).read())
    for a in arts.get("artifacts", []):
        if a["name"].startswith("media") and not a.get("expired"):
            data = urllib.request.urlopen(urllib.request.Request(a["archive_download_url"], headers=hdr), timeout=300).read()
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    if n.startswith(job["job_id"] + "/"):
                        z.extract(n, ROOT / "output")
            return


def ready_media() -> None:
    """Make sure every post that is due soon has its video on disk; if not, try again in 20 minutes."""
    from datetime import datetime, timedelta, timezone
    soon = datetime.now(timezone.utc) + timedelta(minutes=15)
    for p in sorted((ROOT / "output").glob("*/job.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        due = [k for k in ("ig", "fb") if j.get(f"{k}_status") == "waiting"
               and datetime.fromisoformat(j[f"{k}_due"].replace("Z", "+00:00")) <= soon]
        if not due or j.get("cancelled"):
            continue
        try:
            fetch_media(j)
        except Exception as e:  # noqa: BLE001
            log("media download failed for", j["job_id"], type(e).__name__)
        if not (pipeline.job_dir(j["job_id"]) / "social.mp4").exists():
            later = (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat()
            for k in due:
                j[f"{k}_due"] = later
            pipeline.save_job(j)


def poll() -> None:
    # 1) CanPolymer Approve / Reject taps.
    from datetime import datetime, timezone
    try:
        taps = notify.poll_cancels(since="12h", suffix="approve", words=("APPROVE", "REJECT"))
    except Exception as e:  # noqa: BLE001 - try again on the next poll
        log("approval check failed:", type(e).__name__, str(e)[:120])
        taps = []
    for msg_id, word, code in taps:
        job = pipeline.find_by_code(code)
        if job and word == "REJECT" and job.get("status") == "awaiting":
            job.update(status="rejected", step="rejected on phone")
            pipeline.save_job(job)
            ping("Rejected - stays private", job.get("title", code), tags="no_entry")
        elif job and word == "APPROVE" and job.get("status") == "awaiting":
            youtube.set_public(job["youtube_id"], "cpf")
            job.update(status="published", privacy="public", step="approved on phone")
            A._queue_social(job, datetime.now(timezone.utc).isoformat())
            pipeline.save_job(job)
            ping("Approved - now public", f"{job.get('title','')}\n{job.get('youtube_url','')}", tags="white_check_mark")
        notify.mark_seen(msg_id)
        log(f"poll: {word} {code}")
    # 2) Cancel taps on scheduled videos, then Instagram/Facebook posts that are due (same as the laptop).
    ready_media()
    r = api("POST", "/auto/poll-cancels", params={"brand": "ntm"})
    if r.get("cancelled") or r.get("instagram"):
        log("poll:", json.dumps(r)[:600])


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "produce"
    NEW_MEDIA.parent.mkdir(parents=True, exist_ok=True)
    ok = True
    if cmd == "produce":
        only = os.environ.get("ONLY_BRAND", "")
        for name, fn in (("ntm", produce_ntm), ("cpf", produce_cpf)):
            if only and only != name:
                continue
            try:
                fn()
            except Exception as e:  # noqa: BLE001 - one brand failing must not stop the other
                ok = False
                log(f"{name.upper()} FAILED:", str(e)[:500])
    elif cmd == "poll":
        poll()
    elif cmd == "test":
        produce_cpf(upload=False)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

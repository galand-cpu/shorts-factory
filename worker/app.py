"""factory-worker HTTP API (called by n8n). Run: python -m uvicorn worker.app:app --port 8000

Every request must carry header X-CPF-Token matching WORKER_TOKEN in config/secrets/worker.env.
One video job runs at a time to keep memory low; a job started while another runs waits its turn.
"""
from __future__ import annotations

import hmac
import os
import secrets
import threading
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
SECRETS_DIR = ROOT / "config" / "secrets"
ENV_FILE = SECRETS_DIR / "worker.env"


def _load_env() -> None:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    if not ENV_FILE.exists():
        ENV_FILE.write_text(f"WORKER_TOKEN={secrets.token_urlsafe(32)}\n", encoding="utf-8")
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


_load_env()
from . import facebook, instagram, notify, pipeline, trends, youtube  # noqa: E402  (after env is loaded)

TOKEN = os.environ["WORKER_TOKEN"]
PRIVACY = os.environ.get("YOUTUBE_PRIVACY", "private")
app = FastAPI(title="CanPolymer factory worker")

# Captions and footers per brand (YouTube description footer / Instagram + Facebook caption tail).
FOOTER = {"cpf": "CanPolymer - PP & PE resin supply, Canada. canpolymer.com\n#plastics #polypropylene #polyethylene",
          "ntm": "Notice the Mind - the psychology behind what people do, so you see it first.\n#Shorts #psychology",
          "mot": "Unstoppable Steps - small steps, a little tough love.\n#Shorts #motivation",
          "lab": "The Mind Lab - the psychology of everyday life, explained.\n#psychology #mindlab",
          "tmrw": "Tomorrow Explained - AI, robots and the future, explained.\n#futuretech #technology"}
SOCIAL_TAIL = {"cpf": "CanPolymer - bulk PP and PE resin sourcing for manufacturers worldwide. Quotes: canpolymer.com\n#plastics #polypropylene #polyethylene #manufacturing",
               "ntm": "Follow Notice the Mind so you see it first.\n#psychology #mindset #selfawareness",
               "mot": "Follow Unstoppable Steps for one small push a day.\n#motivation #discipline #stickman"}


def _queue_social(job: dict, due: str) -> None:
    """Mark the brand's connected Instagram / Facebook accounts to receive this video once `due` has passed."""
    brand = job.get("brand", "cpf")
    for k, mod in (("ig", instagram), ("fb", facebook)):
        if k == "ig" and brand == "cpf" and job.get("form") == "long":      # a 6-9 min 16:9 explainer is not a Reel: YouTube + Facebook only
            continue
        if mod.connected(brand) and job.get(f"{k}_status") not in ("posted", "waiting"):
            job.update({f"{k}_due": due, f"{k}_status": "waiting", f"{k}_tries": 0})

_lock = threading.Lock()


def auth(x_cpf_token: str = Header(default="")):
    if not hmac.compare_digest(x_cpf_token, TOKEN):
        raise HTTPException(401, "bad token")


class JobRequest(BaseModel):
    mode: str = "daily"


class Idea(BaseModel):
    ideaId: str
    title: str
    script: dict
    topic: str = ""
    originality: str = ""
    fact_notes: str = ""


class Reject(BaseModel):
    reason: str = ""


class Schedule(BaseModel):
    hours: float = 18.0
    slots: list[str] | None = None  # e.g. ["08:00", "13:00", "19:00"] local time: post in the next free slot
    min_hours: float = 5.0          # with slots: at least this long between upload and going public (cancel window)


class Note(BaseModel):
    title: str
    message: str = ""
    tags: str = "brain"


@app.get("/health")
def health():
    return {"ok": True, "busy": _lock.locked()}


def _launch(job: dict) -> dict:
    def run():
        with _lock:  # waits while another job renders
            pipeline.run_job(job)

    threading.Thread(target=run, daemon=True).start()
    return {"job_id": job["job_id"], "status": job["status"], "approve_code": job["approve_code"]}


@app.post("/jobs", dependencies=[Depends(auth)])
def start_job(req: JobRequest):
    return _launch(pipeline.new_job())


# ---------------------------------------------------------------- CanPolymer script queue
# The cloud writer (PSY 08) tops the queue up; CPF 01 asks GET /queue/cpf first and only orders a new
# script when fewer than 5 are waiting. Titles already used are returned so the writer avoids repeats.
@app.get("/queue/cpf", dependencies=[Depends(auth)])
def queue_status():
    import json as _json
    def titles(d):
        out = []
        for f in sorted(d.glob("*.json")):
            try:
                out.append(_json.loads(f.read_text(encoding="utf-8")).get("title", f.stem))
            except Exception:  # noqa: BLE001
                out.append(f.stem)
        return out
    pipeline.QUEUE.mkdir(parents=True, exist_ok=True)
    q = titles(pipeline.QUEUE)
    used = titles(pipeline.USED) if pipeline.USED.exists() else []
    return {"count": len(q), "need": len(q) < 5, "titles": (used + q)[-80:]}


@app.post("/queue/cpf", dependencies=[Depends(auth)])
def queue_add(script: dict):
    import json as _json
    import re as _re
    s = script.get("script", script)
    try:
        pipeline.validate_script(s)
    except pipeline.JobError as e:
        raise HTTPException(422, str(e))
    slug = _re.sub(r"[^a-z0-9-]", "", str(s["slug"]).lower())[:60] or "cpf-script"
    pipeline.QUEUE.mkdir(parents=True, exist_ok=True)
    n = 1 + max([int(f.name[:3]) for d in (pipeline.QUEUE, pipeline.USED) if d.exists()
                 for f in d.glob("[0-9][0-9][0-9]-*.json")] or [0])
    f = pipeline.QUEUE / f"{n:03d}-{slug}.json"
    f.write_text(_json.dumps(dict(s, slug=slug), indent=2, ensure_ascii=False), encoding="utf-8")
    return {"queued": f.name, "count": len(list(pipeline.QUEUE.glob("*.json")))}


# ---------------------------------------------------------------- Notice the Mind ideas
@app.post("/ideas", dependencies=[Depends(auth)])
def save_idea(idea: Idea):
    try:
        saved = pipeline.save_idea(idea.model_dump())
    except pipeline.JobError as e:
        raise HTTPException(422, str(e))
    return {"code": saved["code"], "status": saved["status"]}


@app.post("/ideas/{code}/make", dependencies=[Depends(auth)])
def make_idea(code: str):
    idea = pipeline.load_idea(code)
    if not idea:
        raise HTTPException(404, f"no idea with code {code}")
    if idea.get("job_id"):
        return {"job_id": idea["job_id"], "ideaId": idea["ideaId"], "status": "already started"}
    script = dict(idea["script"], title=idea["title"])
    job = pipeline.new_job("ntm", script, {"ideaId": idea["ideaId"], "idea_code": idea["code"]})
    idea.update(status="making", job_id=job["job_id"])
    pipeline.update_idea(idea)
    return dict(_launch(job), ideaId=idea["ideaId"])


@app.post("/ideas/{code}/skip", dependencies=[Depends(auth)])
def skip_idea(code: str):
    idea = pipeline.load_idea(code)
    if not idea:
        raise HTTPException(404, f"no idea with code {code}")
    idea["status"] = "skipped"
    pipeline.update_idea(idea)
    return {"ideaId": idea["ideaId"], "status": "skipped"}


@app.get("/jobs/{job_id}", dependencies=[Depends(auth)])
def get_job(job_id: str):
    job = pipeline.load_job(job_id)
    if not job:
        raise HTTPException(404, "no such job")
    return job


@app.get("/jobs/{job_id}/preview.mp4", dependencies=[Depends(auth)])
def preview(job_id: str):
    p = pipeline.job_dir(job_id) / "preview.mp4"
    if not p.exists():
        raise HTTPException(404, "no preview")
    return FileResponse(p, media_type="video/mp4", filename=f"{job_id}-preview.mp4")


@app.post("/approvals/{code}/approve", dependencies=[Depends(auth)])
def approve(code: str):
    job = pipeline.find_by_code(code)
    if not job:
        raise HTTPException(404, f"no video with code {code}")
    if job.get("status") == "published":
        return {"status": "published", "youtube_url": job.get("youtube_url"), "privacy": job.get("privacy"),
                "brand": job.get("brand", "cpf"), "ideaId": job.get("ideaId", "")}
    if job.get("status") != "ready":
        raise HTTPException(409, f"video {code} is '{job.get('status')}', not ready")
    _grade_gate(job)
    script = (pipeline.job_dir(job["job_id"]) / "script.json").read_text(encoding="utf-8")
    import json
    s = json.loads(script)
    brand = job.get("brand", "cpf")
    desc = (s.get("description") or s.get("summary", "")) + "\n\n" + FOOTER[brand]
    try:
        res = youtube.upload(pipeline.job_dir(job["job_id"]) / "final.mp4", s["title"][:90] + ("" if s.get("explain") == "long" else " #Shorts"), desc,
                             s.get("tags", []), PRIVACY, brand=brand)
    except youtube.NotConnected as e:
        raise HTTPException(503, str(e))
    job.update(status="published", **res)
    from datetime import datetime, timezone
    _queue_social(job, datetime.now(timezone.utc).isoformat())  # approved by a person: post to Instagram/Facebook too
    pipeline.save_job(job)
    return {"status": "published", "youtube_url": res["youtube_url"], "privacy": res["privacy"],
            "brand": brand, "ideaId": job.get("ideaId", "")}


# ---------------------------------------------------------------- autopilot (no human review)
@app.get("/auto/today", dependencies=[Depends(auth)])
def auto_today(brand: str = "ntm", max: int = 1):
    """Should the autopilot stop for now? Yes once `max` videos were made today, or `max` are already
    waiting to go public (so retries never build a growing backlog)."""
    from datetime import date, datetime, timezone
    today = date.today().isoformat()
    jobs = [j for j in (pipeline.load_job(p.parent.name) for p in pipeline.OUTPUT.glob(f"{today}-*/job.json")) if j]
    mine = [j for j in jobs if j.get("brand") == brand and j.get("ideaId") != "local-test" and not j.get("cancelled")      # a cancelled video never posts: make another (owner 2026-12-30)
            and j.get("status") in ("queued", "running", "ready", "published")]
    waiting = _scheduled_times(brand, after=datetime.now(timezone.utc))
    return {"done": len(mine) >= max or len(waiting) >= max, "made_today": len(mine), "waiting": len(waiting),
            "jobs": [j["job_id"] for j in mine]}


def _scheduled_times(brand: str, after):
    """Publish times of this brand's videos that are scheduled but not public yet."""
    from datetime import datetime
    out = []
    for p in pipeline.OUTPUT.glob("*/job.json"):
        j = pipeline.load_job(p.parent.name)
        if not j or j.get("brand") != brand or not j.get("publish_at"):
            continue
        try:
            t = datetime.fromisoformat(str(j["publish_at"]).replace("Z", "+00:00"))
        except ValueError:
            continue
        if t > after:
            out.append(t)
    return out


def _next_slot(brand: str, slots: list[str], min_hours: float):
    """Earliest HH:MM local slot at least min_hours away that no other scheduled video already uses."""
    from datetime import datetime, timedelta, timezone
    now = datetime.now().astimezone()
    taken = _scheduled_times(brand, after=now.astimezone(timezone.utc))
    earliest = now + timedelta(hours=min_hours)
    for day in range(0, 8):
        for hm in sorted(slots):
            h, m = (int(x) for x in hm.split(":"))
            cand = (now + timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if cand >= earliest and all(abs((cand - t).total_seconds()) > 1800 for t in taken):
                return cand.astimezone(timezone.utc)
    return (now + timedelta(hours=min_hours)).astimezone(timezone.utc).replace(microsecond=0)


def _grade_gate(job: dict) -> None:
    """Owner 2026-12-30: no video goes up below 7/10 on how it looks and sounds, on any channel or route. The factory
    grades while making; a video that reaches an upload without a passed grade is graded here first, or refused."""
    ls = job.get("look_sound") or {}
    if not ls.get("passed"):
        from worker.learning import av
        d = pipeline.job_dir(job["job_id"])
        try:
            ls = av.inspect(d / "final.mp4", d / "script.json", job.get("brand", "cpf"), d / "av.json")["look_sound"]
        except Exception as e:  # noqa: BLE001 - a video that cannot be checked is not posted
            ls = {"passed": False, "summary": f"look and sound NOT GRADED - FAILED: {type(e).__name__}: {str(e)[:200]}"}
        job["look_sound"] = ls
        if not ls.get("passed"):
            job.update(status="rejected", step="look and sound grade", reject_reason=str(ls.get("summary"))[:400])
        pipeline.save_job(job)
    if not ls.get("passed"):
        raise HTTPException(409, f"not uploaded: {ls.get('summary')}")


@app.post("/auto/{job_id}/schedule", dependencies=[Depends(auth)])
def auto_schedule(job_id: str, body: Schedule):
    """Upload a QA-passed video private, scheduled to go public in the next free slot (or `hours` from now)."""
    from datetime import datetime, timedelta, timezone
    import json
    job = pipeline.load_job(job_id)
    if not job:
        raise HTTPException(404, "no such job")
    if job.get("status") == "published":
        return {k: job.get(k) for k in ("youtube_id", "youtube_url", "privacy", "publish_at", "ideaId", "title")}
    if job.get("status") != "ready":
        raise HTTPException(409, f"job {job_id} is '{job.get('status')}', not ready")
    _grade_gate(job)
    brand = job.get("brand", "cpf")
    s = json.loads((pipeline.job_dir(job_id) / "script.json").read_text(encoding="utf-8"))
    footer = FOOTER[brand]
    if body.slots:
        when = _next_slot(brand, body.slots, body.min_hours)
    else:
        when = (datetime.now(timezone.utc) + timedelta(hours=body.hours)).replace(microsecond=0)
    try:
        res = youtube.upload(pipeline.job_dir(job_id) / "final.mp4", s["title"][:90] + ("" if s.get("explain") == "long" else " #Shorts"),
                             (s.get("description") or s.get("summary", "")) + "\n\n" + footer,
                             s.get("tags", []), "private", brand=brand, publish_at=when.isoformat().replace("+00:00", "Z"))
    except youtube.NotConnected as e:
        raise HTTPException(503, str(e))
    job.update(status="published", scheduled=True, **res)
    _queue_social(job, res.get("publish_at") or when.isoformat())
    pipeline.save_job(job)
    try:
        notify.scheduled(s["title"], res["youtube_id"], when.astimezone().strftime("%a %H:%M"))
    except Exception as e:  # noqa: BLE001 - the upload worked; a missed phone ping must not fail it
        res["notify_error"] = str(e)[:200]
    return dict(res, ideaId=job.get("ideaId", ""), title=s["title"])


@app.post("/notify", dependencies=[Depends(auth)])
def send_note(note: Note):
    notify.send(note.title, note.message or note.title, tags=note.tags)
    return {"ok": True}


@app.post("/auto/poll-cancels", dependencies=[Depends(auth)])
def poll_cancels(brand: str = "ntm"):
    """Handle Cancel taps from the phone: keep those scheduled videos private."""
    done = []
    for msg_id, _word, vid in notify.poll_cancels():
        try:
            owner = next((j.get("brand", brand) for j in (pipeline.load_job(p.parent.name) for p in pipeline.OUTPUT.glob("*/job.json"))
                          if j and j.get("youtube_id") == vid), brand)
            r = cancel_video(vid, owner)
            done.append({"youtube_id": vid, "ideaId": r.get("ideaId", "")})
            notify.send("Cancelled - stays private", f"Video {vid} will not go public.", tags="no_entry")
        except HTTPException as e:
            done.append({"youtube_id": vid, "error": e.detail})
        notify.mark_seen(msg_id)
    ig = _post_due_reels()
    return {"cancelled": done, "instagram": ig}


def _trend_audio(j: dict, s: dict, brand: str) -> dict | None:
    """Recommendation saved on the job (shown in reports); returns the track to attach, or None."""
    try:
        cfg = trends.engine.config()["pages"].get(brand) or {}
        rec = trends.recommend(brand, topic=s.get("title", ""), seconds=float(j.get("duration_s") or 30))
        j["ig_audio_rec"] = rec
        best = next((o for o in rec.get("options", []) if o.get("attach")), None)
        return best if (best and cfg.get("attach_music")) else None
    except Exception as e:  # noqa: BLE001 - music is a bonus; the Reel posts with its own sound
        j["ig_audio_rec"] = {"options": [], "why": f"trend engine error: {str(e)[:150]}"}
        return None


def _post_due_reels() -> list[dict]:
    """Instagram has no scheduled publishing: post each waiting Reel once its YouTube twin has gone public."""
    from datetime import datetime, timezone
    import json as _json
    out, now = [], datetime.now(timezone.utc)
    targets = [("ig", "Instagram", instagram), ("fb", "Facebook", facebook)]
    for p in sorted(pipeline.OUTPUT.glob("*/job.json")):
        j = pipeline.load_job(p.parent.name)
        if not j or j.get("cancelled"):
            continue
        for key, label, mod in targets:
            brand = j.get("brand", "cpf")
            if j.get(f"{key}_status") != "waiting" or not mod.connected(brand):
                continue
            if datetime.fromisoformat(j[f"{key}_due"].replace("Z", "+00:00")) > now:
                continue
            # Instagram refuses a Reel that is already on the linked Facebook page ("ProcessingFailedError"
            # forever), so Facebook waits until Instagram has posted or has definitely failed (3 tries).
            if key == "fb" and j.get("ig_status") == "waiting" and instagram.connected(brand):
                continue
            s = _json.loads((pipeline.job_dir(j["job_id"]) / "script.json").read_text(encoding="utf-8"))
            caption = (s.get("description") or s.get("title", "")) + "\n\n" + SOCIAL_TAIL.get(brand, "")
            try:
                audio = None
                if key == "ig":      # Trend Intelligence: a fitting licensed track; attached only when the page's attach_music is on
                    audio = _trend_audio(j, s, brand)
                j.update(mod.post_reel(pipeline.social_copy(j["job_id"]), caption, brand=brand, **({"audio": audio} if key == "ig" else {})))
                if audio:
                    trends.remember_used(brand, audio["audio_id"])
                j[f"{key}_status"] = "posted"
                out.append({"job_id": j["job_id"], key + "_url": j.get(f"{key}_url", "")})
            except Exception as e:  # noqa: BLE001
                j[f"{key}_tries"] = j.get(f"{key}_tries", 0) + 1
                if j[f"{key}_tries"] >= 3:
                    j[f"{key}_status"] = "failed"
                    notify.send(f"{label} post failed", f"{s.get('title','')}: {str(e)[:250]}", tags="warning")
                out.append({"job_id": j["job_id"], "platform": label, "error": str(e)[:200]})
            pipeline.save_job(j)
    try:
        instagram.refresh_if_needed()
    except Exception:  # noqa: BLE001
        pass
    return out


@app.post("/videos/{video_id}/cancel", dependencies=[Depends(auth)])
def cancel_video(video_id: str, brand: str = "ntm"):
    try:
        res = youtube.cancel_scheduled(video_id, brand)
    except youtube.NotConnected as e:
        raise HTTPException(503, str(e))
    except ValueError as e:
        raise HTTPException(404, str(e))
    for p in pipeline.OUTPUT.glob("*/job.json"):
        j = pipeline.load_job(p.parent.name)
        if j and j.get("youtube_id") == video_id:
            j.update(privacy="private", publish_at="", cancelled=True)
            for k in ("ig_status", "fb_status"):
                if j.get(k) == "waiting":
                    j[k] = "cancelled"
            pipeline.save_job(j)
            res["ideaId"] = j.get("ideaId", "")
    return res


@app.post("/approvals/{code}/reject", dependencies=[Depends(auth)])
def reject(code: str, body: Reject):
    job = pipeline.find_by_code(code)
    if not job:
        raise HTTPException(404, f"no video with code {code}")
    job.update(status="rejected", reject_reason=body.reason)
    pipeline.save_job(job)
    return {"status": "rejected", "brand": job.get("brand", "cpf"), "ideaId": job.get("ideaId", "")}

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
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / "config" / "secrets"
GH = bool(os.environ.get("GITHUB_ACTIONS"))


def _extra_logins() -> None:
    """The newer channels' YouTube logins travel inside worker.env as one base64 line each (YT_TOKEN_<BRAND>_B64)."""
    import base64
    env = SECRETS / "worker.env"
    if not (GH and env.exists()):
        return
    for ln in env.read_text(encoding="utf-8").splitlines():
        for brand in ("mot", "lab", "tmrw"):
            out = SECRETS / f"youtube-token-{brand}.json"
            if ln.startswith(f"YT_TOKEN_{brand.upper()}_B64=") and not out.exists():
                out.write_bytes(base64.b64decode(ln.split("=", 1)[1].strip()))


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


_extra_logins()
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
    overloaded (the cloud answers 500/503), so retry a few times, 90 s apart.
    Scripts ("story") go through the free AI chain (worker/ai.py): Gemini direct, Groq, OpenRouter free
    and this gateway, so one busy provider no longer skips a video."""
    if path == "story":
        from worker import ai
        return ai.story(body["request"], timeout=timeout, log=log)      # one deadline for the whole chain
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
    checkpoint(job_id)


def checkpoint(job_id: str) -> bool:
    """Save the records to git RIGHT AFTER an upload. A run that is stopped later (3-hour limit, cancelled) used to lose
    them, and the next run uploaded the same video again (4 copies of one CanPolymer Short on 2026-12-24)."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF_NAME") != "main" or os.environ.get("TASK") == "test":
        return False

    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    git("config", "user.name", "factory-bot")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    paths = [p for p in ("output", "topics", "brand/explain") if (ROOT / p).exists()]      # a missing path makes git add nothing at all
    if git("add", "-A", *paths).returncode != 0:
        log(f"could not stage {job_id}'s record; the end-of-run save tries again")
        return False
    if git("diff", "--cached", "--quiet").returncode == 0:
        return True
    git("commit", "-q", "-m", f"status: {job_id} uploaded (saved straight away, run {os.environ.get('GITHUB_RUN_ID', '')})")
    for i in range(4):
        r = git("pull", "-q", "--rebase", "--autostash", "-X", "theirs")
        if r.returncode == 0 and git("push", "-q").returncode == 0:
            log(f"saved {job_id} to the records")
            return True
        git("rebase", "--abort")
        time.sleep(5 * (i + 1))
    log(f"could not save {job_id} yet; the end-of-run save tries again")
    return False


# ------------------------------------------------------------------ posting times that learn
# YouTube's API has no "when are my viewers online" data, so each channel learns from its own results:
# every video's views 3 days after it went public are recorded with its posting hour; once a week the
# two hours with the best median views are kept and the third slot tries an hour with the least data.
DEFAULT_SLOTS = {"ntm": ["08:00", "13:00", "19:00"], "cpf": ["09:00", "12:00", "17:00"], "mot": ["07:00", "12:00", "18:00"], "lab": ["12:00", "19:00"], "tmrw": ["11:00", "20:00"]}      # 2 Shorts a day (owner, 2026-12-22); mot 3 a day (owner, 2026-12-23)
LONG_SLOT = {"lab": ["10:00", "16:00"], "tmrw": ["09:00", "15:00"], "cpf": ["10:00"]}      # 2 long videos a day (owner, 2026-12-22)
LONG_HOUR = {"lab": [4, 6], "tmrw": [4, 6], "cpf": [4]}      # the n-th long video is made in the first run at or after its hour, never two in one run.
# 4 and 6 AM (owner 2026-12-25): every free AI has just reset (Gemini 3 AM Toronto, Groq/OpenRouter 7 PM), and long videos need the most
# AI calls - on Dec 25 the noon/afternoon tries found every free AI used up. A failed one is retried in each later run.
EXPLAIN = ("lab", "tmrw", "cpf")
CPF_SEARCH = True      # CanPolymer search mode (owner, 2026-12-23): buyer-question explainers; 1 Short each weekday, long videos per longform.json
CANDIDATES = {"ntm": ["07:00", "08:00", "10:00", "12:00", "13:00", "15:00", "17:00", "19:00", "21:00"],
              "cpf": ["07:00", "08:00", "09:00", "10:00", "12:00", "14:00", "15:00", "17:00", "19:00"],
              "mot": ["06:00", "07:00", "12:00", "16:00", "18:00", "20:00", "21:00"]}
SLOTS_FILE = ROOT / "output" / "_slots.json"


def record_views() -> None:
    """Store views_72h on each public video that is 3+ days old (public statistics, read with the NTM login)."""
    from datetime import datetime, timedelta, timezone
    cutoff = datetime.now(timezone.utc) - timedelta(hours=72)
    todo = {}
    for p in (ROOT / "output").glob("*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        if not j.get("youtube_id") or not j.get("publish_at") or "views_72h" in j or j.get("cancelled"):
            continue
        when = datetime.fromisoformat(str(j["publish_at"]).replace("Z", "+00:00"))
        if when <= cutoff:
            todo[j["youtube_id"]] = (j, when)
    if not todo:
        return
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=youtube._creds("ntm"), cache_discovery=False)
    ids = list(todo)
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="statistics", id=",".join(ids[i:i + 50])).execute().get("items", []):
            j, when = todo[it["id"]]
            j["views_72h"] = int(it.get("statistics", {}).get("viewCount", 0))
            j["slot"] = when.astimezone().strftime("%H:00")
            pipeline.save_job(j)
    log(f"views recorded for {len(ids)} video(s)")


def slots_for(brand: str) -> list[str]:
    if brand in ("mot", "lab", "tmrw"):      # fixed hours until there is enough data to compare
        return DEFAULT_SLOTS[brand]
    from datetime import datetime
    from statistics import median
    data = json.loads(SLOTS_FILE.read_text(encoding="utf-8")) if SLOTS_FILE.exists() else {}
    cur = data.get(brand) or {}
    if cur.get("week") == datetime.now().strftime("%G-W%V"):
        return cur["slots"]
    try:
        record_views()
    except Exception as e:  # noqa: BLE001 - tuning must never stop production
        log("view check failed:", type(e).__name__, str(e)[:150])
    by = {}
    for p in (ROOT / "output").glob("*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j.get("brand") == brand and "views_72h" in j and j.get("slot"):
            by.setdefault(j["slot"], []).append(j["views_72h"])
    proven = sorted((h for h, v in by.items() if len(v) >= 2), key=lambda h: -median(by[h]))[:2]
    keep = proven + [h for h in DEFAULT_SLOTS[brand] if h not in proven][: 2 - len(proven)]
    fresh = [h for h in CANDIDATES[brand] if h not in keep]
    fresh.sort(key=lambda h: (len(by.get(h, [])), CANDIDATES[brand].index(h)))
    new = sorted(keep + fresh[:1]) if by else DEFAULT_SLOTS[brand]
    old = cur.get("slots") or DEFAULT_SLOTS[brand]
    data[brand] = {"week": datetime.now().strftime("%G-W%V"), "slots": new,
                   "median_views": {h: median(v) for h, v in sorted(by.items())}, "samples": {h: len(v) for h, v in by.items()}}
    SLOTS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if new != old:
        name = {"ntm": "Notice the Mind", "cpf": "CanPolymer"}[brand]
        ping(f"{name}: new posting times", f"From now on: {', '.join(new)} (Toronto). Best so far: {', '.join(proven) or 'not enough data yet'}; "
             f"{fresh[0] if fresh else ''} is being tested.", tags="clock3")
    log(f"{brand} slots this week: {new}")
    return new


# ------------------------------------------------------------------ stockpile (5 ready ideas/scripts per channel)
NTM_STOCK = ROOT / "topics" / "ntm-stock"
STOCK_TARGET = 8      # NTM keeps up to 8 approved scripts so 3 posts a day never run dry
REFILL_PER_RUN = 2          # each costs one AI call (1-3 min); runs every 2 h refill the pile within a day
ALERT_FILE = ROOT / "output" / "_stock_alert.json"


def refill_ntm() -> int:
    NTM_STOCK.mkdir(parents=True, exist_ok=True)
    have, added, tries = len(list(NTM_STOCK.glob("*.json"))), 0, 0
    while have < STOCK_TARGET and added < REFILL_PER_RUN and tries < 4:
        tries += 1
        try:
            nxt = gateway("ntm-next", {}, tries=2)
        except Exception as e:  # noqa: BLE001 - the pile is refilled on a later run
            log("NTM stockpile: cloud unavailable now:", str(e)[:150])
            break
        if not nxt.get("has_idea"):
            log("NTM stockpile: the cloud has no new idea right now")
            break
        idea, gate = nxt["idea"], nxt.get("gate") or {}
        status = "stocked" if gate.get("passed") else "auto-skipped"
        if gate.get("passed"):
            stamp = time.strftime("%Y%m%d-%H%M%S")
            (NTM_STOCK / f"{stamp}-{idea['ideaId']}.json").write_text(json.dumps(idea, indent=1), encoding="utf-8")
            have += 1
            added += 1
            log(f"NTM stockpile: + {idea.get('title','')} ({have}/{STOCK_TARGET})")
        else:
            log(f"NTM stockpile: idea skipped by the quality gate - {gate.get('reasons','')}")
        try:
            gateway("ntm-status", {"ideaId": idea["ideaId"], "status": status}, tries=2)
        except Exception as e:  # noqa: BLE001
            log("cloud status failed:", str(e)[:120])
    return have


def refill_cpf() -> int:
    q = api("GET", "/queue/cpf")
    have, added, tries, titles = q["count"], 0, 0, list(q["titles"])
    while have < STOCK_TARGET and added < REFILL_PER_RUN and tries < 3:
        tries += 1
        try:
            s = gateway("cpf-script", {"titles": titles}, tries=2)
        except Exception as e:  # noqa: BLE001
            log("CPF stockpile: script writer unavailable now:", str(e)[:150])
            break
        if not s.get("script"):
            break
        res = api("POST", "/queue/cpf", json=s["script"])
        have, added = res.get("count", have + 1), added + 1
        titles.append(s["script"].get("title", ""))
        log(f"CPF stockpile: + {s['script'].get('title','')} ({have}/{STOCK_TARGET}, by {s['script'].get('writer','')})")
    return have


DECK_DONE = set()      # channels whose deck was already topped up in this run
STOCK_FLOOR = 3        # owner 2026-12-30: while long videos are owed, other stocks only top up below this


def long_done(brand: str) -> int:
    from datetime import date
    return sum(1 for p in (ROOT / "output").glob(f"{date.today().isoformat()}-*/job.json")
               if (j := json.loads(p.read_text(encoding="utf-8"))).get("brand") == brand and j.get("form") == "long"
               and j.get("status") in ("ready", "published") and not j.get("cancelled"))


def longs_owed(hour: int | None = None) -> list[str]:
    """Channels whose long video for today is due (its LONG_HOUR has come) but not made yet. Owner 2026-12-30: long
    videos get the free AI first - every free AI was used up by the Shorts' script stocks before they could write."""
    from datetime import datetime
    f = ROOT / "brand" / "story" / "longform.json"
    plan = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    now = datetime.now()
    h = now.hour if hour is None else hour
    out = []
    for b, day in plan.items():
        if b not in LONG_HOUR or not day:
            continue
        if day != "daily" and now.strftime("%a").lower()[:3] not in [d.strip()[:3] for d in day.split(",")]:
            continue
        if long_done(b) < sum(1 for x in LONG_HOUR[b] if h >= x):
            out.append(b)
    return out


def deck_size(brand: str) -> int:
    return len(list((STORY_STOCK / brand).glob("*.json")))


def fill_ntm_deck() -> None:
    """Notice the Mind writes FIRST in every run, before the other channels use up the main AI model's free daily
    allowance (it resets at 3 AM Toronto). The first run after the reset writes up to 3 scripts, later runs 1.
    Only scripts that passed the A+ editor go on the deck; each slot posts the one least like recent videos (owner, 2026-12-22)."""
    h = int(time.strftime("%H"))
    per_run = 4 if 3 <= h < 6 else 2      # every run writes, all day (owner, 2026-12-23: post 3 a day)
    owed, have = longs_owed(), deck_size("ntm")
    try:
        day_done = api("GET", "/auto/today", params={"brand": "ntm", "max": 3}).get("done")
    except Exception:  # noqa: BLE001
        day_done = False
    if day_done:      # owner 2026-12-30: today's 3 are scheduled - a small top-up only, so the long videos get the free AI
        per_run = 1 if have < STOCK_FLOOR and not owed else 0
    elif owed and have >= 1:      # a script is ready for this slot: leave the free AI to the long videos this run
        per_run = 0
    if per_run == 0:
        log(f"NTM deck: {have}/{STOCK_TARGET} ready; not topped up this run (long videos first: {', '.join(owed) or 'none owed'}; NTM done today: {day_done})")
        DECK_DONE.add("ntm")
        return
    try:
        n = refill_stories("ntm", target=STOCK_TARGET, per_run=per_run)
        log(f"NTM deck: {n}/{STOCK_TARGET} A+ scripts ready")
    except Exception as e:  # noqa: BLE001 - the slot itself still tries to write
        log("NTM deck not topped up:", str(e)[:300])
    DECK_DONE.add("ntm")


def refill_stock(only: str = "") -> None:
    from datetime import date
    live = ROOT / "brand" / "story" / "live.json"
    for brand, n in (json.loads(live.read_text(encoding="utf-8")) if live.exists() else {}).items():
        if n and (not only or only == brand) and brand not in DECK_DONE:
            owed = [b for b in longs_owed() if b != brand]
            if owed and deck_size(brand) >= STOCK_FLOOR:      # owner 2026-12-30: long videos get the free AI first
                log(f"{brand.upper()} story stock: {deck_size(brand)} ready; topped up later (long videos first: {', '.join(owed)})")
                continue
            refill_stories(brand, target=8 if brand == "mot" else 5)      # mot posts 3 a day (owner, 2026-12-23): 8 in stock = over 2 days of cover
    low = []
    for brand, fn, label in (() if CPF_SEARCH else (("cpf", refill_cpf, "CanPolymer"),)):      # NTM's old-style stockpile is retired; CanPolymer's too in search mode
        if only and only != brand:
            continue
        try:
            n = fn()
        except Exception as e:  # noqa: BLE001
            log(f"{brand.upper()} stockpile refill failed:", str(e)[:200])
            continue
        if n < 2:
            low.append(f"{label}: {n} ready")
    if low:
        sent = json.loads(ALERT_FILE.read_text(encoding="utf-8")) if ALERT_FILE.exists() else {}
        if sent.get("date") != date.today().isoformat():   # at most one alert a day
            ping("Video stockpile is low", "\n".join(low) + "\nThe AI writers keep failing; videos may be missed if it runs out.")
            ALERT_FILE.write_text(json.dumps({"date": date.today().isoformat(), "low": low}), encoding="utf-8")


# ------------------------------------------------------------------ Notice the Mind (was NTM 03)
def produce_ntm() -> None:
    st = api("GET", "/auto/today", params={"brand": "ntm", "max": 3})
    if st["done"]:
        log(f"NTM: nothing to do (made today {st['made_today']}, waiting {st['waiting']})")
        return
    if produce_shorts("ntm"):
        return
    log("NTM: slot skipped - only the new teaching style posts now (owner, 2026-12-21); the old style never takes over")
    return
    # a saved idea marked "retry" (e.g. its render failed) is made first, without asking the cloud
    for f in sorted((ROOT / "topics" / "ntm-ideas").glob("*.json")):
        idea = json.loads(f.read_text(encoding="utf-8"))
        if idea.get("status") == "retry":
            idea.update(status="waiting", job_id=None)
            pipeline.update_idea(idea)
            r = api("POST", f"/ideas/{idea['code']}/make", json={})
            log(f"NTM: re-rendering saved idea {idea['code']} as {r['job_id']} - {idea.get('title','')}")
            return finish_ntm(r, idea, now=bool(idea.get("post_now")))
    stock = sorted(NTM_STOCK.glob("*.json"))
    if stock:   # ideas written earlier, while the AI was available: an outage today doesn't stop the video
        idea = json.loads(stock[0].read_text(encoding="utf-8"))
        stock[0].unlink()
        saved = api("POST", "/ideas", json=idea)
        r = api("POST", f"/ideas/{saved['code']}/make", json={})
        log(f"NTM: rendering {r['job_id']} from the stockpile ({len(stock) - 1} left) - {idea.get('title','')}")
        return finish_ntm(r, idea)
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
    log(f"NTM: rendering {r['job_id']} - {idea.get('title','')}")
    finish_ntm(r, idea)


def finish_ntm(r: dict, idea: dict, now: bool = False) -> None:
    try:
        gateway("ntm-status", {"ideaId": r["ideaId"], "status": "making"})
    except Exception as e:  # noqa: BLE001 - status bookkeeping must not stop a video
        log("cloud status failed:", str(e)[:120])
    job = wait_job(r["job_id"])
    if job["status"] != "ready":
        log("error:", str(job.get("error"))[-1200:])
        ping("Notice the Mind video failed", f"{job['job_id']} failed at '{job.get('step')}': {str(job.get('error'))[:300]}")
        raise RuntimeError(f"NTM job failed at {job.get('step')}")
    body = {"hours": 0.25} if now else {"slots": slots_for("ntm"), "min_hours": 5}   # now = public in ~15 min
    res = api("POST", f"/auto/{job['job_id']}/schedule", json=body)
    keep_media(job["job_id"])
    try:
        gateway("ntm-status", {"ideaId": res.get("ideaId") or r["ideaId"], "status": "scheduled"})
    except Exception as e:  # noqa: BLE001
        log("cloud status failed:", str(e)[:120])
    log(f"NTM: scheduled {res.get('youtube_id')} for {res.get('publish_at')}")


# ------------------------------------------------------------------ Unstoppable Steps (stick man motivation)
def produce_mot() -> None:
    """brand/story/live.json "mot" = videos a day. 0 = the channel is switched off and nothing is made or posted."""
    f = ROOT / "brand" / "story" / "live.json"
    per_day = int(json.loads(f.read_text(encoding="utf-8")).get("mot", 0)) if f.exists() else 0
    if not per_day:
        return
    st = api("GET", "/auto/today", params={"brand": "mot", "max": per_day})
    if st["done"]:
        log(f"MOT: nothing to do (made today {st['made_today']}, waiting {st['waiting']})")
        return
    try:      # don't spend a script on a video that can't be uploaded
        youtube.check_channel("mot")
    except Exception as e:  # noqa: BLE001
        log("MOT: skipped - YouTube login not ready:", type(e).__name__, str(e)[:160])
        return
    produce_shorts("mot")


# ------------------------------------------------------------------ CanPolymer (was CPF 01 + CPF 02)
def produce_cpf(upload: bool = True) -> None:
    from datetime import date
    if upload and CPF_SEARCH:      # the old thriller pipeline below stays for the test task and as a way back
        return produce_explain("cpf")
    per_day = 1 if date.today().weekday() >= 5 else 3   # buyers are off on weekends: 1 video Sat/Sun
    st = api("GET", "/auto/today", params={"brand": "cpf", "max": per_day})
    if st["done"] and upload:
        log(f"CPF: nothing to do (made today {st['made_today']}, waiting {st['waiting']})")
        return
    if upload:
        try:   # don't spend a script on a video that can't be uploaded
            youtube.check_channel("cpf")
        except Exception as e:  # noqa: BLE001
            log("CPF: skipped - YouTube login not ready:", type(e).__name__, str(e)[:160])
            return
    if upload and story_turn("cpf") and produce_story("cpf"):
        return
    q = api("GET", "/queue/cpf")
    if q["count"] == 0 and upload:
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
    # automatic like Notice the Mind: scheduled in the next free business-hours slot, Cancel on the phone
    res = api("POST", f"/auto/{job['job_id']}/schedule", json={"slots": slots_for("cpf"), "min_hours": 5})
    keep_media(job["job_id"])
    log(f"CPF: scheduled {res.get('youtube_id')} for {res.get('publish_at')}")


# ------------------------------------------------------------------ story episodes (both channels)
def write_story(brand: str, fmt: str = "") -> dict:
    from worker import writer

    t0 = time.time()

    def ask(request: dict) -> str:
        gone = time.time() - t0      # on a slow AI day stop early: the stockpile or the earlier style covers the slot
        if gone > 1500:
            raise RuntimeError("the AI is too slow right now")
        r = gateway("story", {"request": request}, timeout=960, tries=2 if gone < 600 else 1)
        log(f"{brand.upper()} story draft by {r.get('via')}")
        LAST_VIA[brand] = str(r.get("via") or "")
        return r["text"]
    if brand in EXPLAIN:      # The Mind Lab / Tomorrow Explained: researched topics, Shorts or long videos
        from worker import explain
        try:
            explain.research(brand, ask)
        except Exception as e:  # noqa: BLE001 - the bank still has topics
            log(f"{brand.upper()} topic research skipped:", str(e)[:200])
        s = explain.write(brand, ask, fmt or "short")
        log(f"{brand.upper()} {s['explain']} written: {s['title']} ({sum(len(l['text'].split()) for l in s['lines'])} words, editor {s.get('editor')})")
        return s
    if brand == "mot":      # Unstoppable Steps: almost wordless films, new words every day
        from worker import film
        s = film.write(ask)
        log(f"MOT film: {s['film']['scene']} | {s['plot']}")
        return s
    s = writer.write(brand, ask, fmt=fmt)
    log(f"{brand.upper()} story told as {s['ingredients']['format']}, editor {s.get('editor')}, try {s['writer_tries']}")
    return s


STORY_STOCK = ROOT / "topics" / "story-stock"


LAST_VIA: dict = {}


def film_ask(request: dict) -> str:
    """One question to the free Gemini route (used by the finished-film review)."""
    r = gateway("story", {"request": request}, timeout=600, tries=2)
    log(f"MOT film review by {r.get('via')}")
    return r["text"]


def refill_stories(brand: str, target: int = 5, per_run: int = 2) -> int:
    """Keep five finished, checked scripts per channel; each is remembered at once so the next one differs from it."""
    from worker import writer
    d = STORY_STOCK / brand
    d.mkdir(parents=True, exist_ok=True)
    have = len(list(d.glob("*.json")))
    t0, cap = time.time(), (3600 if 3 <= int(time.strftime("%H")) < 6 else 2400)      # never hold up the other channels' videos for long
    for _ in range(min(per_run, target - have)):
        if time.time() - t0 > cap:
            log(f"{brand.upper()} story stock: writing time for this run used up; more next run")
            break
        try:
            s = write_story(brand)
        except Exception as e:  # noqa: BLE001
            log(f"{brand.upper()} story stock: no script this time:", str(e)[:200])
            if "no good" in str(e) and "gemma" not in LAST_VIA.get(brand, ""):
                continue      # the editor turned this one down; the AI is answering well, so try a fresh idea
            break
        (__import__("worker.explain", fromlist=["remember"]).remember(s, brand) if brand in EXPLAIN else writer.remember(s))
        (d / f"{time.strftime('%Y%m%d-%H%M%S')}-{s['slug'][:40]}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
        have += 1
        log(f"{brand.upper()} story stock: + {s['title']} ({have}/{target})")
        if "gemma" in LAST_VIA.get(brand, ""):      # only the slow backup model is answering: stop, the next run tries again
            log(f"{brand.upper()} story stock: only the slow backup model is answering; topping up again next run")
            break
    return have


def upgrade_stocked(s: dict, path: Path) -> dict:
    """A film written before the caption rules gets new captions (7/10 on every mark) before it is made.
    It cannot reach 7 -> set aside in topics/retired (kept) and a fresh film is written. The AI is unreachable -> it goes
    back to the stock untouched, and this slot falls back as usual."""
    from worker import film
    try:
        new = film.upgrade(s, film_ask)
    except film.NotGoodEnough as e:
        keep = ROOT / "topics" / "retired" / "mot-stock"
        keep.mkdir(parents=True, exist_ok=True)
        (keep / path.name).write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
        log(f"MOT film '{s['title']}' set aside (kept in topics/retired/mot-stock): {e}")
        new = write_story("mot")
        __import__("worker.writer", fromlist=["remember"]).remember(new)
        return new
    except Exception:
        path.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")      # untouched, back in the stock
        raise
    if new is not s:
        log(f"MOT film '{s['title']}' upgraded to the caption rules: {' / '.join(new['words'].values())} (editor {new['editor']})")
    return new


def set_aside_off_topic(stock: list[Path]) -> list[Path]:
    """Owner 2026-12-26: NTM posts only its seven chosen areas. A waiting script on another topic is kept in
    topics/retired/ntm-off-topic (never deleted) and is not posted."""
    from worker import writer
    ok = {l["id"] for l in writer.LESSONS["ntm"]}
    keep = ROOT / "topics" / "retired" / "ntm-off-topic"
    out = []
    for f in stock:
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
            le = x.get("lesson") or (x.get("ingredients") or {}).get("lesson") or {}
            lid = le.get("id") if isinstance(le, dict) else le
        except Exception:  # noqa: BLE001 - an unreadable file is left alone
            out.append(f); continue
        if lid and lid not in ok:
            keep.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(keep / f.name))
            log(f"NTM script {f.name} set aside (topic '{lid}' is not one of the seven chosen areas)")
        else:
            out.append(f)
    return out


def set_aside_not_solo(stock: list[Path]) -> list[Path]:
    """Owner 2026-12-29 (Unstoppable Steps): one person only. Films stocked before that rule can still show a second
    person (split, candle, run); they are kept in topics/retired/mot-not-solo (never deleted) and never posted.
    Found 2026-12-30: 'Scrolling vs Skipping' (split screen, a second figure) went out from the old stock."""
    from worker import film
    keep = ROOT / "topics" / "retired" / "mot-not-solo"
    out = []
    for f in stock:
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
            i = x.get("ingredients") or {}
            scene = i.get("place") or i.get("shape") or x.get("scene") or ""
        except Exception:  # noqa: BLE001 - an unreadable file is left alone
            out.append(f); continue
        if scene in film.NOT_SOLO:
            keep.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(keep / f.name))
            log(f"MOT film {f.name} set aside (scene '{scene}' has a second person; one person only)")
        else:
            out.append(f)
    return out


def make_story(brand: str, fmt: str = "", ready: dict | None = None) -> dict:
    """Write, voice, render and check one episode. Returns the finished job; nothing is uploaded here."""
    from ci import voice_lab
    from worker import writer
    stock = sorted((STORY_STOCK / brand).glob("*.json"))
    if brand == "ntm":
        stock = set_aside_off_topic(stock)
    if brand == "mot":
        stock = set_aside_not_solo(stock)
    if ready:
        s = ready
    elif stock and fmt != "long":      # the pile holds Shorts only; a long video is always written fresh (bug 2026-12-22: a 33 s Short went out as the long video), so an AI outage today doesn't matter; the one least like the last videos goes first
        recent = []
        for p in sorted((ROOT / "output").glob("*/script.json"), reverse=True)[:40]:
            x = json.loads(p.read_text(encoding="utf-8"))
            if x.get("brand") == brand and x.get("ingredients"):
                recent.append(x)
        take = writer.most_different(stock, recent)
        s = json.loads(take.read_text(encoding="utf-8"))
        take.unlink()
        if brand == "mot" and (s.get("ingredients") or {}).get("format") == "film":
            s = upgrade_stocked(s, take)
    else:
        s = write_story(brand, fmt)
        __import__("worker.explain", fromlist=["remember"]).remember(s, brand) if brand in EXPLAIN else writer.remember(s)
    log(f"{brand.upper()} story: {s['title']} | {s.get('plot', '')}")
    try:
        voice_lab.setup()
    except Exception as e:  # noqa: BLE001 - Kokoro takes over
        log("expressive voices could not be set up:", str(e)[:200])
    job = pipeline.new_job(brand, s, {"ideaId": "story-" + s["slug"]})
    A._launch(job)
    job = wait_job(job["job_id"])
    if job["status"] != "ready":
        raise RuntimeError(f"{brand} story failed at {job.get('step')}: {str(job.get('error'))[:500]}")
    log(f"{brand.upper()} story ready: {job.get('duration_s')} s, voices {job.get('voice_engine')}, shots {job.get('shots')}, change {job.get('shot_change')}")
    if brand == "mot":      # Unstoppable Steps: the finished film must pass QA + the picture editor (7/10+) or it is not posted
        from worker import film
        d = pipeline.job_dir(job["job_id"])
        try:
            qa = film.review(json.loads((d / "script.json").read_text(encoding="utf-8")), d / "final.mp4", film_ask)
        except Exception as e:  # noqa: BLE001 - a rejected film never goes out; the next run makes a new one
            job = pipeline.load_job(job["job_id"]) or job
            job.update(status="rejected", step="film quality check", reject_reason=str(e)[:400])
            pipeline.save_job(job)
            raise RuntimeError(f"MOT film rejected by the quality check: {str(e)[:400]}")
        log(f"MOT film passed the quality check: {qa}")
    hear(pipeline.job_dir(job["job_id"]) / "final.mp4", ROOT / "output" / job["job_id"] / "earshot.json", brand)
    r = learn_from(job, brand) or {"look_sound": {"passed": False, "summary": "look and sound NOT GRADED - FAILED: the measurement crashed (see log)"}}
    if not r["look_sound"]["passed"]:      # owner 2026-12-30: graded on how it looks and sounds; a failed one is not posted, it is remade
        job = pipeline.load_job(job["job_id"]) or job
        job.update(status="rejected", step="look and sound grade", reject_reason=r["look_sound"]["summary"][:400])
        pipeline.save_job(job)
        if s.get("slug") and fmt != "long" and not ready and not s.get("regraded"):      # the script was fine: back on the pile for ONE more render
            s["regraded"] = 1
            (STORY_STOCK / brand).mkdir(parents=True, exist_ok=True)
            (STORY_STOCK / brand / f"regrade-{s['slug'][:60]}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
        raise RuntimeError(f"{brand} video failed its look and sound grade: {r['look_sound']['summary'][:300]}")
    return job


def learn_from(job: dict, brand: str) -> dict | None:
    """Measure + score the finished video (worker/learning): the daily learning cycle and the look-and-sound grade."""
    try:
        from worker.learning import av, voice as voice_reg
        d = pipeline.job_dir(job["job_id"])
        t0 = time.time()
        r = av.inspect(d / "final.mp4", d / "script.json", brand, ROOT / "output" / job["job_id"] / "av.json")
        job = pipeline.load_job(job["job_id"]) or job
        job["av"] = {"overall": r["overall"], "scores": r["scores"]}
        job["look_sound"] = r.get("look_sound")
        if brand in voice_reg.DEFAULTS:
            job["voice_role"] = voice_reg.used(job, brand)
        pipeline.save_job(job)
        log(f"LEARN {brand} ({time.time() - t0:.0f} s): production score {r['overall']}/10 " + ", ".join(f"{k} {v}" for k, v in r["scores"].items())
            + (f"; not measured: {', '.join(r['measured']['missing'])[:200]}" if r["measured"].get("missing") else ""))
        log(f"GRADE {brand}: {r['look_sound']['summary']}")
        return r
    except Exception as e:  # noqa: BLE001 - a broken measuring tool never blocks a video; it is reported
        log("measurement FAILED (the video is not posted, it is remade):", type(e).__name__, str(e)[:200])
        return None


def story_turn(brand: str) -> bool:
    """brand/story/live.json = story episodes per day and channel (0 = off). The rest keep the earlier style."""
    from datetime import date
    f = ROOT / "brand" / "story" / "live.json"
    want = int(json.loads(f.read_text(encoding="utf-8")).get(brand, 0)) if f.exists() else 0
    made = 0
    for p in (ROOT / "output").glob(f"{date.today().isoformat()}-*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        made += j.get("brand") == brand and j.get("kind") in ("story", "explain") and j.get("form") != "long" and j.get("status") in ("ready", "published") and not j.get("cancelled")      # a cancelled video never posts (owner 2026-12-30)
    return made < want


LAST_RUN_HOUR = 18      # each channel's last produce run of the day starts at 18:23 Toronto (factory.yml: every 2 h from 00:23)
START = time.time()
NEW_WORK_MINUTES = 110      # no new video is started after this long in one run, so the 175-minute limit never cuts one off


def shorts_owed(brand: str) -> int:
    """Shorts this channel still owes today (live.json target minus finished ones; failed or rejected ones don't count)."""
    from datetime import date
    f = ROOT / "brand" / "story" / "live.json"
    want = int(json.loads(f.read_text(encoding="utf-8")).get(brand, 0)) if f.exists() else 0
    made = 0
    for p in (ROOT / "output").glob(f"{date.today().isoformat()}-*/job.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        made += j.get("brand") == brand and j.get("kind") in ("story", "explain") and j.get("form") != "long" and j.get("status") in ("ready", "published") and not j.get("cancelled")      # a cancelled video never posts (owner 2026-12-30)
    return max(0, want - made)


def runs_left_today(hour: int | None = None) -> int:
    """Produce runs left today for one channel, this one included."""
    from datetime import datetime
    h = datetime.now().hour if hour is None else hour
    return max(1, sum(1 for r in range(0, LAST_RUN_HOUR + 1, 2) if r >= h - 1))


def shorts_this_run(brand: str, hour: int | None = None) -> int:
    """1 Short per run normally; 2 when the channel is behind (fewer runs left today than Shorts owed). Never more."""
    owed = shorts_owed(brand)
    return 0 if not owed else (2 if owed > runs_left_today(hour) else 1)


def time_for_more() -> bool:
    return (time.time() - START) / 60 < NEW_WORK_MINUTES


REMAKES = 3            # extra tries per run when a video fails (was 1)
REMAKE_PAUSE_S = 90


def produce_shorts(brand: str) -> int:
    """This run's Shorts for one channel. A failed or 7/10-rejected try gets one more go in the same run, so a single
    bad draw doesn't cost the day's post. The quality bar itself never changes."""
    n = shorts_this_run(brand)
    if n == 2:
        log(f"{brand.upper()}: behind today ({shorts_owed(brand)} Shorts owed, {runs_left_today()} runs left) - making up to 2 this run")
    made = tries = 0
    while made < n and tries < n + REMAKES and time_for_more():      # owner 2026-12-30: a failed video is remade right away, in this run
        tries += 1
        if produce_story(brand):
            made += 1
        elif made < n and tries < n + REMAKES and time_for_more():
            log(f"{brand.upper()}: remaking right away (try {tries + 1} of {n + REMAKES})")
            time.sleep(REMAKE_PAUSE_S)      # a short pause lets a busy free AI recover
    return made


def hear(video: Path, out: Path, label: str = "") -> None:
    """earshot listens to the finished video (cloud only; reports, never blocks)."""
    try:
        from worker import ears
        if not video.exists() or not ears.ensure():
            return
        t0 = time.time()
        out.parent.mkdir(parents=True, exist_ok=True)
        r = ears.listen(video, out)
        v = r.get("voice")
        log(f"EARSHOT {label} ({time.time() - t0:.0f} s): {r.get('summary', '')[:900]}")
        log(f"EARSHOT {label} voice: " + (v.get("summary", "")[:700] if isinstance(v, dict) else str(v)[:300]))
    except Exception as e:  # noqa: BLE001 - listening is a report, never a reason to lose a video
        log(f"EARSHOT {label} skipped:", type(e).__name__, str(e)[:200])


def listen_run(run_id: str) -> int:
    """task=listen: earshot listens to every video kept by an earlier run (its preview or social files)."""
    d = ROOT / "output" / "_listen"
    shutil.rmtree(d, ignore_errors=True)
    env = {**os.environ, "GH_TOKEN": os.environ.get("GITHUB_TOKEN", "")}
    subprocess.run(["gh", "run", "download", run_id, "--repo", os.environ.get("GITHUB_REPOSITORY", "galand-cpu/shorts-factory"), "--dir", str(d)], check=True, env=env)
    vids = sorted(d.rglob("*.mp4"))
    log(f"{len(vids)} video(s) to listen to from run {run_id}")
    for v in vids:
        hear(v, v.with_suffix(".earshot.json"), v.parent.name)
        txt = json.loads(v.with_suffix(".earshot.json").read_text(encoding="utf-8")).get("text", "") if v.with_suffix(".earshot.json").exists() else ""
        for line in txt.splitlines()[:160]:
            log("  |", line[:220])
    return 0 if vids else 1


def produce_explain(brand: str) -> None:
    """The Mind Lab / Tomorrow Explained: Shorts per brand/story/live.json; long videos per brand/story/longform.json
    ({"lab": "daily"} or {"lab": "sat"}), made in the LONG_HOUR run."""
    from datetime import datetime
    try:
        youtube.check_channel(brand)
    except Exception as e:  # noqa: BLE001
        log(f"{brand.upper()}: skipped - YouTube login not ready:", type(e).__name__, str(e)[:160])
        return
    from worker import explain
    if explain.QWEN_VOICE.get(brand):      # acted narrator chosen: set up its engine once per run (Kokoro if this fails)
        try:
            from ci import voice_lab
            voice_lab.setup()
        except Exception as e:  # noqa: BLE001
            log(f"{brand.upper()}: acted voice could not be set up:", str(e)[:200])
    make_long_if_due(brand)      # long video first while it is due: it needs the most AI and the most time
    if not (brand == "cpf" and datetime.now().weekday() >= 5):      # buyers are off at weekends: no CanPolymer Shorts Sat/Sun
        produce_shorts(brand)


LONG_TRIES = 2         # a long video takes the most time; the next run tries again if both fail


def make_long_if_due(brand: str) -> None:
    from datetime import datetime
    f = ROOT / "brand" / "story" / "longform.json"
    day = (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get(brand, "")
    now = datetime.now()
    if not day or (day != "daily" and now.strftime("%a").lower()[:3] not in [d.strip()[:3] for d in day.split(",")]):      # "daily", "sat" or "mon,wed,fri"
        return
    done = long_done(brand)      # a failed long video is tried again in the next run (bug: it used to count as made)
    hours = LONG_HOUR[brand]
    if done >= len(hours) or now.hour < hours[done] or not time_for_more():      # first run at or after the hour (a run reached the channel at 5:28 and skipped 4 AM's long video)
        return
    for t in range(1, LONG_TRIES + 1):      # owner 2026-12-30: a failed long video is remade right away, in this run
        try:
            job = make_story(brand, "long")
            res = api("POST", f"/auto/{job['job_id']}/schedule", json={"slots": LONG_SLOT[brand], "min_hours": 3})
            keep_media(job["job_id"])
            log(f"{brand.upper()}: long video scheduled {res.get('youtube_id')} for {res.get('publish_at')}")
            return
        except Exception as e:  # noqa: BLE001
            log(f"{brand.upper()} long video not made (try {t} of {LONG_TRIES}):", str(e)[:500])
        if t == LONG_TRIES or not time_for_more():
            return
        log(f"{brand.upper()}: remaking the long video right away")
        time.sleep(REMAKE_PAUSE_S)


def produce_story(brand: str) -> bool:
    """True when an episode was made and scheduled. False = this channel's earlier style takes over, so no slot is missed."""
    try:
        job = make_story(brand)
    except Exception as e:  # noqa: BLE001
        log(f"{brand.upper()} story not used:", str(e)[:500])
        return False
    res = api("POST", f"/auto/{job['job_id']}/schedule", json={"slots": slots_for(brand), "min_hours": 5})
    keep_media(job["job_id"])
    log(f"{brand.upper()}: story scheduled {res.get('youtube_id')} for {res.get('publish_at')}")
    return True


MOT_TEST, MOT_WRITE_ONLY = "", False


def test_stories() -> int:
    """Preview episodes only: no uploads, nothing saved to the channels."""
    cast = json.loads((ROOT / "brand" / "voices" / "cast.json").read_text(encoding="utf-8"))
    if not (ROOT / "ci" / "test-plan.txt").exists() and any(not (ROOT / "brand" / "voices" / f"{k}.wav").exists() for k in cast):      # new characters need a voice first (a chosen test plan runs as asked)
        from ci import voice_lab
        return voice_lab.design()
    import shutil
    try:
        log("Unstoppable Steps YouTube login works:", bool(youtube.check_channel("mot")))
    except Exception as e:  # noqa: BLE001
        log("Unstoppable Steps YouTube login NOT ready:", type(e).__name__, str(e)[:160])
    done = 0      # the scripts waiting in the stockpile, exactly as they will go out (all but the first one per channel)
    ready = sorted((ROOT / "brand" / "story" / "samples-mot" / "auto").glob("*.json"))
    plan, want = [("mot", f) for f in ready], os.environ.get("MOT_FORMATS", MOT_TEST).split()      # the autopilot writes these itself
    chosen = ROOT / "ci" / "test-plan.txt"      # the scripts to preview, one path per line; when it exists nothing else is rendered
    if chosen.exists() and chosen.read_text(encoding="utf-8").split()[:1] and chosen.read_text(encoding="utf-8").split()[0].startswith("listen:"):
        return listen_run(chosen.read_text(encoding="utf-8").split()[0].split(":", 1)[1])      # "listen:<run id>" = earshot hears that run's videos
    if chosen.exists():
        plan, want = [("mot", ROOT / x) if x == "film-auto" else (x.split(":")[1], ROOT / x) if x.startswith("write:") else (json.loads((ROOT / x).read_text(encoding="utf-8")).get("brand") or x.split("/")[2], ROOT / x) for x in chosen.read_text(encoding="utf-8").split()], []
    for b, f in [x for x in plan if x[1].name.startswith("write:")]:      # "write:lab:short" = let the autopilot research and write one now
        plan.remove((b, f))
        _, wb, form = f.name.split(":")
        try:
            s = write_story(wb, form)
            out = ROOT / "output" / f"_explain-{wb}-{form}-{s['slug'][:40]}.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
            log(f"{wb.upper()} SCRIPT " + json.dumps(s, ensure_ascii=True)[:6000])
            plan.append((wb, out))
        except Exception as e:  # noqa: BLE001
            log(f"{wb.upper()} {form} not written:", str(e)[:600])
    for _ in range(sum(1 for b, f in plan if f.name == "film-auto")):      # "film-auto" in the plan = let the autopilot write a film now
        plan.remove(next(x for x in plan if x[1].name == "film-auto"))
        try:
            s = write_story("mot")
            writer_mem = __import__("worker.writer", fromlist=["remember"])
            writer_mem.remember(s)
            f = ROOT / "output" / f"_film-{s['slug'][:40]}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
            plan.append(("mot", f))
        except Exception as e:  # noqa: BLE001
            log("MOT film not written:", str(e)[:400])
    log("TEST PLAN:", ", ".join(f"{b} {f.stem}" for b, f in plan) or "stockpile")
    keep = ROOT / "output" / "_mot-scripts"
    keep.mkdir(parents=True, exist_ok=True)
    from worker import writer
    for fmt in want:
        try:
            s = write_story("mot", fmt)
            writer.remember(s)
        except Exception as e:  # noqa: BLE001
            log(f"MOT {fmt} not written:", str(e)[:500])
            continue
        f = keep / f"{fmt}-{s['slug'][:40]}.json"
        f.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
        log("MOT SCRIPT " + json.dumps(s, ensure_ascii=True))
        plan.append(("mot", f))
    if MOT_WRITE_ONLY:
        log(f"{len(plan)} of {len(want)} scripts written")
        return 0 if plan else 1
    if not plan and chosen.exists():      # the test asked for particular videos and none could be written: stop, do not render others
        log("nothing from the test plan could be written")
        return 1
    if not plan:
        plan = sorted(((b, f) for b in ("ntm", "cpf") for f in sorted((STORY_STOCK / b).glob("*.json"))[1:3]), key=lambda x: x[1].name)
    for brand, f in plan:
        try:
            job = make_story(brand, "", json.loads(f.read_text(encoding="utf-8")))
            d = pipeline.job_dir(job["job_id"])
            shutil.copy(d / "final.mp4", d / "preview.mp4")      # full quality for the owner to judge
            side = ROOT / "output" / f"{job['job_id']}"
            log("story file:", json.dumps(json.loads((side / "script.json").read_text(encoding="utf-8")), ensure_ascii=True)[:6000])
            heard = side / "voice" / "heard.json"
            if heard.exists():
                log("listen check:", heard.read_text(encoding="utf-8").replace("\n", "")[:3000])
            done += 1
        except Exception as e:  # noqa: BLE001
            log(f"{brand.upper()} STORY FAILED:", str(e)[:800])
    log(f"{done} of {len(plan)} preview episodes made")
    return 0 if done else 1


# ------------------------------------------------------------------ phone taps + social posts (was NTM 04)
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _download_artifact(url: str, hdr: dict) -> bytes:
    """GitHub answers with a redirect to blob storage; follow it WITHOUT the GitHub token (storage rejects it)."""
    try:
        urllib.request.build_opener(_NoRedirect).open(urllib.request.Request(url, headers=hdr), timeout=60)
        raise RuntimeError("expected a redirect for the artifact download")
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            raise
        loc = e.headers["Location"]
    return urllib.request.urlopen(loc, timeout=300).read()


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
            data = _download_artifact(a["archive_download_url"], hdr)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = [n for n in z.namelist() if n.startswith(job["job_id"] + "/")]
                for n in names:
                    z.extract(n, ROOT / "output")
            if names:      # each channel has its own artifact per run now: keep looking until this job's file is found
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
            log("media download failed for", j["job_id"], type(e).__name__, str(e)[:150])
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


def use_latest(cmd: str) -> None:
    """A run that waited in line was handed the records from when it was queued, and would repeat the video the run
    before it just made. Load the newest records (and code) first; if that fails, stop rather than post twice."""
    import subprocess
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF_NAME") != "main" or cmd == "test" or os.environ.get("FACTORY_LATEST"):
        return
    for wait in (0, 10, 30):
        time.sleep(wait)
        if subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main"], cwd=ROOT).returncode == 0:
            break
    else:
        raise SystemExit("could not load the newest records; the next run tries again")
    subprocess.run(["git", "reset", "-q", "--hard", "FETCH_HEAD"], cwd=ROOT, check=True)
    os.environ["FACTORY_LATEST"] = "1"
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, "-m", "ci.run", *sys.argv[1:]])


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "produce"
    use_latest(cmd)
    NEW_MEDIA.parent.mkdir(parents=True, exist_ok=True)
    ok = True
    if cmd == "produce":
        only = os.environ.get("ONLY_BRAND", "")
        if only in ("", "ntm"):
            fill_ntm_deck()
        for name, fn in (("ntm", produce_ntm), ("cpf", produce_cpf), ("mot", produce_mot), ("lab", lambda: produce_explain("lab")), ("tmrw", lambda: produce_explain("tmrw"))):
            if only and only != name:
                continue
            try:
                fn()
            except Exception as e:  # noqa: BLE001 - one brand failing must not stop the other
                ok = False
                log(f"{name.upper()} FAILED:", str(e)[:500])
        refill_stock(only)
    elif cmd == "poll":
        poll()
    elif cmd == "listen":
        return listen_run(os.environ.get("FROM_RUN", ""))
    elif cmd == "test" and os.environ.get("ONLY_BRAND") == "ntm":   # branch-only: voice test
        return test_stories()
    elif cmd == "test":
        produce_cpf(upload=False)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

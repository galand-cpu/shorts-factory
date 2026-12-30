"""The daily learning cycle (owner 2026-12-29: "the next video should benefit from what the system learned yesterday").

For Notice the Mind, Unstoppable Steps and CanPolymer, every day:
 1. the niche's top videos (worker/trends/breakouts.py: 6 rankings, refreshed daily, new searches every 3 days)
 2. our own finished videos: measured audio/visual numbers + production scores (worker/learning/av.py) and their
    public 72-hour views (ci/run.py record_views)
 3. compare: where our videos differ from the niche's best (length, title style), what worked on our own channel
    (top half vs bottom half by views), which production scores stay weak
 4. update the channel's versioned profile (worker/learning/profile.py) -> it goes into the writers' prompts
 5. voice check (worker/learning/voice.py): the primary stays unless the evidence rule says otherwise
 6. write data/learning/report-YYYY-MM-DD.md: what was studied, learned, changed, kept, retired, tested next
Run: python -m worker.learning.daily [brand ...] | revert <brand> <version> | voice-revert <brand>
Every learned rule cites its numbers. Nothing is learned from fewer than MIN_OWN of our own videos.
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from worker.learning import profile, voice  # noqa: E402

DATA = ROOT / "data" / "learning"
BRANDS = ("ntm", "mot", "cpf", "lab", "tmrw", "orbit", "acorn")
NAMES = {"ntm": "Notice the Mind", "mot": "Unstoppable Steps", "cpf": "CanPolymer", "lab": "The Mind Lab", "tmrw": "Tomorrow Explained",
         "orbit": "Little Orbit", "acorn": "Acorn Lane Pals"}
KIDS = {"orbit", "acorn"}        # made in their own workflows; their records are orbit/history.json and acorn/history.json
STUDY_HERE = ("lab", "tmrw", "orbit", "acorn")      # their top-video study runs here (the others run it inside the daily research)
NEW_STUDIES_PER_DAY = 2        # full searches (300 free units each) for at most 2 of them a day; the rest only refresh (1-4 units)


def due_studies() -> set:
    """The (at most) NEW_STUDIES_PER_DAY channels whose top-video study is oldest, so the shared free quota stays small."""
    from worker.trends import breakouts
    age = {}
    for b in STUDY_HERE:
        d = _load(ROOT / "data" / "research" / b / "breakouts.json", {}).get("date")
        days = (date.today() - date.fromisoformat(d)).days if d else 999
        if days >= breakouts.EVERY_DAYS:
            age[b] = days
    return set(sorted(age, key=lambda b: -age[b])[:NEW_STUDIES_PER_DAY])
MIN_OWN = 6            # own videos with 72-hour views needed before "what worked for us" rules
LIFT = 1.3             # the better half must get 1.3x the views
MOOD = {"tense": "Suspense", "warm": "Emotional", "playful": "Curiosity", "calm": "Calm", "dramatic": "Dramatic", "cinematic": "Cinematic",
        "motivational": "Motivational", "industrial": "Industrial", "educational": "Educational", "film": "Cinematic"}


def _load(f: Path, default):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def kids_videos(brand: str) -> list[dict]:
    out = []
    for h in _load(ROOT / brand / "history.json", []):
        if brand == "acorn":
            pairs = [("episode", h.get("youtube"), h.get("publish_at")), ("short", h.get("short"), h.get("short_at"))]
        else:
            pairs = [(k, v, (h.get("publish") or {}).get(k)) for k, v in (h.get("youtube") or {}).items()]
        for kind, vid, at in pairs:
            if not vid:
                continue
            j = {"youtube_id": vid, "publish_at": at, "title": h.get("title", ""), "kind": kind, "music": "playful"}
            av = _load(DATA / brand / "av" / f"{vid}.json", None)
            if av:
                j["av"] = av
            out.append(j)
    return out


def own_videos(brand: str) -> list[dict]:
    if brand in KIDS:
        return kids_videos(brand)
    out = []
    for p in sorted((ROOT / "output").glob("*/job.json")):      # by the brand inside the job: CanPolymer's folders have no -cpf suffix
        j = _load(p, {})
        if j.get("brand") != brand or not j.get("youtube_id") or j.get("cancelled") or j.get("status") == "rejected":
            continue
        av = _load(p.parent / "av.json", None)
        sc = _load(p.parent / "script.json", {})
        if av:
            j["av"] = av
        j["title"] = j.get("title") or sc.get("title", "")
        j["music"] = j.get("music") or _music_of(brand, sc)
        out.append(j)
    return out


def _music_of(brand: str, sc: dict) -> str:
    if brand == "mot":
        return "film"
    if sc.get("music"):          # the explainers (lab, tmrw, cpf) save their mood in the script
        return sc["music"]
    try:
        from worker import writer
        f = next((x for x in writer.FORMATS.get(brand, []) if x["id"] == (sc.get("ingredients") or {}).get("format")), None)
        return (f or {}).get("music", "")
    except Exception:  # noqa: BLE001
        return ""


def fetch_views(brand: str, jobs: list[dict], yt=None) -> int:
    """Public 72-hour view counts of our own videos, kept in data/learning/<brand>/views.json (the factory's job files
    are not touched, so this never collides with its saves). 1 YouTube unit per 50 videos."""
    from datetime import datetime, timedelta, timezone
    f = DATA / brand / "views.json"
    have = _load(f, {})
    cutoff = datetime.now(timezone.utc) - timedelta(hours=72)
    todo = [j["youtube_id"] for j in jobs if j["youtube_id"] not in have and not isinstance(j.get("views_72h"), int) and j.get("publish_at")
            and datetime.fromisoformat(str(j["publish_at"]).replace("Z", "+00:00")) <= cutoff]
    if not todo:
        return 0
    if yt is None:
        from worker.trends import research
        yt = research.youtube_client()
    for i in range(0, len(todo), 50):
        for it in yt.videos().list(part="statistics", id=",".join(todo[i:i + 50])).execute().get("items", []):
            have[it["id"]] = {"views_72h": int(it.get("statistics", {}).get("viewCount", 0)), "checked": date.today().isoformat()}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(have, indent=0), encoding="utf-8")
    return len(todo)


def niche(brand: str) -> dict:
    return _load(ROOT / "data" / "research" / brand / "breakouts.json", {})


def compare_niche(brand: str, mine: list[dict], top: dict) -> list[dict]:
    """Rules from how our videos differ from the niche's top videos (measured on both sides)."""
    from worker.trends.breakouts import features
    rules = []
    lib = top.get("library", [])
    if len(lib) < 8:
        return rules
    secs = [v["seconds"] for v in lib if v.get("seconds")]
    ours = [j["av"]["measured"]["duration"] for j in mine if (j.get("av") or {}).get("measured", {}).get("duration")]
    short = [s for s in secs if s <= 180]
    if short and ours:
        t, o = statistics.median(short), statistics.median(ours)
        if abs(o - t) / t > .35:
            rules.append({"kind": "length", "rule": f"Aim for about {t:.0f} s: the niche's top short videos have a median of {t:.0f} s, ours {o:.0f} s.",
                          "evidence": f"{len(short)} top videos up to 3 min vs our last {len(ours)} measured videos"})
    titles = [j["title"] for j in mine if j.get("title")][-30:]
    if len(titles) >= 5:
        for k, label in (("you", 'say "you" or "your" in the title'), ("number", "put a number in the title"), ("question", "make the title a question")):
            n = sum(features(v["title"])[k] for v in lib) / len(lib)
            o = sum(features(t)[k] for t in titles) / len(titles)
            if n >= .2 and n >= 2 * max(o, .05):
                rules.append({"kind": "title", "rule": f"More often {label}: {n:.0%} of the niche's top videos do, {o:.0%} of ours.",
                              "evidence": f"{len(lib)} top videos vs our last {len(titles)} titles"})
    for r in (top.get("recipes") or [])[:2]:
        rules.append({"kind": "format", "rule": f"Format proven in the niche: {r['format']} ({r['apply']})", "evidence": f"{r['label']}; cites {len(r['evidence'])} top videos"})
    return rules


def what_worked(brand: str, mine: list[dict]) -> list[dict]:
    """Our own results: top half vs bottom half by 72-hour views, for each measured production number."""
    rows = [j for j in mine if isinstance(j.get("views_72h"), int) and (j.get("av") or {}).get("measured")]
    if len(rows) < MIN_OWN:
        return []
    rules = []
    names = {"cuts_per_min": ("cuts per minute", "faster cutting"), "wpm": ("words per minute", "faster narration"), "duration": ("seconds long", "longer videos"),
             "colourfulness": ("colourfulness", "more colourful pictures"), "motion": ("motion", "more movement on screen")}
    for k, (unit, label) in names.items():
        xs = [(j["av"]["measured"].get(k), j["views_72h"]) for j in rows if isinstance(j["av"]["measured"].get(k), (int, float))]
        if len(xs) < MIN_OWN:
            continue
        mid = statistics.median(x for x, _ in xs)
        hi = [v for x, v in xs if x > mid]
        lo = [v for x, v in xs if x <= mid]
        if len(hi) < 3 or len(lo) < 3:
            continue
        mh, ml = statistics.median(hi), statistics.median(lo)
        if mh >= LIFT * max(1, ml):
            rules.append({"kind": "own", "rule": f"Lean towards {label}: our videos above {mid:.1f} {unit} got a median {mh:.0f} views in 72 h vs {ml:.0f} below it.",
                          "evidence": f"{len(xs)} of our own videos"})
        elif ml >= LIFT * max(1, mh):
            rules.append({"kind": "own", "rule": f"Do not push {label}: our videos at or below {mid:.1f} {unit} got a median {ml:.0f} views in 72 h vs {mh:.0f} above it.",
                          "evidence": f"{len(xs)} of our own videos"})
    return rules


def weaknesses(brand: str, mine: list[dict]) -> tuple[list[dict], dict]:
    recent = [j["av"] for j in mine if j.get("av")][-10:]
    dims = {}
    for a in recent:
        for k, v in (a.get("scores") or {}).items():
            if v is not None:
                dims.setdefault(k, []).append(v)
    avg = {k: round(statistics.mean(v), 1) for k, v in dims.items()}
    for a in recent:      # the owner's three bars (2026-12-30): script, visuals, sound - each 7/10 or more on every video
        for k, v in ((a.get("look_sound") or {}).get("bars") or {}).items():
            dims.setdefault("bar:" + k, []).append(v)
    avg = {k: round(statistics.mean(v), 1) for k, v in dims.items()}
    fixes = {"audio": "master to -16..-13 LUFS with the true peak at or below -1 dBFS",
             "pacing": "give every line its own new picture and change the shot or camera at least every 2-3 seconds",
             "visual": "raise contrast, fill the frame and never hold a still or black picture for long",
             "voice": "keep narration at 140-185 words/min (kids shows 100-150) and start speaking within the first second",
             "music": "keep a music or sound bed under the whole video, with no silent gaps",
             "hook": "open with a sharper first line about the viewer", "story": "build a clearer turn", "originality": "use a fresher angle",
             "bar:script": "the editor's lowest mark decides it - fix that mark first: a sharper hook, one clear surprising idea, a real turn and an ending people reply to"}
    # owner: "the goal is for every video to be an 11/10" - anything under 9 gets a fix; under 7 is urgent (it would fail)
    rules = [{"kind": "fix", "rule": (f"URGENT - fix {k}: {v}/10 on our last {len(dims[k])} videos is under the 7/10 minimum; {fixes.get(k, 'improve it')}." if v < 7 else
                                      f"Raise {k} towards 10+: {v}/10 on our last {len(dims[k])} videos; {fixes.get(k, 'improve it')}."),
              "evidence": "worker/learning/av.py scores"}
             for k, v in sorted(avg.items(), key=lambda x: x[1]) if (k == "bar:script" or not k.startswith("bar:")) and v < 9][:3]
    for r in rules:
        r["rule"] = r["rule"].replace("bar:script", "the script")
    return rules, avg


def music_table(mine: list[dict]) -> list[str]:
    by = {}
    for j in mine:
        m = MOOD.get(j.get("music", ""), j.get("music") or "unknown")
        by.setdefault(m, []).append(j.get("views_72h"))
    out = []
    for m, vs in sorted(by.items()):
        got = [v for v in vs if isinstance(v, int)]
        out.append(f"{m}: {len(vs)} videos" + (f", median {statistics.median(got):.0f} views in 72 h" if got else ""))
    return out


def creators_new(brand: str, top: dict) -> list[str]:
    st = DATA / brand / "state.json"
    s = _load(st, {"known": []})
    known = set(s["known"])
    now = {v["creator"] for v in top.get("library", [])}
    new = sorted(now - known)
    s["known"] = sorted(known | now)
    st.parent.mkdir(parents=True, exist_ok=True)
    st.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    return new


def cycle(brand: str, yt=None, ask=None, study: bool = False) -> dict:
    if brand in STUDY_HERE:
        try:
            from worker.trends import breakouts, research
            have = (ROOT / "data" / "research" / brand / "breakouts.json").exists()
            lines = breakouts.run(brand, {}, yt or research.youtube_client(), ask, search=study) if (study or have) else ["top-video study: waiting for its turn (2 new channels a day)"]
            for line in lines:
                print(f"learning {brand}: {line}", flush=True)
        except Exception as e:  # noqa: BLE001 - yesterday's study stays
            print(f"learning {brand}: top-video study skipped ({type(e).__name__}: {str(e)[:120]})", flush=True)
    mine = own_videos(brand)
    try:
        fetch_views(brand, mine, yt)
    except Exception as e:  # noqa: BLE001 - learning goes on with the views already known
        print(f"learning {brand}: views not refreshed ({type(e).__name__}: {str(e)[:120]})", flush=True)
    seen = _load(DATA / brand / "views.json", {})
    for j in mine:
        if not isinstance(j.get("views_72h"), int) and j["youtube_id"] in seen:
            j["views_72h"] = seen[j["youtube_id"]]["views_72h"]
    top = niche(brand)
    learned = compare_niche(brand, mine, top) + what_worked(brand, mine)
    fix, avg = weaknesses(brand, mine)
    learned += fix
    prof, changes = profile.update(brand, learned, f"daily learning {date.today().isoformat()}")
    v = voice.evaluate(brand, mine)
    return {"brand": brand, "own": len(mine), "with_views": sum(isinstance(j.get("views_72h"), int) for j in mine), "measured": sum(bool(j.get("av")) for j in mine),
            "scores": avg, "profile": prof, "changes": changes, "voice": v, "music": music_table(mine), "new_creators": creators_new(brand, top), "top": top}


def report(results: list[dict]) -> Path:
    d = date.today().isoformat()
    L = [f"# Daily learning report - {d}", "",
         "Measured numbers come from public YouTube data and our own video files; recipes marked AI ESTIMATE are the free AI's reading of those numbers.", ""]
    for r in results:
        b, top, p = r["brand"], r["top"], r["profile"]
        L += [f"## {NAMES[b]}", ""]
        ranks = top.get("rankings") or {}
        if ranks:
            L.append(f"**Highest-performing videos studied** ({len(top.get('library', []))} with {top.get('threshold', 1_000_000):,}+ views; refreshed {top.get('refreshed', '?')}):")
            for k, label in (("lifetime_views", "most viewed"), ("fastest_now", "fastest growing now"), ("engagement", "highest engagement"),
                             ("beats_audience_size", "most views for the creator's size"), ("small_creators", "small creators outperforming")):
                for x in ranks.get(k, [])[:2]:
                    L.append(f"- {label}: [{x['title'][:70]}]({x['url']}) - {x['creator']} ({x['value']:,})" if isinstance(x["value"], int)
                             else f"- {label}: [{x['title'][:70]}]({x['url']}) - {x['creator']} ({x['value']})")
        else:
            L.append("- Rankings appear after the next research run" + (f" ({len(top['library'])} top videos already in the library)." if top.get("library") else " (no top-video library yet)."))
        L.append(f"- New creators discovered today: {', '.join(r['new_creators'][:12]) or 'none'}")
        L += ["", "**What the niche's best videos share (measured):**"] + [f"- {m}" for m in top.get("measured", [])[:10]]
        L += ["", f"**Our videos:** {r['own']} published, {r['measured']} measured, {r['with_views']} with 72-hour views.",
              "Production scores (last 10, out of 10): " + (", ".join(f"{k} {v}" for k, v in r["scores"].items()) or "none measured yet")]
        vv = r["voice"]
        L += ["", f"**Voice:** {vv.get('decision')}"]
        if vv.get("primary"):
            vd = voice.load(b)
            L.append(f"- primary: {vd['primary']['id']} ({vd['primary']['style']}); backup: {(vd.get('backup') or {}).get('id')}")
        L += ["", "**Music moods used:** " + ("; ".join(r["music"]) or "none recorded")]
        L += ["", f"**Profile v{p['version']} - what changed today:**"] + ([f"- {c}" for c in r["changes"]] or ["- nothing: no new evidence, earlier rules kept"])
        L += ["", "**Rules applied to upcoming videos:**"] + [f"- {x['rule']} _(evidence: {x['evidence']})_" for x in p["learned"]] + \
             (["- none learned yet"] if not p["learned"] else [])
        L += ["", "**Tested next:** rules added today are checked against our 72-hour views once 6+ new videos have them; a rule the data stops supporting is retired.", ""]
    L += ["## When today's changes take effect (Toronto time)",
          "- This report and the profiles are saved at about 6:45 AM, right after the daily research.",
          "- Notice the Mind, Unstoppable Steps, CanPolymer, The Mind Lab, Tomorrow Explained: from the 8:23 AM factory run onward (every 2 hours).",
          "- Little Orbit: from the 11:05 AM episode run. Acorn Lane Pals: from the 7:40 PM run (tomorrow's three episodes).",
          "- Videos already made or scheduled are never changed; new rules show on videos written after the report.", ""]
    L += ["## Limits (honest)",
          "- Other creators' videos are not downloaded, so their voices, music and animation are not analysed frame by frame or by ear (YouTube/Instagram forbid it). "
          "What is measured for them: views, growth, engagement, audience size, length, titles and public thumbnails.",
          "- Deep audio/visual analysis (FFmpeg, PySceneDetect, OpenCV, faster-whisper) runs on our own finished videos.",
          "- Ollama vision and OpenSceneSense are not used: no GPU on the free GitHub runners and OpenSceneSense was not verified.", ""]
    f = DATA / f"report-{d}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L), encoding="utf-8")
    return f


def run_all(brands=BRANDS, ask=None) -> Path:
    res = []
    try:
        study = due_studies()
    except Exception:  # noqa: BLE001
        study = set()
    for b in brands:
        try:
            res.append(cycle(b, ask=ask, study=b in study))
        except Exception as e:  # noqa: BLE001 - one channel failing never stops the others
            print(f"learning {b} failed: {type(e).__name__}: {e}", flush=True)
    f = report(res)
    for r in res:
        print(f"learning {r['brand']}: profile v{r['profile']['version']}, {len(r['changes'])} change(s); voice: {r['voice'].get('decision')}", flush=True)
    print(f"report: {f}", flush=True)
    return f


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["revert"]:
        print(json.dumps(profile.revert(a[1], int(a[2])), indent=1)[:800])
    elif a[:1] == ["voice-revert"]:
        print(json.dumps(voice.revert(a[1]), indent=1)[:800])
    else:
        run_all(tuple(a) or BRANDS)

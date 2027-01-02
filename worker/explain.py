"""Explainer videos for The Mind Lab ("lab", whiteboard psychology) and Tomorrow Explained ("tmrw", cinematic future tech).

Shorts (9:16, ~45-60 s) and long videos (16:9, ~5-9 min) come from the same pieces:
  topic bank (brand/explain/<brand>-topics.json, refilled by research()) -> writer (free AI through the gateway; long videos are
  outlined, then written chapter by chapter) -> checks + a fact and hook critic -> Kokoro narration -> story.mix (music, effects on
  the camera's cuts, -14 LUFS) -> brand/story/<brand>.js + explain.js + kit.js (CINE camera) -> HyperFrames render -> picture check.
Patterns are learned from successful channels (question titles, the viewer's own experience in the first seconds, one concrete
study or example, a "here's the catch" turn, a takeaway, a visual change every line); nothing is copied.
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "brand" / "explain"
LOG = ROOT / "topics" / "explain-log.json"
KIT = ROOT / "brand" / "story"


class ExplainError(Exception):
    pass


BASE_VIEWS = {"title", "icon", "question", "person", "two", "versus", "list", "stat", "chart", "steps", "scale", "timeline", "end"}
BRANDS = {
    "lab": {"name": "The Mind Lab", "views": BASE_VIEWS | {"brain"}, "music": "playful", "category": "27", "kokoro": ("af_heart", 1.02),
            "fonts": ["900 80px Nunito", "800 80px Nunito"],
            "who": "a psychology channel for teens and adults: habits, emotions, attraction, confidence, relationships and decisions",
            "tone": "curious, warm, relatable and a little funny; talks to 'you'; explains like a smart friend, never like a textbook",
            "patterns": ["Why do we ...? / Why do you ...?", "What happens in your brain when ...", "N signs that ... (only for Shorts lists)",
                         "The psychology of ...", "Why ... is actually ...", "Myth vs fact: ...", "The hidden reason you ..."],
            "pillars": ["habits", "emotions", "attraction", "confidence", "relationships", "decisions", "social life", "memory and the brain"]},
    "tmrw": {"name": "Tomorrow Explained", "views": BASE_VIEWS | {"city", "robot", "network", "globe", "dna", "cell", "lab", "hospital", "space", "road"}, "music": "tense", "category": "28",
             "kokoro": ("am_michael", 1.0), "fonts": ["700 80px Oswald", "800 80px Montserrat", '700 40px "Space Mono"'],
             "who": "a future-technology channel for teens and adults: AI, robots, future cities, inventions, space and how technology changes daily life",
             "tone": "cinematic, exciting and clear, with a sense of wonder; honest about what is real today and what is still a guess",
             "patterns": ["What if ...?", "How ... will change ... by 20XX", "Inside the race to build ...", "Why ... is harder than it looks",
                          "The real reason ...", "What happens when ...", "... explained"],
             "pillars": ["AI", "robots", "future cities", "transport", "space", "energy", "medicine and the body", "everyday gadgets"]},
    # CanPolymer search mode (owner, 2026-12-23): buyers search for answers, so every video answers one real buyer question,
    # titled the way people type it into YouTube/Google, and ends with where to get a quote.
    "cpf": {"name": "CanPolymer", "views": BASE_VIEWS, "music": "tense", "category": "28", "kokoro": ("am_onyx", 0.98),
            "fonts": ["800 80px Montserrat", "700 80px Montserrat"], "search": True,
            "who": "a practical channel for plastics buyers, purchasing managers and plant engineers who buy polypropylene (PP) and polyethylene (PE) resin",
            "tone": "plain, expert and practical, like an experienced resin trader explaining it over coffee; open with a real plant problem in one line, then answer the question clearly; never hype, never sell in the middle",
            "patterns": ["What is ...? (explained)", "... vs ...: which resin for ...?", "How to ...", "Why ... happens (and how to fix it)",
                         "... explained for buyers", "N questions to ask before ...", "How to read a ...", "Does ... need ...?"],
            "pillars": ["melt flow and grades", "PP vs PE", "quality paperwork", "defects and troubleshooting", "buying and pricing",
                        "storage and handling", "processing basics", "recycled and off-grade resin"],
            "trend_q": "plastic resin injection molding explained",
            "quote": "Need PP or PE resin? Request a quote: canpolymer.com"},
}
SKIN = {"cpf": "cpfx"}      # brand/story/cpf.js is CanPolymer's thriller world; its explainer look lives in cpfx.js
ICONS = ("brain heart phone clock coin chat bulb magnet shield scale chart eye lock house person people star check cross bolt moon sun cup book target "
         "hourglass mask fire cloud dumbbell calendar mail question arrow gift robot chip city car drone rocket globe gear battery dna wifi plane satellite "
         "solar atom vr arm search warning leaf water hand server money pellets bag molder bottle cap film pipe truck thermo certificate").split()
MOODS = {"calm", "happy", "sad", "worried", "angry", "shocked", "thinking", "embarrassed", "confident", "love"}
# A+ rule: a scene that is not about the subject is a wrong picture (a robot in a medicine video). These scenes are only
# used for these pillars; every other view (title, icon, person, chart, steps ...) works for any subject.
FIT = {"robot": {"robots", "AI", "future cities", "everyday gadgets", "transport"}, "city": {"future cities", "transport", "energy"},
       "network": {"AI", "everyday gadgets"}, "dna": {"medicine and the body"}, "cell": {"medicine and the body"},
       "hospital": {"medicine and the body", "AI"}, "space": {"space"}, "road": {"transport", "AI", "future cities"},
       "globe": {"space", "energy", "future cities", "AI", "transport"}}
A_PLUS, B_FLOOR = 8, 7      # every editor mark must reach A_PLUS; after all tries the best script >= B_FLOOR is used and logged as below A+
NEED = {"versus": 2, "list": 2, "chart": 2, "steps": 2, "timeline": 2, "scale": 2, "two": 2}
CLICHE = r"\b(delve|tapestry|in today's (world|video)|buckle up|let's dive|game.?changer|unlock|unleash|revolutioni[sz]e|mind.?blowing|smash that|without further ado)\b"


SEARCH_TOPICS = """
SEARCH MODE: the viewers are buyers and engineers looking for an answer. Every title must be a question or phrase they would really type
into YouTube or Google search (plain words, the key term first, e.g. "What is melt flow index?", "PP vs HDPE for food containers").
No clickbait, no puzzles in the title. Facts must be technically correct and standard in the plastics industry (name the test method,
standard or typical range); never quote prices, never name a competitor, never promise a property for a specific grade."""
SEARCH_RULES = """SEARCH MODE (buyers and engineers):
- The title answers a real search: plain words, the key term in the first 40 characters, no clickbait. It may keep curiosity ("... and why it matters").
- First line: one real plant or buying problem in under 2 seconds (a rejected lot, a cracked part, a quote that hides freight), then answer the title's question.
- Teach the answer clearly: what it is, why it happens, what to check. A buyer should be able to act on it today.
- Land a memorable rule of thumb before the end line (e.g. "Same MFI number, different test? Different resin."). Never end on "call your supplier" or "contact us".
- Pick icons that are the thing itself: pellets, bag, molder, bottle, cap, film, pipe, truck, thermo, certificate. If no icon fits, use a title card with the words.
- Never say the resin is "rarely" or "never" the cause (a supplier must not sound like it dodges blame): say what to check first and how to prove it.
- In steps and list items every row needs an icon from the list ("icon|label").
- Never quote prices, never name or criticise a competitor, never promise a property for a specific grade, never call any material "safe" or "food-safe" without the certification behind it.
- "description": first sentence repeats the question and gives the short answer in plain words (it shows in search results).
"""


def _views(brand: str) -> str:
    v = {
        "title": 'a headline. items: ["Up to 5 words", "icon (optional)"]',
        "question": 'a big question card. items: ["The question, max 8 words"]',
        "icon": 'one big drawn icon. items: ["icon", "label, max 5 words"]',
        "person": 'one person with a feeling. items: ["mood", "thought bubble, max 8 words (optional)", "icon in the bubble instead of words (optional)"]',
        "two": 'two people. items: ["mood left", "mood right", "left says (max 7 words)", "right says (max 7 words)"]',
        "versus": 'two sides compared. items: ["icon|label", "icon|label"]',
        "list": 'up to 4 rows. items: ["icon|short text", ...]',
        "stat": 'one big number counting up. items: ["the number exactly as in the facts, e.g. 25% or 66 days", "label, max 6 words"]',
        "chart": 'up to 4 bars. items: ["label|number", ...] (numbers only from the facts)',
        "steps": 'a 2-4 step flow with arrows. items: ["icon|label", ...]',
        "scale": 'a balance tipping. items: ["left label", "right label", "left or right (the heavier side)"]',
        "timeline": 'points in time. items: ["year or time|label", ...] (2-4 points)',
        "end": "the last line only. items: []",
        "brain": 'a drawn brain with one part lit. items: ["front|amygdala|reward|memory|back|whole", "label, max 6 words"]',
        "city": 'a living future city. items: ["night|day|green|flying", "caption, max 6 words"]',
        "robot": 'a robot doing something. items: ["wave|think|work|walk|talk", "speech bubble, max 7 words (optional)"]',
        "network": 'an AI neural network lighting up. items: ["caption, max 6 words"]',
        "globe": 'the turning Earth with glowing routes. items: ["caption, max 6 words"]',
        "dna": 'a turning DNA double helix. items: ["spin|cut|fix", "caption, max 6 words"] (cut = an editing tool cuts it; fix = cut, then repaired)',
        "cell": 'inside a living cell, slowly zooming to the nucleus. items: ["caption, max 6 words"]',
        "lab": 'a science lab: bubbling flasks, a microscope, a screen of genetic code, a researcher. items: ["caption, max 6 words"]',
        "hospital": 'a patient in a hospital bed, heart monitor, drip, a doctor. items: ["caption, max 6 words"]',
        "space": 'a planet with a rocket in orbit and a satellite. items: ["moon|mars|earth", "caption, max 6 words"]',
        "road": 'a road seen from behind a car; with self, the car scans the cars ahead with lidar. items: ["self|traffic", "caption, max 6 words"]',
    }
    return "\n".join(f"- {k}: {v[k]}" for k in sorted(BRANDS[brand]["views"]))


# ------------------------------------------------------------------ topics
def _log() -> list:
    try:
        return json.loads(LOG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def topics(brand: str) -> list[dict]:
    try:
        return json.loads((BANK / f"{brand}-topics.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _working(brand: str) -> str:
    out = ""
    try:
        from .trends import learn
        out = learn.lessons_text(brand) + "\n"
    except Exception:  # noqa: BLE001
        pass
    try:      # the niche's top videos + the channel's learned production profile (worker/learning)
        from .trends import breakouts
        from .learning import profile
        out += breakouts.text(brand) + __import__('worker.learning.reference', fromlist=['text']).text(brand, writer="explain") + profile.text(brand)
    except Exception:  # noqa: BLE001
        pass
    return out


def pick_topic(brand: str, form: str) -> dict:
    """The topic not used for the longest time (never used first), from the pillar used least lately."""
    log = [x for x in _log() if x.get("brand") == brand]
    last = {x["topic"]: n for n, x in enumerate(log)}
    pil = [x.get("pillar") for x in log[-6:]]
    bank = [t for t in topics(brand) if form in t.get("form", "short long")]
    if not bank:
        raise ExplainError(f"no {brand} topics")
    rng = random.Random(len(log) * 7 + len(form))
    return min(bank, key=lambda t: (last.get(t["id"], -1), pil.count(t.get("pillar")), rng.random()))


def remember(s: dict, brand: str) -> None:
    log = _log()
    log.append({"brand": brand, "date": date.today().isoformat(), "topic": s.get("topic", ""), "pillar": s.get("pillar", ""), "form": s.get("explain"), "title": s["title"]})
    LOG.write_text(json.dumps(log[-500:], indent=0), encoding="utf-8")


def trending(brand: str, n: int = 12) -> list[str]:
    """Titles of popular recent videos in the niche (public data via the YouTube API), used only to learn what people click on."""
    try:
        from googleapiclient.discovery import build
        from . import youtube
        tok = next((b for b in (brand, "ntm", "mot") if youtube.token_path(b).exists()), None)
        if not tok:
            return []
        yt = build("youtube", "v3", credentials=youtube._creds(tok), cache_discovery=False)
        q = BRANDS[brand].get("trend_q") or {"lab": "psychology explained animation", "tmrw": "future technology explained animation"}[brand]
        r = yt.search().list(part="snippet", q=q, type="video", order="viewCount", maxResults=n, relevanceLanguage="en",
                             publishedAfter=(date.today() - timedelta(days=90)).isoformat() + "T00:00:00Z").execute()
        return [x["snippet"]["title"] for x in r.get("items", [])]
    except Exception as e:  # noqa: BLE001 - research is a bonus; the bank still works without it
        print("trend research skipped:", str(e)[:160], flush=True)
        return []


def research(brand: str, ask, want: int = 10) -> int:
    """Add new topic ideas to the bank when it runs low. Popular titles only teach patterns; every idea must be new and true."""
    have = topics(brand)
    used = {x["topic"] for x in _log() if x.get("brand") == brand}
    if len([t for t in have if t["id"] not in used]) >= 12:
        return 0
    b = BRANDS[brand]
    hot = trending(brand)
    STR = {"type": "STRING"}
    schema = {"type": "OBJECT", "required": ["topics"], "properties": {"topics": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["id", "title", "angle", "facts", "pillar"],
              "properties": {"id": STR, "title": STR, "angle": STR, "pillar": {"type": "STRING", "enum": b["pillars"]}, "facts": {"type": "ARRAY", "items": STR}}}}}}
    text = f"""You plan videos for {b['name']}, {b['who']}.
Suggest {want} NEW video topics. Each needs: a short id (kebab-case), a working title in one of these proven patterns: {'; '.join(b['patterns'])};
the angle (what the viewer will understand afterwards, one sentence); the pillar; and 2-4 facts that are well established and widely documented,
each with the study, organisation or year in brackets. If you are not sure a fact is true, leave it out. For predictions, say who predicts it.
Do not repeat any of these existing topics: {', '.join(t['title'] for t in have)[:3000]}
""" + (SEARCH_TOPICS if b.get("search") else "") + (f"\nThese recent titles are popular in the niche. Learn what makes people curious, but do not copy their topics or wording:\n- " + "\n- ".join(hot) if hot else "")
    r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .9}}))
    ids = {t["id"] for t in have}
    new = []
    for t in r.get("topics", []):
        t["id"] = re.sub(r"[^a-z0-9]+", "-", str(t.get("id", "")).lower()).strip("-")[:50]
        if t["id"] and t["id"] not in ids and len(t.get("facts", [])) >= 2:
            new.append({**t, "form": "short long", "source": "ai research " + date.today().isoformat()})
            ids.add(t["id"])
    (BANK / f"{brand}-topics.json").write_text(json.dumps(have + new, indent=1, ensure_ascii=False), encoding="utf-8")
    return len(new)


# ------------------------------------------------------------------ writing
def _line_schema(brand: str) -> dict:
    STR = {"type": "STRING"}
    return {"type": "OBJECT", "required": ["text", "view", "items", "pause"], "propertyOrdering": ["text", "view", "items", "pause"],
            "properties": {"text": STR, "view": {"type": "STRING", "enum": sorted(BRANDS[brand]["views"])}, "items": {"type": "ARRAY", "items": STR},
                           "pause": {"type": "NUMBER"}}}      # seconds of silence after the line: lets the research's pauses be written at all


def _rules(brand: str, form: str) -> str:
    b = BRANDS[brand]
    return f"""CHANNEL: {b['name']}, {b['who']}. Tone: {b['tone']}.
WHAT WORKS (learned from successful channels; use the techniques, never their scripts or characters):
- The first line must hit in 2 seconds: the viewer's own experience, or a big question the title promises. No greeting, no channel name, no "in this video".
- Deliver on the title quickly, then go deeper: explain why it happens with one concrete study, example or real project, then a turn ("But here's the catch..."), then a takeaway the viewer can use or think about.
- Short spoken sentences, max 20 words per line. Talk to "you". Concrete images beat abstract words.
- Every line has its own picture (view) that SHOWS what the sentence says: if you hear "a cell", you see a cell; a patient, a hospital; a rocket, space.
  A picture from another subject is a mistake. Never the same view twice in a row; use many different views. Put words on screen only when they help.
- Scenes only for their subjects: {"; ".join(f"{v}: {', '.join(sorted(p))}" for v, p in FIT.items() if v in BRANDS[brand]['views'])}.
- Numbers only from the FACTS given. Predictions must sound like predictions ("could", "experts expect"). Never invent studies, names or numbers.
- Allowed icons: {', '.join(ICONS)}. Allowed moods: {', '.join(sorted(MOODS))}.
VIEWS:
{_views(brand)}
""" + (SEARCH_RULES if b.get("search") else "") + ("SHORT: exactly 12 lines, each line 9-13 spoken words (count them: about 130 words in total; under 100 is rejected), at least 6 different views. "
       "The last line uses the end view and invites the viewer to follow for more.\n" if form == "short" else "")


def _fit_views(s: dict, topic: dict) -> int:
    """A scene that does not belong to the topic's subject becomes a headline of the spoken words. Returns how many were changed."""
    pil, n = topic.get("pillar", ""), 0
    for l in s.get("lines") or []:
        if l.get("view") in FIT and pil and pil not in FIT[l["view"]]:
            l["view"], l["items"], n = "title", [" ".join(str(l.get("text", "")).rstrip(".!?").split()[:6])[:44]], n + 1
    return n


SCENE_ITEMS = {"dna": lambda t: ["spin", t], "space": lambda t: ["moon", t], "road": lambda t: ["self", t], "city": lambda t: ["night", t],
               "robot": lambda t: ["think", t], "brain": lambda t: ["whole", t]}


def _balance(s: dict, topic: dict, brand: str) -> int:
    """A+ variety: no scene more than its share, and plain headlines at most ~1 line in 5 (the rest become topic scenes captioned
    with the same words). Returns how many lines changed."""
    lines, pil = s.get("lines") or [], topic.get("pillar", "")
    scenes = [v for v in sorted(BRANDS[brand]["views"]) if (v in FIT and pil in FIT[v]) or v in ("lab", "brain")]
    if not lines or not scenes:
        return 0
    cap, used, n = max(3, len(lines) // 10), {}, 0
    for l in lines:
        used[l["view"]] = used.get(l["view"], 0) + 1
    def swap(l):
        free = [v for v in scenes if used.get(v, 0) < cap]
        if not free:
            return False
        v = min(free, key=lambda x: used.get(x, 0))
        cap_txt = (l.get("items") or [""])[-1].split("|")[-1] or " ".join(l["text"].split()[:6])
        used[l["view"]] -= 1
        l["view"], l["items"] = v, SCENE_ITEMS.get(v, lambda t: [t])(cap_txt[:44])
        used[v] = used.get(v, 0) + 1
        return True
    for l in lines:      # over-used scenes first
        if l["view"] in scenes and used[l["view"]] > cap:
            n += swap(l)
    titles = [l for j, l in enumerate(lines) if l["view"] == "title" and j and not l.get("chapter")]
    for l in (titles[::2] + titles[1::2])[: max(0, used.get("title", 0) - len(lines) // 5)]:
        n += swap(l)
    return n


def _validate(s: dict, brand: str, form: str) -> list[str]:
    bad, views = [], BRANDS[brand]["views"]
    lines = s.get("lines") or []
    for n, l in enumerate(lines):
        l["text"] = re.sub(r"\s+", " ", str(l.get("text", ""))).replace("*", "").strip()
        try:
            pz = float(l.get("pause") or .22)
        except (TypeError, ValueError):
            pz = .22
        l["who"], l["pause"] = "narr", round(min(1.0, max(.12, pz)), 2)
        l["items"] = [re.sub(r"\s+", " ", str(x)).strip()[:70] for x in (l.get("items") or []) if str(x).strip() != ""]
        if l.get("view") not in views:
            l["view"] = "title"
        if not l["text"]:
            bad.append(f"line {n + 1} is empty")
        if len(l["text"].split()) > 24:
            bad.append(f"line {n + 1} is too long ({len(l['text'].split())} words)")
        if re.search(CLICHE, l["text"], re.I):
            bad.append(f"line {n + 1} uses a cliche")
        v, it = l["view"], l["items"]
        if len(it) < NEED.get(v, 0) and form == "long":      # in a 100-line script, repair one thin picture instead of rejecting everything
            l["view"], l["items"] = "title", [" ".join(l["text"].rstrip(".!?").split()[:6])[:44]]
            v, it = l["view"], l["items"]
        if len(it) < NEED.get(v, 0):
            bad.append(f"line {n + 1} ({v}) needs {NEED[v]} items")
        if v in ("icon",) and it and it[0].lower() not in ICONS:
            it[0] = "star"
        if v in ("versus", "list", "steps"):
            l["items"] = [(x if "|" in x else "|" + x) for x in it]
            l["items"] = ["|".join([p.split("|")[0].strip().lower() if p.split("|")[0].strip().lower() in ICONS else "", p.split("|", 1)[1].strip()]) for p in l["items"]]
        if v == "title" and len(it) > 1 and it[1].lower() not in ICONS:
            it[1] = ""
        if v in ("person", "two"):
            for j in (0, 1) if v == "two" else (0,):
                if j < len(it) and it[j].lower() not in MOODS:
                    it[j] = "calm"
            if v == "person" and len(it) > 2 and it[2].lower() not in ICONS:
                it[2] = ""
        if v in ("stat", "chart"):
            digits = re.findall(r"\d[\d,.]*", " ".join(it))
            if not digits:
                bad.append(f"line {n + 1} ({v}) has no number")
        if n and v == lines[n - 1]["view"] and v != "end":      # repair instead of rejecting a whole long script
            alt = next(x for x in ("title", "icon", *sorted(views - BASE_VIEWS)) if x != v and (n + 1 >= len(lines) or x != lines[n + 1].get("view")))
            words = (it[-1].split("|")[-1] if it else " ".join(l["text"].split()[:5]))[:40]
            l["view"], l["items"] = alt, {"title": [words], "icon": ["star", words]}.get(alt, ["flying" if alt == "city" else "think" if alt == "robot" else "whole" if alt == "brain" else words, words])
    if lines and lines[-1]["view"] != "end":
        bad.append("the last line must use the end view")
    if lines and any(l["view"] == "end" for l in lines[:-1]):
        bad.append("only the last line may use the end view")
    words = sum(len(l["text"].split()) for l in lines)
    lo, hi = (100, 160) if form == "short" else (850, 1500)
    if not lo <= words <= hi:
        bad.append(f"{words} words (needs {lo}-{hi})")
    if len({l["view"] for l in lines}) < (6 if form == "short" else 10):
        bad.append("too few kinds of view")
    if not s.get("title"):
        bad.append("no title")
    return bad


def _true_numbers(s: dict, topic: dict) -> None:
    """A chart or big number may only show numbers from the researched facts; otherwise the line becomes a headline."""
    known = {re.sub(r"[^\d.]", "", x).strip(".") for x in re.findall(r"\d[\d,.]*", " ".join(topic.get("facts", [])) + " " + topic.get("title", ""))}
    for l in s.get("lines") or []:
        if l.get("view") not in ("stat", "chart"):
            continue
        nums = {re.sub(r"[^\d.]", "", x).strip(".") for x in re.findall(r"\d[\d,.]*", " ".join(map(str, l.get("items") or [])))}
        if not nums or not nums <= known:
            head = re.sub(r"\d[\d,.%]*\s*", "", " ".join(str(l.get("text", "")).rstrip(".!?").split()[:6])).strip()
            l["view"], l["items"] = "title", [head[:44]]


HOOK_TEST = {"cpf": "would a plastics buyer or engineer who searched this question click it and keep watching, because the first line names their real problem and the answer comes fast? Calm and clear is right for this audience; hype is wrong."}


def critic(s: dict, brand: str, topic: dict, ask) -> tuple[int, list[str]]:
    """A second read: facts, the hook and the payoff. Returns (score 1-10, problems)."""
    STR = {"type": "STRING"}
    I = {"type": "INTEGER"}
    schema = {"type": "OBJECT", "required": ["hook", "clear", "true", "pictures", "payoff", "wrong_pictures", "problems"], "properties": {"hook": I, "clear": I,
              "true": I, "pictures": I, "payoff": I, "wrong_pictures": {"type": "ARRAY", "items": I}, "problems": {"type": "ARRAY", "items": STR}}}
    script = "\n".join(f"{n + 1}. [{l['view']}: {' / '.join(l['items'])}] {l['text']}" for n, l in enumerate(s["lines"]))
    text = f"""You are the toughest editor of {BRANDS[brand]['name']}, grading for an A+ standard: 8 = as good as the best videos of the
biggest channels in this niche, 5 = average YouTube. Score this {s['explain']} video script 1-10 on:
hook: {HOOK_TEST.get(brand, "would a scrolling teenager stop in the first 2 seconds and keep watching?")} clear: does the viewer understand WHY, heard once?
true: is every claim accurate and fairly stated (no invented studies or numbers, predictions marked as predictions)?
pictures: does the picture in [brackets] on every line show what that line says? A picture from another subject (a robot in a medicine
video) or a vague one counts against it. List the line numbers of wrong or vague pictures in wrong_pictures. The last line's [end] picture is the channel's
animated end card by design: never count it as empty or wrong.
payoff: is there a real twist or surprise in the middle, and does the last spoken line land a memorable takeaway?
Use these facts as ground truth:
{json.dumps(topic.get('facts', []))}
List concrete problems (line number + what to change), most important first. Empty list if none.

TITLE: {s['title']}
{script}"""
    r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .2}}))
    marks = {k: int(r.get(k, 0)) for k in ("hook", "clear", "true", "pictures", "payoff")}
    s["marks"] = marks
    bad = [int(x) for x in r.get("wrong_pictures") or [] if str(x).lstrip("-").isdigit()]
    probs = ([f"lines {bad[:12]} need pictures that show what is said"] if bad else []) + [str(x) for x in r.get("problems", [])][:8]
    return min(marks.values()), probs


def _with_quote(desc: str, brand: str) -> str:
    q = BRANDS[brand].get("quote")
    return f"{desc}\n\n{q}" if q and q not in desc else desc


def _meta(brand: str) -> dict:
    STR = {"type": "STRING"}
    return {"title": STR, "description": STR, "tags": {"type": "ARRAY", "items": STR}}


def _draft(brand: str, ask, form: str, topic: dict, head: str, problems: str) -> dict:
    """One draft from the model (Short in one call; long video outline + chapters)."""
    if form != "short":
        return _write_long(brand, ask, topic, head, problems)
    schema = {"type": "OBJECT", "required": ["title", "description", "tags", "lines"], "propertyOrdering": ["title", "lines", "description", "tags"],
              "properties": {**_meta(brand), "lines": {"type": "ARRAY", "items": _line_schema(brand)}}}
    text = _rules(brand, form) + "\n" + head + """
Write a YouTube Short. "title": max 60 characters, a curiosity title in one of the proven patterns. "description": 2 sentences, no hashtags. "tags": 6 single words.""" + (
        f"\n\nYour last draft was rejected. Fix: {problems}" if problems else "")
    return json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .9 if not problems else .7}}))


FIXABLE = ("words (needs", "kinds of view", "must use the end view", "only the last line may use the end view", "first line must be at most")


def _expand(s: dict, brand: str, form: str, ask, topic: dict, bad: list[str], aim: dict) -> dict:
    """A draft that fails only on length, view variety, the end view or a long hook is repaired, not thrown away:
    the same story, facts and pictures, rewritten to the required size. One call."""
    n, lo, hi = (12, 9, 13) if form == "short" else (len(s["lines"]), 10, 16)
    script = "\n".join(f"{i + 1}. [{l['view']}: {' / '.join(l.get('items') or [])}] (pause {l.get('pause', .22)}) {l['text']}" for i, l in enumerate(s["lines"]))
    text = _rules(brand, form) + f"""
TOPIC: {topic['title']}
FACTS (the only numbers you may use):
""" + "\n".join(f"- {f}" for f in topic.get("facts", [])) + (_ref_text(aim) if aim else "") + f"""
YOUR DRAFT:
{script}

It was rejected only for: {'; '.join(bad)}.
Rewrite it as exactly {n} lines, each line {lo}-{hi} spoken words (count every line; too short is rejected). Keep the same story, hook
idea and facts; add a concrete example, image or consequence from the FACTS where a line is thin - never invent numbers.
The first line is at most {aim.get('hook_words', 14) if aim else 14} words. Use at least {6 if form == 'short' else 10} different views, never the same view twice in a row;
only the last line uses the end view. Give every line its "pause" as in RESEARCH TARGETS."""
    schema = {"type": "OBJECT", "required": ["lines"], "properties": {"lines": {"type": "ARRAY", "items": _line_schema(brand)}}}
    r = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": .6}}))
    out = json.loads(json.dumps(s))
    out["lines"] = r.get("lines") or s["lines"]
    return out


def _ref_text(aim: dict) -> str:
    from .learning import reference as _r
    return _r.targets_text(aim)


def _tune_pauses(s: dict, aim: dict) -> int:
    """If the writer still missed the researched pauses, set them by rule on the beats that carry weight: after the hook,
    on questions, before a turn ('But', 'So', 'Here'...), before the takeaway. Returns how many lines changed. Recorded."""
    from .learning import reference as _r
    lines = s.get("lines") or []
    if len(lines) < 4 or not aim:
        return 0
    words = sum(len(str(l.get("text", "")).split()) for l in lines)
    k = max(2, round(aim["pauses_per_min"] * words / _r.SPOKEN_WPM))
    turn = re.compile(r"^(but|so|here|now|that is why|that's why|this is why|the catch|instead|yet)\b", re.I)
    score = {0: 5}
    for i, l in enumerate(lines[:-1]):
        t = str(l.get("text", "")).strip()
        if t.endswith("?"):
            score[i] = score.get(i, 0) + 3
        if i + 1 < len(lines) - 1 and turn.match(str(lines[i + 1].get("text", "")).strip()):
            score[i] = score.get(i, 0) + 4
    score[len(lines) - 2] = score.get(len(lines) - 2, 0) + 2      # before the ending
    rank = sorted(range(len(lines) - 1), key=lambda i: (-score.get(i, 0), i))
    new = [.22] * len(lines)
    for j, i in enumerate(rank[:k]):
        new[i] = .7 if j < 2 else .45
    new[-1] = float(lines[-1].get("pause") or .3)
    changed = sum(abs(float(l.get("pause") or 0) - v) > .01 for l, v in zip(lines, new))
    for l, v in zip(lines, new):
        l["pause"] = v
    return changed


def write(brand: str, ask, form: str = "short", tries: int = 0) -> dict:
    """A checked script. ask(request) -> the model's text (the gateway to the free model)."""
    topic = pick_topic(brand, form)
    facts = "\n".join(f"- {f}" for f in topic.get("facts", []))
    head = f"TOPIC: {topic['title']}\nANGLE: {topic['angle']}\nFACTS (the only numbers you may use):\n{facts}\n" + _working(brand)
    try:      # the research as numbers the writer can hit and the code can check (worker/learning/reference.py)
        from .learning import reference as _ref
        aim = _ref.targets(brand, form)
        head += _ref.targets_text(aim)
    except Exception:  # noqa: BLE001 - research is a help, never a reason to miss a video
        _ref, aim = None, {}
    problems, best = "", None
    tries = tries or (4 if form == "short" else 3)
    for n in range(tries):
        try:
            s = _draft(brand, ask, form, topic, head, problems)
        except Exception as e:  # noqa: BLE001 - a slow or failing AI on a later try must not throw away a checked 7/10 draft
            if not best:
                raise
            print(f"{brand} {form} try {n + 1}: the AI stopped answering ({str(e)[:120]}); using the best checked draft", flush=True)
            break
        s.update(brand=brand, explain=form, topic=topic["id"], pillar=topic.get("pillar", ""), slug=re.sub(r"[^a-z0-9]+", "-", str(s.get("title", "")).lower()).strip("-")[:60])
        _true_numbers(s, topic)
        _fit_views(s, topic)
        bad = _validate(s, brand, form)
        if aim and s.get("lines") and len(str(s["lines"][0].get("text", "")).split()) > aim.get("hook_words", 99):
            bad.append(f"the first line must be at most {aim['hook_words']} words")
        if bad and form == "short" and all(any(f in b for f in FIXABLE) for b in bad):      # repair the draft instead of starting over
            try:
                fixed = _expand(s, brand, form, ask, topic, bad, aim)
                _true_numbers(fixed, topic)
                _fit_views(fixed, topic)
                bad2 = _validate(fixed, brand, form)
                print(f"{brand} {form} try {n + 1}: repaired ({'; '.join(bad)[:120]}) -> {'; '.join(bad2)[:120] or 'passes the checks'}", flush=True)
                if len(bad2) <= len(bad):
                    s, bad = fixed, bad2
            except Exception as e:  # noqa: BLE001 - the repair is a help; the untouched draft's problems stand
                print(f"{brand} {form} try {n + 1}: repair failed ({str(e)[:100]})", flush=True)
        if not bad and _ref and aim:
            first = _ref.check(s, aim)
            s["research_applied"] = {"by_writer": {k: v["met"] for k, v in first.items() if isinstance(v, dict)}}
            if not (first["pauses"]["met"] and first["key_beats"]["met"]):
                s["research_applied"]["pauses_set_by_rule"] = _tune_pauses(s, aim)
        if not bad:
            try:
                score, notes = critic(s, brand, topic, ask)
            except Exception as e:  # noqa: BLE001 - same rule: keep the best checked draft
                if not best:
                    raise
                print(f"{brand} {form} try {n + 1}: the editor could not answer ({str(e)[:120]}); using the best checked draft", flush=True)
                break
            s["editor"] = score
            if score >= B_FLOOR and score > (best or {}).get("editor", 0):
                best = json.loads(json.dumps(s))
            if score >= A_PLUS:
                s["tags"] = [str(x).strip("#").lower() for x in s.get("tags", [])][:8] or BRANDS[brand]["pillars"][:3]
                s["description"] = _with_quote(str(s.get("description", "")).strip(), brand)
                s["ingredients"] = {"format": form, "lesson": topic["id"], "place": topic.get("pillar", ""), "opener": s["lines"][0]["view"], "cast": brand}
                s["people"] = {}
                _balance(s, topic, brand)      # after the editor's approval: plain cards -> topic scenes, captioned with the same words
                s["research_check"] = _ref.check(s, aim) if _ref else {}
                return s
            bad = [f"editor score {score}/10"] + notes
        problems = "; ".join(bad)[:1800]
        print(f"{brand} {form} try {n + 1}: {problems[:300]}", flush=True)
    if best:      # nothing reached A+: the best checked script still goes out (a channel never goes dark), marked so it shows in the log
        print(f"{brand} {form}: below A+ after {tries} tries, using the best (editor {best['editor']}, {best.get('marks')})", flush=True)
        best["below_a_plus"] = True
        best["tags"] = [str(x).strip("#").lower() for x in best.get("tags", [])][:8] or BRANDS[brand]["pillars"][:3]
        best["description"] = _with_quote(str(best.get("description", "")).strip(), brand)
        best["ingredients"] = {"format": form, "lesson": topic["id"], "place": topic.get("pillar", ""), "opener": best["lines"][0]["view"], "cast": brand}
        best["people"] = {}
        _balance(best, topic, brand)
        best["research_check"] = _ref.check(best, aim) if _ref else {}
        return best
    raise ExplainError(f"no usable {form} script after {tries} tries: {problems[:400]}")


def _write_long(brand: str, ask, topic: dict, head: str, problems: str) -> dict:
    """Outline first (5-7 chapters), then each chapter on its own so a 6-9 minute script stays focused."""
    STR = {"type": "STRING"}
    oschema = {"type": "OBJECT", "required": ["title", "description", "tags", "chapters"], "properties": {**_meta(brand), "chapters": {"type": "ARRAY", "items": {
        "type": "OBJECT", "required": ["name", "points"], "properties": {"name": STR, "points": {"type": "ARRAY", "items": STR}}}}}}
    text = _rules(brand, "long") + "\n" + head + """
Plan a 6-9 minute YouTube video (about 1000-1300 spoken words). "title": max 70 characters, a curiosity title in one of the proven patterns.
"chapters": 5-7 chapters, each with a short name (max 5 words) and 3-5 points in story order. Chapter 1 is the hook: prove the title in the
first 10 seconds, say why it matters to the viewer, then what the video will reveal. Build curiosity from chapter to chapter (each chapter
ends on a question the next one answers). Keep the best surprise for the second half. The last chapter lands the takeaway.
"description": 3 sentences, no hashtags. "tags": 8 single words.""" + (f"\n\nThe last version was rejected. Fix: {problems}" if problems else "")
    o = json.loads(ask({"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": oschema, "temperature": .85}}))
    chapters = o.get("chapters", [])[:7]
    lines: list[dict] = []
    for ci, ch in enumerate(chapters):
        last = ci == len(chapters) - 1
        cschema = {"type": "OBJECT", "required": ["lines"], "properties": {"lines": {"type": "ARRAY", "items": _line_schema(brand)}}}
        prev = " ".join(l["text"] for l in lines[-4:])
        t2 = _rules(brand, "long") + "\n" + head + f"""
VIDEO: {o.get('title')}
OUTLINE: {json.dumps([c.get('name') for c in chapters])}
Write chapter {ci + 1} of {len(chapters)}: "{ch.get('name')}". Points: {json.dumps(ch.get('points', []))}
{'Start the video: the very first line is the hook.' if ci == 0 else f'Continue naturally from: "{prev}"'}
Write 15-20 lines, 170-240 words (this matters: the whole video must be 6-9 minutes). {'End with a one-line recap of the takeaway, then a final line with the end view thanking the viewer and inviting them to subscribe.' if last else 'End on a line that makes the viewer want the next chapter. Do not use the end view.'}"""
        cl = []
        for go in range(2):      # a chapter that comes back thin is sent back once to be written fuller
            r = json.loads(ask({"contents": [{"parts": [{"text": t2 + ("" if not go else f"\n\nYour chapter had only {words} words. Write it again with 16-20 lines and at least 180 words: add a concrete example, a vivid comparison or what it means for the viewer.")}]}],
                                "generationConfig": {"responseMimeType": "application/json", "responseSchema": cschema, "temperature": .85}}))
            got = [l for l in r.get("lines", []) if l.get("view") != "end" or last]
            words = sum(len(str(l.get("text", "")).split()) for l in got)
            if words > sum(len(str(l.get("text", "")).split()) for l in cl):
                cl = got
            if words >= 150:
                break
        if cl:
            cl[0]["chapter"] = str(ch.get("name", ""))[:40]
            if lines and cl[0].get("view") == lines[-1].get("view"):
                cl[0]["view"] = "title" if lines[-1].get("view") != "title" else "question"
        lines += cl
    return {"title": o.get("title", ""), "description": o.get("description", ""), "tags": o.get("tags", []), "lines": lines}


# ------------------------------------------------------------------ making
def validate(s: dict, brand: str) -> dict:
    bad = _validate(s, brand, s.get("explain", "short"))
    hard = [b for b in bad if "words (needs" not in b and "kinds of view" not in b]
    if hard:
        raise ExplainError("; ".join(hard)[:500])
    return s


def build(s: dict, brand: str, timing: dict, narration: Path, proj: Path) -> None:
    a = proj / "assets"
    a.mkdir(parents=True, exist_ok=True)
    skin = SKIN.get(brand, brand)
    for f in (f"{skin}.js", "explain.js", "kit.js"):
        shutil.copy(KIT / f, a / f)
    shutil.copy(narration, a / "narration.wav")
    total, (w, h) = timing["total"], s["size"]
    js = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    fams = {"lab": ["Nunito"], "tmrw": ["Oswald", "Montserrat", "Space Mono"], "cpf": ["Montserrat"]}[brand]
    spans = "".join(f'<span class="f" style="font-family:\'{f}\';font-weight:{wt}" data-layout-ignore>a</span>' for f in fams for wt in ((800, 900) if f == "Nunito" else (700, 800)))
    (proj / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","assets":"assets"}}', encoding="utf-8")
    (proj / "index.html").write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width={w}, height={h}"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{w}px;height:{h}px;overflow:hidden;background:#000}}#root{{position:relative;width:{w}px;height:{h}px;overflow:hidden}}#cv{{position:absolute;left:0;top:0;z-index:9}}
.f{{position:absolute;left:0;top:0;opacity:0.001;font-size:8px}}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{w}" data-height="{h}">
<canvas id="cv" width="{w}" height="{h}"></canvas>{spans}
<audio id="narration" class="clip" src="assets/narration.wav" data-start="0" data-duration="{total}" data-track-index="4" data-volume="1" data-audio-group="voiceover"></audio>
</div>
<script>const LINES={js(timing["lines"])};const STORY={js(s)};</script>
<script src="assets/{skin}.js"></script><script src="assets/explain.js"></script><script src="assets/kit.js"></script>
<script>const tl=gsap.timeline({{paused:true}}),clk={{t:0}};tl.to(clk,{{t:{total},duration:{total},ease:"none",onUpdate:()=>paint(tl.time())}},0);window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;</script>
</body></html>''', encoding="utf-8")


def looks_ok(video: Path, timing: dict, size: list) -> dict:
    """Every line's picture shows something, and most neighbours differ (works for white paper and dark space)."""
    import io
    import numpy as np
    from PIL import Image
    w, h = (90, 160) if size[1] > size[0] else (160, 90)
    pics = []
    for l in timing["lines"]:
        at = l["s"] + min(1.8, l["d"] * .75)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
        pics.append(np.asarray(Image.open(io.BytesIO(r.stdout)).convert("L"), dtype="float32"))
    edge = [float(np.abs(np.diff(p, axis=1)).mean() + np.abs(np.diff(p, axis=0)).mean()) for p in pics]
    flat = [i + 1 for i, e in enumerate(edge) if e < 1.2]
    if flat:
        raise ExplainError(f"shot {flat} is almost empty")
    diff = [float(np.abs(a - b).mean()) for a, b in zip(pics, pics[1:])]
    if sum(d > 5 for d in diff) < len(diff) * .5:
        raise ExplainError("too many shots look the same")
    return {"shots": len(pics), "shot_change": round(float(np.mean(diff)), 1)}


QWEN_LONG = False      # turn on once a cloud test shows the acted voice finishes a long video in time
QWEN_VOICE = {"lab": "lab_narr_a", "tmrw": "tmrw_narr_a"}      # owner picked 2026-12-23: sample 30 (Mind Lab A, warm friendly woman) and sample 37 (Tomorrow A, curious optimistic man, take 2); Kokoro only if the acted voice fails


def _narrate(s: dict, brand: str, vd: Path) -> str:
    """Acted Qwen narrator when one is chosen and set up (every line re-heard and retried), else Kokoro. Never misses a video."""
    from . import story
    v, py = QWEN_VOICE.get(brand, ""), os.environ.get("QWEN_PY", "")
    if s.get("explain") == "long" and not QWEN_LONG:      # a 10-minute script is 120+ lines: too slow on the free CPU machines until measured
        v = ""
    lines = [story.spoken(l["text"]) for l in s["lines"]]
    if v and py and Path(py).exists() and (ROOT / "brand" / "voices" / f"{v}.wav").exists():
        try:
            (vd / "jobs.json").write_text(json.dumps([{"id": f"{i:02d}", "say": t, "voice": v} for i, t in enumerate(lines)]), encoding="utf-8")
            env = {k: x for k, x in os.environ.items() if not any(w in k for w in ("TOKEN", "GATEWAY", "SECRET"))}
            subprocess.run([py, str(ROOT / "worker" / "qwen_say.py"), str(vd)], env=env, check=True, timeout=7200)
            if all((vd / f"{i:02d}.wav").exists() for i in range(len(lines))):
                return "qwen:" + v
        except Exception as e:  # noqa: BLE001 - Kokoro takes over
            print(f"{brand}: acted voice failed, using Kokoro: {str(e)[-200:]}", flush=True)
    from .learning import voice as voice_reg
    kv = voice_reg.kokoro(brand, BRANDS[brand]["kokoro"]) if brand in voice_reg.DEFAULTS else BRANDS[brand]["kokoro"]      # the channel's fixed voice
    story.VOICES[f"{brand}_narrator"] = kv
    story._kokoro([{"id": f"{i:02d}", "say": t, "voice": f"{brand}_narrator"} for i, t in enumerate(lines)], vd)
    return f"kokoro:{kv[0]}"


def make(s: dict, brand: str, d: Path) -> dict:
    """Script -> d/final.mp4. Kokoro narration (fast enough for 10 minutes on the free cloud machines)."""
    from . import cine, story
    from .pipeline import HF, NPX
    long = s.get("explain") == "long"
    s["size"] = [1920, 1080] if long else [1080, 1920]
    s["fonts"], s["music"] = BRANDS[brand]["fonts"], BRANDS[brand]["music"]
    for l in s["lines"]:
        l.setdefault("who", "narr")
        l.setdefault("pause", .22)
    s["cine"] = cine.plan(s, brand)
    cine.remember(s, brand)
    vd = d / "voice"
    vd.mkdir(parents=True, exist_ok=True)
    engine = _narrate(s, brand, vd)
    timing = story.mix(s, brand, vd, d / "narration.wav")
    (d / "timing.json").write_text(json.dumps(timing, indent=1), encoding="utf-8")
    (d / "script.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(d / "project", ignore_errors=True)
    build(s, brand, timing, d / "narration.wav", d / "project")
    story._run([NPX, "--yes", HF, "check", "--json"], cwd=str(d / "project"), timeout=900)
    story._run([NPX, "--yes", HF, "render", "--fps", "30" if long else "60", "--output", str(d / "final.mp4")], cwd=str(d / "project"), timeout=7200)
    return {"voice_engine": engine, **looks_ok(d / "final.mp4", timing, s["size"])}

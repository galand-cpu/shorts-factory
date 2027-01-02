"""Acorn Lane Pals writer: one gentle 8-10 minute animal-friends story for ages 2-5 that teaches ONE real thing.

plan (free AI) -> each scene (free AI) -> strict code checks -> the kids' editor (7/10+ on every mark or no upload).
usage: python -m acorn.pipeline.write <out folder> [slot]
Uses the free AI chain (worker/ai.py: Gemini/Groq/OpenRouter free/n8n gateway). Never Claude, never paid.
"""
from __future__ import annotations

import json
import random
import re
import time
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from acorn.engine.props import COLOURS, ICONS, SHAPES  # noqa: E402

HISTORY = ROOT / "acorn" / "history.json"
CAST = ["Hazel", "Puddle", "Bramble", "Otis", "Granny Moss"]
WHO = CAST + ["Narrator", "All"]
SETS = ["lane", "pond", "meadow", "forest", "garden", "home"]
TIMES = ["morning", "day", "sunset", "night"]
WEATHER = ["clear", "rain", "snow", "leaves", "wind"]
SEASONS = ["spring", "summer", "autumn", "winter"]
MOODS = ["happy", "playful", "calm", "curious", "sad", "adventure", "sleepy"]
EMOTIONS = ["happy", "joy", "sad", "surprised", "worried", "thinking", "sleepy", "proud", "shy"]
ACTIONS = ["idle", "wave", "point", "cheer", "think", "walk", "jump", "dance", "shrug", "nod", "clap", "hug", "hide", "spin", "sleep", "enter", "exit"]
SHOWS = ["count", "color", "shape", "item", "pair"]
A_MIN = 7
BANNED = re.compile(r"\b(kill|dead|die[sd]?|blood|gun|knife|stupid|idiot|shut up|hate you|monster|ghost|scary|weapon|fight|punch|kick|hit him|hit her|bomb|devil|hell|damn)\b", re.I)
BANNED_WORDS = "kill, dead, die, blood, gun, knife, stupid, idiot, shut up, hate, monster, ghost, scary, weapon, fight, punch, kick, hit, bomb, devil, hell, damn"
PERSON = {
    "Hazel": "curious red squirrel with a curly tail and green leaf scarf; asks 'why?', loves collecting things, sometimes rushes",
    "Puddle": "giggly yellow duckling with a blue bow; loves splashing and jumping, says 'Quack-tastic!', the youngest",
    "Bramble": "shy little hedgehog in a red knitted hat; gentle, careful, a little worried, brave by the end",
    "Otis": "playful otter in a blue striped shirt; loves the pond, games and silly jokes, very helpful",
    "Granny Moss": "wise, slow, kind old tortoise with round glasses and a daisy on her mossy shell; explains the real fact simply",
}
# real, checked things to learn for ages 2-5 (fact = what the story must teach; show = a good teaching card)
LESSONS = [
    ("count-5", "counting to five", "Count objects one at a time, touching each one: one, two, three, four, five.", {"kind": "count", "n": 5}),
    ("count-10", "counting to ten", "Numbers go one to ten in order, and the last number we say tells how many there are.", {"kind": "count", "n": 10}),
    ("count-3", "counting to three", "One, two, three: three things is one more than two.", {"kind": "count", "n": 3}),
    ("colours-rainbow", "the colours of the rainbow", "A rainbow appears when sunlight shines through raindrops; its colours are red, orange, yellow, green, blue and purple.", {"kind": "color"}),
    ("colour-mix", "mixing colours", "Mixing yellow and blue paint makes green; red and yellow make orange; red and blue make purple.", {"kind": "color"}),
    ("shapes-basic", "circles, squares and triangles", "A circle is round with no corners, a square has four equal sides and four corners, a triangle has three sides and three corners.", {"kind": "shape"}),
    ("big-small", "big and small", "Big and small are opposites: we compare two things to see which is bigger.", {"kind": "pair"}),
    ("opposites-updown", "up and down, in and out", "Opposites are pairs of words that mean the other way round, like up and down or in and out.", {"kind": "pair"}),
    ("squirrel-store", "how squirrels get ready for winter", "Many squirrels bury nuts and acorns in autumn and dig them up to eat in winter; forgotten acorns can grow into oak trees.", {"kind": "item", "item": "acorn"}),
    ("hedgehog-sleep", "why hedgehogs sleep all winter", "In cold places hedgehogs hibernate: they sleep through the winter in a cosy nest of leaves because food is hard to find.", {"kind": "item", "item": "leaf"}),
    ("duck-feathers", "why ducks stay dry", "Ducks spread a special oil on their feathers so water rolls off and they stay warm and dry.", {"kind": "item", "item": "raindrop"}),
    ("otter-hands", "how sea otters sleep", "Sea otters often hold paws while they sleep floating on the water so they don't drift apart.", {"kind": "item", "item": "heart"}),
    ("tortoise-shell", "a tortoise's shell", "A tortoise's shell is part of its body and grows with it; it cannot take it off, and some tortoises live over 100 years.", {"kind": "item", "item": "shell"}),
    ("seed-grow", "how a seed grows", "A seed needs soil, water and sunlight to sprout roots and a little shoot, and slowly it grows into a plant.", {"kind": "item", "item": "flower"}),
    ("caterpillar", "caterpillar to butterfly", "A caterpillar eats leaves, makes a chrysalis, and comes out as a butterfly.", {"kind": "item", "item": "butterfly"}),
    ("bees-flowers", "bees and flowers", "Bees visit flowers to drink nectar and carry pollen from flower to flower, which helps plants make fruit and seeds.", {"kind": "item", "item": "bee"}),
    ("rain-puddles", "where rain comes from", "Clouds are made of tiny water drops; when the drops get big and heavy they fall as rain.", {"kind": "item", "item": "cloud"}),
    ("snow", "what snow is", "When it is very cold, water in clouds freezes into tiny ice crystals that fall as snowflakes.", {"kind": "item", "item": "snowflake"}),
    ("seasons", "the four seasons", "The four seasons are spring, summer, autumn and winter, and they come round again every year.", {"kind": "item", "item": "leaf"}),
    ("day-night", "day and night", "The Earth slowly spins; when our side faces the sun it is day, and when it faces away it is night.", {"kind": "pair", "a": "sun", "b": "moon"}),
    ("five-senses", "our five senses", "We see with our eyes, hear with our ears, smell with our nose, taste with our tongue and touch with our skin.", {"kind": "count", "n": 5}),
    ("feeling-sad", "it's okay to feel sad", "Everyone feels sad sometimes; telling someone how we feel and getting a hug can help us feel better.", {"kind": "item", "item": "heart"}),
    ("feeling-angry", "calming down when we're cross", "When we feel cross, taking slow deep breaths and counting to five helps our body calm down.", {"kind": "count", "n": 5}),
    ("feeling-scared", "feeling brave", "Feeling scared is normal; being brave means trying even when we feel a little scared, and friends can help.", {"kind": "item", "item": "star"}),
    ("sharing", "sharing and taking turns", "Taking turns means one friend has a go, then the next friend has a go, so everybody gets to play.", {"kind": "count", "n": 3}),
    ("sorry", "saying sorry", "When we hurt someone by accident, saying sorry and helping fix it shows we care.", {"kind": "item", "item": "heart"}),
    ("wash-hands", "washing our hands", "Washing hands with soap and water, scrubbing for about twenty seconds, washes germs away.", {"kind": "item", "item": "raindrop"}),
    ("teeth", "brushing our teeth", "Brushing teeth two times a day, in the morning and before bed, keeps them clean and strong.", {"kind": "count", "n": 2}),
    ("sleep", "why we need sleep", "Sleep helps our bodies grow and rest, so little ones need lots of sleep every night.", {"kind": "item", "item": "moon"}),
    ("fruit-veg", "eating fruit and vegetables", "Fruit and vegetables come in many colours and help our bodies grow strong and healthy.", {"kind": "color"}),
    ("helping", "helping each other", "When a friend needs help, we can ask 'can I help?' and work together.", {"kind": "item", "item": "heart"}),
    ("listen", "being a good listener", "Good listeners look at the person talking, wait for their turn, and then answer.", {"kind": "item", "item": "star"}),
    ("patterns", "patterns", "A pattern repeats, like red, blue, red, blue; we can guess what comes next.", {"kind": "color"}),
    ("float-sink", "floating and sinking", "Light things like leaves and corks float on water, while heavy things like stones sink.", {"kind": "pair", "a": "leaf", "b": "ball"}),
    ("shadows", "shadows", "A shadow appears when something blocks the light; shadows are longer in the morning and evening.", {"kind": "item", "item": "sun"}),
    ("eggs", "animals that hatch from eggs", "Birds like ducks, and reptiles like tortoises, hatch from eggs.", {"kind": "item", "item": "egg"}),
]


def history() -> list:
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def pick(slot: int = 1, seed=None) -> dict:
    rnd = random.Random(seed if seed is not None else f"{date.today()}-{slot}")
    old = history()
    recent = {h.get("lesson") for h in old[-24:]}
    pool = [l for l in LESSONS if l[0] not in recent] or LESSONS
    lid, name, fact, show = rnd.choice(pool)
    lead_recent = [h.get("lead") for h in old[-3:]]
    lead = rnd.choice([c for c in CAST if c not in lead_recent] or CAST)
    set_recent = [h.get("place") for h in old[-3:]]
    place = rnd.choice([s for s in SETS if s not in set_recent and s != "home"] or SETS)
    season = rnd.choice(SEASONS)
    return {"lesson": lid, "lesson_name": name, "fact": fact, "show": show, "lead": lead, "place": place, "season": season,
            "recent_titles": [h.get("title") for h in old[-30:]]}


def ask(prompt: str, schema: dict, temp: float = 0.9) -> dict:
    from worker import ai
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": temp, "responseSchema": schema}}
    for wait in (0, 90, 120, 180, 240):          # the free AI is often busy for a minute or two: wait, never give up at once
        if wait:
            print(f"free AI busy; waiting {wait}s", flush=True); time.sleep(wait)
        try:
            d = ai.story(body, timeout=1000, log=lambda *a: print(*a, flush=True))      # 600 s let a stuck gateway use it all, so Groq/OpenRouter never got a turn (2026-12-30)
            break
        except ai.Exhausted:      # every free AI is out for a long while: waiting cannot help, the reserve takes over
            raise
        except Exception as e:  # noqa: BLE001
            err = e
    else:
        raise err
    t = d.get("text") or ""
    t = t[t.find("{"): t.rfind("}") + 1]
    return json.loads(t)


STR, NUM = {"type": "STRING"}, {"type": "NUMBER"}
PLAN = {"type": "OBJECT", "required": ["title", "logline", "problem", "solution", "scenes"], "properties": {
    "title": STR, "logline": STR, "problem": STR, "solution": STR,
    "scenes": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["set", "time", "weather", "mood", "cast", "what"], "properties": {
        "set": {"type": "STRING", "enum": SETS}, "time": {"type": "STRING", "enum": TIMES}, "weather": {"type": "STRING", "enum": WEATHER},
        "mood": {"type": "STRING", "enum": MOODS}, "cast": {"type": "ARRAY", "items": {"type": "STRING", "enum": CAST}}, "what": STR}}}}}
SHOW = {"type": "OBJECT", "properties": {"kind": {"type": "STRING", "enum": SHOWS}, "item": {"type": "STRING", "enum": ICONS},
                                         "n": NUM, "color": {"type": "STRING", "enum": list(COLOURS)}, "shape": {"type": "STRING", "enum": SHAPES},
                                         "text": STR, "a": {"type": "STRING", "enum": ICONS}, "b": {"type": "STRING", "enum": ICONS},
                                         "sa": NUM, "sb": NUM, "word_a": STR, "word_b": STR}}
SCENE = {"type": "OBJECT", "required": ["lines"], "properties": {"lines": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["who", "text"], "properties": {
    "who": {"type": "STRING", "enum": WHO}, "text": STR, "emotion": {"type": "STRING", "enum": EMOTIONS},
    "action": {"type": "STRING", "enum": ACTIONS}, "show": SHOW}}}}}
EDIT = {"type": "OBJECT", "required": ["story", "fun", "kids", "learn", "characters", "fix"], "properties": {
    "story": NUM, "fun": NUM, "kids": NUM, "learn": NUM, "characters": NUM, "wrong": STR, "fix": STR}}


def bible() -> str:
    return "\n".join(f"- {k}: {v}" for k, v in PERSON.items())


def plan_prompt(p: dict, note: str = "") -> str:
    return f"""You write "Acorn Lane Pals", an original gentle 2D cartoon for children aged 2 to 5 (like the best preschool shows, but never copying any).
The friends:
{bible()}

Plan ONE new episode, 8 to 10 minutes long, that teaches this real thing and nothing false: {p['lesson_name']} - {p['fact']}
{p['lead']} leads the story. Start in or near the {p['place']}. Season: {p['season']}.
A simple story a 3-year-old can follow: a small everyday problem, the friends try, Granny Moss (or a friend) explains the real fact, they solve it together,
everyone feels proud. Gentle, warm, funny; no danger, no meanness, no scary moments. The lesson is said clearly and repeated 3+ times in different ways.
Use exactly 6 scenes in different places or times (sets: {', '.join(SETS)}). 2 to 4 friends per scene. Each "what" = 2-3 sentences of what happens.
Title: short, fun, for parents' search (max 6 words). It must be different from these earlier episodes: {'; '.join(t for t in p['recent_titles'] if t) or 'none yet'}.
{_learned()}{note}"""


def _learned() -> str:
    """The channel's learned production profile + the niche's top-video formats (worker/learning, daily)."""
    try:
        sys.path.insert(0, str(ROOT))
        from worker.learning import profile
        from worker.trends import breakouts
        from worker.learning import reference
        return breakouts.text("acorn") + reference.text("acorn") + profile.text("acorn")
    except Exception:  # noqa: BLE001
        return ""


def scene_prompt(p: dict, plan: dict, i: int, done: list) -> str:
    sc = plan["scenes"][i]
    prev = "\n".join(f"{l['who']}: {l['text']}" for s in done for l in s["lines"][-4:]) if done else "(this is the first scene)"
    return f"""Write scene {i + 1} of {len(plan['scenes'])} of the Acorn Lane Pals episode "{plan['title']}" for children aged 2-5.
The friends:
{bible()}
Episode: {plan['logline']} Problem: {plan['problem']} Solution: {plan['solution']}
The real thing it teaches (never say anything untrue): {p['lesson_name']} - {p['fact']}
This scene: {sc['what']} (place {sc['set']}, {sc['time']}, weather {sc['weather']}). Friends here: {', '.join(sc['cast'])}.
End of the previous scene:
{prev}

Write 24 to 30 lines (the episode must last 8-10 minutes, so take time: little moments, viewer questions, small jokes). Rules:
- Each line max 16 words, simple words a toddler knows, warm and playful. Friends talk to each other AND sometimes to the viewer ("Can you count with me?", "What colour is it?") and then wait a beat.
- "who" is a friend in this scene, "Narrator" (a warm storyteller, use sparingly) or "All" (everyone together, for cheers like "Hooray!").
- Give every line an emotion and an action that fit it (enter for a friend arriving, exit for leaving, jump, dance, wave, clap, point, think, hug...).
- NEVER use these words, not even to say something is NOT one ("not a monster", "not scary"): {BANNED_WORDS}. Gentle surprises only: "Oh! What is that?", "It is just a shadow!"
- A "color" card's "item" is the very thing the line talks about (green leaf -> item "leaf", color "green"); a "count" card counts exactly what the line counts.
- Cards must show what that line says AND belong to today's lesson (never a random apple). Pictures that exist: {', '.join(ICONS)}. If none fits, use kind "item" with only a short "text" word.
- At least 2 lines in this scene have a "show" teaching card that matches what is said: count (item + n, the line counts out loud), color (color + item), shape (shape), item (item + short text), pair (a, b, sa/sb sizes, word_a/word_b).
- Funny moments: gentle silly mix-ups, a giggle, a running joke; never mean. No songs or rhymes to sing.
- Keep each friend's personality."""


def edit_prompt(s: dict, p: dict) -> str:
    script = "\n".join(f"{l['who']}: {l['text']}" + (f"   [card: {json.dumps(l['show'])}]" if l.get("show") else "") for sc in s["scenes"] for l in sc["lines"])
    return f"""You are a strict editor for a top preschool channel (ages 2-5). Read this episode "{s['title']}".
It must teach: {p['lesson_name']} - {p['fact']}
{script}

Score 1-10 (8 = as good as the best preschool shows): story (simple, clear problem and happy solution a 3-year-old follows),
fun (giggles, warmth, viewer moments), kids (right for ages 2-5: simple words, gentle, nothing scary or mean, safe behaviour shown),
learn (teaches the fact clearly, correctly and repeats it; cards match the words), characters (each friend acts like themselves).
"wrong" = any statement that is factually false for the lesson, or unsafe for children; empty if none. "fix" = the 2 most useful changes, max 40 words."""


def check(s: dict) -> str:
    """Code checks the AI cannot talk its way past. Returns problems, empty if fine."""
    probs = []
    lines = [l for sc in s["scenes"] for l in sc["lines"]]
    words = sum(len(l["text"].split()) for l in lines)
    if len(lines) < 110:
        probs.append(f"only {len(lines)} lines; a 7-10 minute episode needs 120-180 (22-30 per scene)")
    if words < 850:
        probs.append(f"only {words} words; needs 900-1400")
    shows = [l for l in lines if l.get("show")]
    if len(shows) < 8:
        probs.append(f"only {len(shows)} teaching cards; needs 8+")
    for l in lines:
        if len(l["text"].split()) > 22:
            probs.append(f"line too long: {l['text'][:60]}")
        if BANNED.search(l["text"]):
            probs.append(f"remove the word '{BANNED.search(l['text']).group(0)}' (not for little ones): {l['text'][:60]}")
    for sc in s["scenes"]:
        for l in sc["lines"]:
            if l["who"] in CAST and l["who"] not in sc["cast"]:
                sc["cast"].append(l["who"])
        if len(sc["cast"]) > 5:
            sc["cast"] = sc["cast"][:5]
    return "; ".join(probs[:6])


def fix_show(show):
    if not isinstance(show, dict) or show.get("kind") not in SHOWS:
        return None
    k = show["kind"]
    out = {"kind": k}
    if k == "item" and show.get("item") not in ICONS:          # no picture for it: use the word itself if it names one, else word only
        w = str(show.get("text") or "").strip().lower().rstrip("s")
        show = {**show, "item": w if w in ICONS else None}
        if not show["item"] and not show.get("text"):
            return None
    if k == "pair" and not (show.get("a") in ICONS and show.get("b") in ICONS):
        return None
    for key in ("item", "a", "b"):
        if show.get(key) in ICONS:
            out[key] = show[key]
    if k == "count":
        out["n"] = max(1, min(10, int(show.get("n") or 3))); out.setdefault("item", "acorn")
    if k == "color":
        out["color"] = show.get("color") if show.get("color") in COLOURS else "red"; out.setdefault("item", "circle")   # never a random apple
    if k == "shape":
        out["shape"] = show.get("shape") if show.get("shape") in SHAPES else "circle"
    if k == "pair":
        out["sa"] = max(0.4, min(1.4, float(show.get("sa") or 1))); out["sb"] = max(0.4, min(1.4, float(show.get("sb") or 1)))
        for w in ("word_a", "word_b"):
            if show.get(w):
                out[w] = str(show[w])[:12]
    if k == "item" and show.get("text"):
        out["text"] = str(show["text"])[:12]
    return out


def write(slot: int = 1, tries: int = 4, seed=None) -> dict:
    p = pick(slot, seed)
    print("lesson:", p["lesson"], "| lead:", p["lead"], "| place:", p["place"], flush=True)
    note, best = "", None
    for attempt in range(tries):
        plan = ask(plan_prompt(p, note), PLAN)
        plan["scenes"] = plan["scenes"][:6]
        done = []
        for i in range(len(plan["scenes"])):
            part = ask(scene_prompt(p, plan, i, done), SCENE, 0.85)
            ls = [{**l, "show": fix_show(l.get("show"))} for l in part.get("lines", []) if l.get("text")]
            sc = dict(plan["scenes"][i]); sc["season"] = p["season"]; sc["lines"] = ls
            if sc["set"] == "home" and sc["weather"] != "clear":
                sc["weather"] = "clear"
            done.append(sc)
        s = {"title": plan["title"].strip()[:60], "logline": plan["logline"], "lesson": p["lesson"], "lesson_name": p["lesson_name"],
             "fact": p["fact"], "lead": p["lead"], "place": p["place"], "scenes": done}
        probs = check(s)
        if probs:
            print("checks:", probs, flush=True); note = "The last draft failed these checks, avoid them: " + probs; continue
        ed = ask(edit_prompt(s, p), EDIT, 0.2)
        marks = {k: float(ed.get(k, 0)) for k in ("story", "fun", "kids", "learn", "characters")}
        s["editor"] = {**marks, "wrong": ed.get("wrong", ""), "fix": ed.get("fix", "")}
        print("editor:", marks, "| wrong:", ed.get("wrong", ""), "| fix:", ed.get("fix", ""), flush=True)
        ok = min(marks.values()) >= A_MIN and not (ed.get("wrong") or "").strip()
        if ok:
            return s
        if best is None or sum(marks.values()) > sum(best["editor"][k] for k in marks):
            best = s
        note = "The editor asked for: " + (ed.get("fix") or "") + (" It also flagged as wrong: " + ed["wrong"] if ed.get("wrong") else "")
    raise SystemExit(f"no script reached {A_MIN}/10 on every mark after {tries} tries (best {best and best['editor']}); nothing is posted")


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    slot = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    try:
        s = write(slot)
    except (Exception, SystemExit) as e:  # noqa: BLE001 - no new script reached 7/10: an approved reserve script, or fail as before
        from worker import reserve
        s = reserve.take("acorn")
        if s is None:
            print(f"no new script and the reserve is empty: {str(e)[:300]}", flush=True)
            raise
        s.pop("reserve", None)
    (out / "script.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", s["title"], sum(len(x["lines"]) for x in s["scenes"]), "lines")

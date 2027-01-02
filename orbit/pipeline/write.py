"""Little Orbit episode writer + A+ editor (free Gemini through the cloud n8n "story" gateway, like the other channels).

Every episode: a new place, a new guest, a new problem, a new true idea for ages 3-10, and a different leader (whole-crew,
solo and duo missions). A separate strict editor scores it; below 7/10 on any mark it is repaired from the best draft.

usage (CI):  python -m orbit.pipeline.write <episode folder>
needs GATEWAY_URL + GATEWAY_TOKEN (from the WORKER_ENV secret)."""
import json
import os
import random
import difflib
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from orbit.pipeline.common import ACTS, CHORUS, CORE, CREW, EMOS, GUEST_KINDS, KINDS, SETS, key, voices_of

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / 'orbit' / 'history.json'
A_MIN, A_SUM = 7, 35          # the owner's A+ bar: 7/10 or better on every one of the 5 marks

# Ideas a 3-10 year old can SEE, each with a place where it fits. The writer picks the one used longest ago.
IDEAS = [
    ('Why shells are homes for sea animals', 'beach'), ('How bees help flowers grow', 'garden'), ('Why snow is cold and melts', 'snow'),
    ('How cactus plants keep water', 'desert'), ('Why owls can see at night', 'forest'), ('Why there is no air on the Moon', 'moon'),
    ('How rainbows get their colours', 'garden'), ('Why the sea has waves', 'beach'), ('How seeds grow into plants', 'meadow'),
    ('Why leaves change colour in autumn', 'forest'), ('How fish breathe under water', 'ocean'), ('Why we have day and night', 'meadow'),
    ('How echoes bounce back', 'desert'), ('Why the Moon has craters', 'moon'), ('How magnets pull metal', 'candy'),
    ('Why penguins huddle together', 'snow'), ('How shadows are made', 'desert'), ('Why stars twinkle', 'meadow'),
    ('How coral reefs are made by tiny animals', 'ocean'), ('Why sharing makes friends happy', 'garden'), ('How caterpillars become butterflies', 'garden'),
    ('Why ice floats', 'snow'), ('How the wind moves things', 'beach'), ('Why sugar is a sometimes food', 'candy'),
    ('How octopuses change colour', 'ocean'), ('Why trees are important homes', 'forest'), ('How sound travels', 'candy'),
    ('Why astronauts float in space', 'moon'), ('How mixing colours makes new colours', 'candy'), ('Why saying sorry helps', 'meadow'),
    ('How snowflakes have six sides', 'snow'), ('How camels walk on sand', 'desert'), ('Why we need to drink water', 'desert'),
    ('How turtles carry their shell', 'beach'), ('Why fireflies glow', 'meadow'), ('How mushrooms grow in the forest', 'forest'),
]
LEADS = [['zoomi'], ['kiko', 'pip'], ['tumble'], ['bolt'], ['pip'], ['kiko'], ['zoomi', 'tumble'], ['bolt', 'pip'], ['hoot', 'dot'], ['tumble', 'kiko'], ['dot', 'zoomi']]
BIBLE = """THE CREW (never change them):
- Captain Zoomi: brave 7-year-old girl, the leader, orange suit. Catchphrase "Orbit Crew, let's launch!"
- Kiko: curious 8-year-old boy inventor, yellow, goggles. "Let me build it!"
- Tumble: big gentle goofy purple bear, slow and kind, loves snacks. "Tumble's got it!" RUNNING GAG exactly 2 times per episode, and the two falls must be DIFFERENT and caused by the place (slips on ice, bounces off a giant mushroom, sinks in soft sand, a wave splashes him...): he falls on his back, laughs "I'm okay!" and the crew giggles.
- Pip: tiny squeaky giggly green alien. "Pip-pip hooray!"
- Bolt: small cheerful teal robot with a screen, scans things. "Beep boop! Scanning... found it!" He runs the viewer games.
- Professor Hoot: wise British owl with glasses, lives at Orbit Station, gives the Orbit Fact. "Hoo-hoo! Here's an Orbit Fact!"
- Dot: sweet 5-year-old firefly girl, easily amazed, glows.
- Narrator (who "narr"): warm storyteller, a few short lines only.
- who "crew" = everyone in the scene says it together.
Orbit Station is their home in space; the Star Hopper is their rocket.
CATCHPHRASES: each one at most ONCE per episode (Zoomi's at the launch). Never repeat the same phrase or plan-talk; every line should move the story or get a laugh."""
FORMAT = """EPISODE SHAPE (6-10 minutes, kids watch to the end). Write the scenes in this order:
1. kind "talk", set "station": Hoot (or the lead) gets a call for help on the big screen; catchphrases; a Tumble gag. 6-10 lines. Give "screen2" = the place's name (max 14 letters).
2. kind "launch": 3-5 lines, line 1 is the countdown "Three, two, one, blast off!" (or similar), then the crew cheering in the bumpy ride, then Bolt says they are arriving.
3. kind "fly": 1-2 narrator lines about the journey.
4. kind "talk" at the mission place (set = the place), "landing": true, the guest in "enter": meet the guest and the problem. 10-16 lines.
5. kind "talk" at the place: the first try goes wrong (funny, never scary), Tumble falls, the crew thinks. 8-14 lines.
6. kind "game" at the place: the crew needs the viewer's help for the MISSION: Bolt asks the viewer 3 questions that are part of solving the problem and about the episode's idea (e.g. "How many shells does Shelly need?" with count:4, "Which shape is a snowflake's middle?" with shape:..., "What colour glows in the dark cave?" with color:...). His screen can only show shapes, a number of dots, colours, a letter, a number or a Moon shape: pick the ones that fit the idea. Each is answered by the crew after the pause. 7-10 lines.
7. kind "talk" at the place: the crew solves the problem with each member's skill; the guest is happy; show the idea so kids can SEE it. 10-16 lines.
8. kind "song" at the place: 1 lead-in line, then 4 sing-along lines (sing: true, who "crew", max 7 words each, rhyming, on the theme of the episode).
9. kind "fact": Hoot gives ONE true, simple fact about the idea in 2-3 lines; "facts" = 1-2 short on-screen versions (max 34 letters each).
10. kind "home": 3-4 lines: narrator says they fly home, the crew remembers the best part.
11. kind "finale" at set "station": 4-6 lines, ends with who "crew": "See you next orbit!"
"""
RULES = """WRITING RULES:
- Ages 3-10: short lines (max 16 words, most 5-10), simple words, said out loud once and understood. Lots of feeling, jokes and sound words (whoosh! boing!).
- Something happens every few lines: a joke, a surprise, a try that fails, a discovery, a question to the viewer ("Can you see it?").
- Kind and safe: no scary danger, no villains who hurt, no unsafe things to copy (no climbing high, no eating unknown things, no fire). No "subscribe" or "like" requests, no brands, no real people.
- The idea must be TRUE and shown simply. Never invent science.
- Original: never copy another show's names, characters, songs or catchphrases.
- Each line: "who", "text", "how" (how the voice actor says it: feeling + speed, max 10 words), optional "emo" (up, happy, curious, think, worry, sad, surprised), optional "act" (jump, cheer, wave, point, fall, plop, wobble, spin, hug, think, shrug, present, laugh, sneak), optional "cam" (close, two, wide).
- Tumble's falls use act "fall" on his line (e.g. "Whoa, whoa, whoaaa!") and the next line is "I'm okay!" or the crew laughing (act "laugh").
- Game scene: a question line by Bolt has "ask": true, "pic" = what his screen shows ("shape:circle|square|triangle|star|heart|rectangle|diamond|oval", "count:1-10", "color:red|blue|yellow|green|orange|purple|pink|white|black|brown|gray", "letter:A-Z", "number:0-9", "moon:full|half|crescent") and "question" (max 22 letters, e.g. "What shape is this?"); the NEXT line is who "crew" with "answer" = the answer in capitals (max 12 letters) and text saying it.
- The guest: invent a new friendly character (name one simple word, not a real or famous character), "kind" one of bug, bear, owl, alien, robot, a "color" (hex) that stands out clearly against the place (never white on snow, never sand-coloured on a beach), a "voice" (age, sound, personality, max 25 words, an invented voice, never a real person) and say what it is ("about").
"""

STR, BOOL = {"type": "STRING"}, {"type": "BOOLEAN"}
LINE = {"type": "OBJECT", "required": ["who", "text", "how"], "properties": {
    "who": STR, "text": STR, "how": STR, "emo": STR, "act": STR, "cam": STR, "ask": BOOL, "pic": STR, "question": STR, "answer": STR, "sing": BOOL}}
SCENE = {"type": "OBJECT", "required": ["n", "lines"], "properties": {"n": {"type": "INTEGER"}, "enter": {"type": "ARRAY", "items": STR}, "landing": BOOL,
    "screen2": STR, "facts": {"type": "ARRAY", "items": STR}, "lines": {"type": "ARRAY", "items": LINE}}}
BATCH = {"type": "OBJECT", "required": ["scenes"], "properties": {"scenes": {"type": "ARRAY", "items": SCENE}}}
PLAN = {"type": "OBJECT", "required": ["title", "logline", "place", "guest", "fact", "gag", "scenes"], "properties": {
    "title": STR, "logline": STR, "place": STR, "fact": STR, "gag": STR,
    "guest": {"type": "OBJECT", "required": ["name", "kind", "color", "voice", "about"], "properties": {"name": STR, "kind": STR, "color": STR, "voice": STR, "about": STR}},
    "scenes": {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["kind", "set", "cast", "what"], "properties": {"kind": STR, "set": STR, "cast": {"type": "ARRAY", "items": STR}, "what": STR}}}}}
BATCHES = [(0, 3), (3, 5), (5, 7), (7, 11)]
TARGET = {(0, 3): (17, 160), (3, 5): (28, 290), (5, 7): (24, 230), (7, 11): (17, 150)}      # lines, words per batch -> ~86 lines, ~830 words      # scenes written per call, so every reply stays small


class Bad(Exception):
    pass


def gateway(body: dict, timeout: int = 960) -> str:
    """The free AI chain (worker/ai.py: Gemini direct, Groq, the n8n gateway); if every one is busy, wait and ask again."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from worker import ai
    waits = (90, 180, 300)
    for i in range(len(waits) + 1):
        try:
            d = ai.story(body, timeout=timeout, log=lambda *a: print(*a, flush=True))
            print("  draft by", d.get("via"), flush=True)
            return d["text"]
        except ai.Exhausted:      # every free AI is out for a long while: waiting cannot help, the reserve takes over
            raise
        except ai.Failed as e:
            if i == len(waits):
                raise
            print(f"  every free AI busy ({str(e)[:120]}), retrying in {waits[i]} s", flush=True)
            time.sleep(waits[i])


def history() -> list:
    return json.loads(HISTORY.read_text(encoding='utf-8')) if HISTORY.exists() else []


def pick(seed=None) -> dict:
    """The idea and the leaders used longest ago, so every episode is different."""
    h, r = history(), random.Random(seed)
    used = [e.get('idea') for e in h]
    age = lambda x: max((i for i, u in enumerate(used) if u == x), default=-1 - r.random())
    idea, place = min(IDEAS, key=lambda t: age(t[0]))
    led = [tuple(e.get('lead') or []) for e in h]
    lead = min(LEADS, key=lambda L: max((i for i, u in enumerate(led) if u == tuple(L)), default=-1 - r.random()))
    return {'idea': idea, 'place': place, 'lead': lead, 'recent': [f"{e['title']} ({e['place']}, guest {e['guest']}, lead {'+'.join(e['lead'])})" for e in h[-12:]]}


def brief(p: dict) -> str:
    lead = ' and '.join(x.title() for x in p['lead'])
    solo = "the WHOLE crew goes, but " if p['lead'] == ['zoomi'] else "a SPECIAL mission: "
    return f"""LITTLE ORBIT, an original 3D cartoon for kids aged 3-10 (Made for Kids YouTube channel).

{BIBLE}

THIS EPISODE: {solo}{lead} lead{'s' if len(p['lead']) == 1 else ''} the mission (they get the most lines and solve the problem; others come along and help).
The idea kids learn: {p['idea']}. Place: set "{p['place']}".
Recent episodes (do something clearly DIFFERENT: new problem, new guest, new jokes): {'; '.join(p['recent']) or 'none yet'}

{FORMAT}
{RULES}"""


def _working() -> str:
    """What is doing well for the kids pages Little Orbit learns from (format only), from the daily research."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from worker.trends import learn
        out = learn.lessons_text("orbit")
    except Exception:  # noqa: BLE001
        out = ""
    try:      # the channel's learned production profile + the niche's top-video formats (worker/learning, daily)
        from worker.learning import profile
        from worker.trends import breakouts
        from worker.learning import reference
        out += breakouts.text("orbit") + reference.text("orbit") + profile.text("orbit")
    except Exception:  # noqa: BLE001
        pass
    return out


def plan_prompt(p: dict, note: str = "") -> str:
    return brief(p) + _working() + f"""
STEP 1 OF 2: PLAN the episode. Return the title (short, fun, for kids), a one-line logline, "place" = {p['place']}, the TRUE fact (one simple sentence), the gag (the episode's own visual joke besides Tumble's falls), the guest, and exactly 11 "scenes" in the order of the EPISODE SHAPE: each with "kind" (talk, launch, fly, game, song, fact, home, finale), "set" ({', '.join(SETS)} or station; launch/fly/fact/home use "space"), "cast" (lower-case names in the scene, max 7) and "what" (2-3 sentences: what happens, the jokes, how it moves the story).
For the "game" scene, "what" must list Bolt's 3 questions, the screen picture for each (shape, dots, colour, letter, number or Moon) and how each answer moves the MISSION forward; every question comes from the TRUE fact or the mission's place, never a random shape or colour quiz (the editor marks down off-topic games every time).
The TRUE fact must be exactly right as a scientist would say it in simple words: no comparison that is false when taken literally (water is not oxygen, gills are not straws), no "always/never" unless it really is always.{note}
Return JSON only."""


def batch_prompt(p: dict, plan: dict, a: int, b: int, done: list, note: str = "") -> str:
    plan_txt = "\n".join(f"Scene {i + 1} [{sc['kind']}, {sc['set']}, cast {', '.join(sc['cast'])}]: {sc['what']}" for i, sc in enumerate(plan['scenes']))
    so_far = "\n".join(f"Scene {i + 1}:\n" + "\n".join(f"  {l['who']}: {l['text']}" for l in sc['lines']) for i, sc in enumerate(done)) or "(nothing yet)"
    return brief(p) + f"""
STEP 2 OF 2: WRITE THE LINES. The plan:
TITLE: {plan['title']} - {plan['logline']}
GUEST: {plan['guest']['name']} ({plan['guest']['kind']}): {plan['guest']['about']}
FACT: {plan['fact']}   GAG: {plan['gag']}
{plan_txt}

WRITTEN SO FAR:
{so_far}

Now write ONLY scenes {a + 1} to {b} ("n" = the scene number), following the plan and continuing naturally from what is written. LENGTH FOR THESE SCENES: at least {TARGET[(a, b)][0]} lines and about {TARGET[(a, b)][1]} words in total (most lines 8-14 words, a few short shouts). Count them before you answer: too short means the episode is under 6 minutes and is thrown away.{note}
Return JSON only."""


def draft(p: dict, plan: dict | None, notes: str = "", old: dict | None = None) -> tuple[dict, dict]:
    """One full draft: a plan (or the given one) and the scenes in small batches."""
    if plan is None:
        lessons = f"\n\nLESSONS FROM THE EDITOR ON EARLIER DRAFTS (avoid these problems in the new plan):\n{notes}" if notes else ""
        plan = json.loads(gateway({"contents": [{"parts": [{"text": plan_prompt(p, lessons)}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": PLAN, "temperature": .95, "maxOutputTokens": 8000}}))
        if len(plan.get('scenes') or []) != 11:
            raise Bad(f"the plan needs exactly 11 scenes, it has {len(plan.get('scenes') or [])}")
    done = []
    for a, b in BATCHES:
        note = ""
        if notes and old:
            prev = "\n".join(f"Scene {i + 1}:\n" + "\n".join(f"  {l['who']}: {l['text']}" for l in sc['lines']) for i, sc in enumerate(old['shots'][a:b]))
            note = f"\n\nTHE EDITOR'S NOTES ON THE LAST DRAFT (fix them, keep what works):\n{notes}\n\nTHE LAST DRAFT OF THESE SCENES:\n{prev}"
        got = json.loads(gateway({"contents": [{"parts": [{"text": batch_prompt(p, plan, a, b, done, note)}]}], "generationConfig": {"responseMimeType": "application/json", "responseSchema": BATCH, "temperature": .5 if notes and old else .9, "maxOutputTokens": 8000}}))
        scs = sorted(got.get('scenes') or [], key=lambda x: x.get('n', 0))
        if len(scs) < b - a:
            raise Bad(f"scenes {a + 1}-{b} came back incomplete ({len(scs)} of {b - a})")
        for i, sc in zip(range(a, b), scs[:b - a]):
            ps = plan['scenes'][i]
            done.append({**{k: sc[k] for k in ('enter', 'landing', 'screen2', 'facts') if k in sc}, "kind": str(ps['kind']).lower(), "set": str(ps['set']).lower(), "cast": ps['cast'], "lines": sc['lines']})
    s = {k: plan[k] for k in ('title', 'logline', 'place', 'fact', 'gag', 'guest')}
    s['shots'] = done
    return s, plan


ALIAS = {'narrator': 'narr', 'storyteller': 'narr', 'everyone': 'crew', 'all': 'crew', 'the crew': 'crew', 'orbit crew': 'crew', 'together': 'crew'}


def who_is(name: str, guest: str) -> str:
    """'Professor Hoot', 'Captain Zoomi', 'Narrator', 'Everyone', 'Sunny the Crab' -> the engine's names."""
    n = re.sub(r'[^a-z ]', '', str(name).lower()).strip()
    if n in ALIAS:
        return ALIAS[n]
    for w in n.split():
        if w in CREW or w == guest or w in ('narr', 'crew'):
            return w
        if w in ALIAS:
            return ALIAS[w]
    return n.replace(' ', '')


def _clean(s: dict, p: dict) -> dict:
    """Fill what the engine needs, fix small slips, and raise Bad for anything the director cannot film."""
    g = s['guest']; g['kind'] = g.get('kind', '').lower() if g.get('kind', '').lower() in GUEST_KINDS else 'bear'; s['place'] = s['place'] if s.get('place') in SETS else p['place']; g['name'] = re.sub(r'[^a-z]', '', g['name'].lower())[:10] or 'friend'
    if g['name'] in CREW + ['crew', 'narr']:
        raise Bad(f"the guest needs a new name, not {g['name']}")
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', g.get('color', '')):
        g['color'] = '#ff9f43'
    names = set(CREW) | {g['name']}
    shots = [{"id": "theme", "kind": "theme", "lines": [{"who": "crew", "text": "Little Orbit!", "how": "shouting together, super excited, big cheer", "emo": "up"}]}] + s['shots']
    need = {'launch': 1, 'fly': 1, 'game': 1, 'song': 1, 'fact': 1, 'home': 1, 'finale': 1}
    for k, n in need.items():
        if sum(x['kind'] == k for x in shots) < n:
            raise Bad(f"the episode needs a {k} scene")
    if sum(x['kind'] == 'talk' for x in shots) < 3:
        raise Bad("the episode needs at least 3 talk scenes (station, meeting the guest, solving it)")
    for i, sh in enumerate(shots):
        sh['id'] = sh.get('id') or f"s{i:02d}"
        k = sh['kind']
        if k not in KINDS + ['theme']:
            raise Bad(f"scene {i} has an unknown kind {k!r}")
        if k in ('talk', 'game', 'song', 'finale'):
            sh['set'] = sh.get('set') if sh.get('set') in SETS + ['station'] else ('station' if k == 'finale' else s['place'])
        cast = [w for w in (who_is(c, g['name']) for c in sh.get('cast') or []) if w in names]
        for l in sh['lines']:
            l['who'] = who_is(l['who'], g['name'])
            if l['who'] not in names | {'crew', 'narr'}:      # a typo ('narrarr', 'zoomy') is matched to the closest real speaker
                close = difflib.get_close_matches(l['who'], sorted(names | {'crew', 'narr', 'narrator'}), n=1, cutoff=0.75)
                l['who'] = ('narr' if close[0] == 'narrator' else close[0]) if close else l['who']
            if l['who'] not in names | {'crew', 'narr'}:
                raise Bad(f"unknown speaker {l['who']!r} in scene {i + 1}")
            if l['who'] in names and l['who'] not in cast:
                cast.append(l['who'])
            if len(l['text'].split()) > 18:
                raise Bad(f"line too long for little kids ({len(l['text'].split())} words): {l['text'][:60]}")
            for f, ok in (('emo', EMOS), ('act', ACTS), ('cam', ['close', 'two', 'wide'])):
                v = str(l.get(f) or '').lower().strip()
                if v in ok:
                    l[f] = v
                else:
                    l.pop(f, None)
        if k in ('launch', 'home'):
            cast = list(CORE)          # the whole crew always rides the Star Hopper
        if k in ('talk', 'game', 'song', 'finale') and sum(c in CHORUS for c in cast) < 2 and any(l['who'] == 'crew' for l in sh['lines']):
            cast += [c for c in CHORUS if c not in cast][:2]
        if k == 'game' and 'bolt' not in cast:
            cast.append('bolt')
        if k == 'fact':
            cast = ['hoot']
            sh['facts'] = [f[:40] for f in (sh.get('facts') or [s['fact']])][:2]
        if len(cast) > 8:      # keep everyone who speaks; drop silent extras
            talks = {l['who'] for l in sh['lines']}
            cast = [c for c in cast if c in talks] + [c for c in cast if c not in talks][:max(0, 8 - len(talks))]
        if len(cast) > 8:
            raise Bad(f"scene {i + 1} has {len(cast)} speaking characters; keep it to 8 or fewer so all are seen")
        sh['cast'] = cast
        sh['enter'] = [w for w in (who_is(e, g['name']) for e in sh.get('enter') or []) if w in cast]
        if k == 'launch' and len(sh['lines']) < 2:
            raise Bad("the launch needs a countdown line and a cheer line")
        if k == 'home' and len(sh['lines']) < 3:
            raise Bad("the trip home needs at least 3 lines")
        if k == 'game':
            asks = [j for j, l in enumerate(sh['lines']) if l.get('ask')]
            if len(asks) < 2:
                raise Bad("the game needs at least 2 questions for the viewer (ask: true)")
            for j in asks:
                l = sh['lines'][j]
                nxt = sh['lines'][j + 1] if j + 1 < len(sh['lines']) else None
                l['pic'] = fix_pic(l.get('pic'), (nxt or {}).get('answer'))      # a missing or odd screen picture is read from the crew's answer
                if not re.fullmatch(PIC_RE, l['pic']):
                    raise Bad(f"game question {l['text'][:40]!r} needs a valid pic, got {l.get('pic')!r}")
                if not nxt or not nxt.get('answer'):
                    raise Bad(f"the line after the question {l['text'][:40]!r} must be the crew's answer with an 'answer'")
                l['question'] = (l.get('question') or 'What is it?')[:24]
                nxt['answer'] = nxt['answer'].upper()[:14]
        if k == 'song' and sum(bool(l.get('sing')) for l in sh['lines']) < 3:
            raise Bad("the song needs at least 3 sing-along lines (sing: true)")
        if sh.get('screen2'):
            sh['screen2'] = sh['screen2'][:16]
    if shots[-1]['kind'] != 'finale' or 'next orbit' not in shots[-1]['lines'][-1]['text'].lower():
        raise Bad('the last line must be the crew saying "See you next orbit!"')
    words = sum(len(l['text'].split()) for sh in shots for l in sh['lines'])
    nl = sum(len(sh['lines']) for sh in shots)
    if nl < 65 or words < 560:
        raise Bad(f"too short for a 6-10 minute episode: {nl} lines, {words} words (need 75-95 lines, 700-950 words)")
    if nl > 120 or words > 1300:
        raise Bad(f"too long: {nl} lines, {words} words (need 75-95 lines, 700-950 words)")
    talk = {}
    for sh in shots:
        for l in sh['lines']:
            talk[l['who']] = talk.get(l['who'], 0) + 1
    for L in p['lead']:
        if talk.get(L, 0) < max(talk.get(c, 0) for c in CORE if c not in p['lead']):
            raise Bad(f"{L} leads this mission but has fewer lines than others ({talk})")
    if sum(l.get('act') == 'fall' for sh in shots for l in sh['lines'] if l['who'] == 'tumble') < 2:
        raise Bad("Tumble's running gag (act 'fall') must happen at least twice")
    return {"title": s['title'], "logline": s.get('logline', ''), "place": s['place'], "idea": p['idea'], "lead": p['lead'], "fact": s['fact'], "gag": s.get('gag', ''),
            "guests": [{"name": g['name'], "kind": g['kind'], "color": g['color'], "size": {"bear": .62, "owl": .7, "bug": .8, "alien": .75, "robot": .7}[g['kind']]}],
            "guest": g, "shots": shots}


def critic(ep: dict) -> tuple[str, dict]:
    script = "\n".join(f"[{sh['kind']}{' at ' + sh['set'] if sh.get('set') else ''}]\n" + "\n".join(f"  {l['who']}: {l['text']}" + (f"   (act: {l['act']})" if l.get('act') else '') + (f"   (screen shows {l['pic']})" if l.get('pic') else '') for l in sh['lines']) for sh in ep['shots'])
    score = {"type": "INTEGER"}
    r = json.loads(gateway({"contents": [{"parts": [{"text": f"""You are the strictest editor of a top kids' TV channel (ages 3-10). Judge this episode script of LITTLE ORBIT. Be strict: 5 is average, 8 is as good as the best kids' shows.

THE IDEA IT TEACHES: {ep['idea']}. THE FACT: {ep['fact']}
SCRIPT:
{script}

FORMAT LIMITS (do not mark down for these, they are the show's design): the viewer game's screen can only show shapes, a number of dots, colours, a letter, a number or a Moon shape, so judge whether the questions are part of the mission and fit the idea; Tumble's two falls are the show's signature gag, so judge whether they are fresh and different, not that they exist.

Score 1-10: story (a clear problem, tries, a satisfying fix, kids want to know what happens next), fun (real jokes, gags, surprises a child laughs at), kids (simple words, short lines, understood when heard once, kind and safe), learn (the true idea is shown so a child can SEE and remember it, the viewer games are easy and fun), characters (each crew member acts like themselves, the leaders drive the story, the guest is lovable).
"wrong" = statements a science teacher would call FALSE (not jokes or pretend play). "unsafe" = anything a child could copy and get hurt, or anything scary. Leave them empty when there is none.
"fix" = the three most useful changes, concrete, max 60 words."""}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": ["story", "fun", "kids", "learn", "characters", "wrong", "unsafe", "fix"],
            "properties": {"story": score, "fun": score, "kids": score, "learn": score, "characters": score, "wrong": {"type": "ARRAY", "items": STR}, "unsafe": {"type": "ARRAY", "items": STR}, "fix": STR}}}}))
    marks = {k: int(r[k]) for k in ("story", "fun", "kids", "learn", "characters")}
    ed = {**marks, "fix": str(r.get("fix", ""))[:400]}
    bad = [x for x in (r.get("wrong") or []) + (r.get("unsafe") or []) if str(x).strip()]
    if bad:
        return "not true or not safe: " + "; ".join(map(str, bad))[:400], ed
    if min(marks.values()) < A_MIN or sum(marks.values()) < A_SUM:
        return f"the editor says it is not A+ yet ({marks}): {ed['fix']}", ed
    return "", ed


PIC_RE = r'(shape:(circle|square|triangle|star|heart|rectangle|diamond|oval)|count:([1-9]|10)|color:(red|blue|yellow|green|orange|purple|pink|white|black|brown|gray)|letter:[A-Z]|number:[0-9]|moon:(full|half|crescent))'
NUM_WORDS = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5, "SIX": 6, "SEVEN": 7, "EIGHT": 8, "NINE": 9, "TEN": 10}


def fix_pic(pic, answer) -> str:
    """Bolt's screen picture. Kept when valid (spelling tidied: 'Colour:Red' -> 'color:red'); otherwise read from the
    crew's answer ("RED" -> color:red, "STAR" -> shape:star, "4"/"FOUR" -> count:4, "B" -> letter:B, "HALF MOON" ->
    moon:half). Returns '' when neither gives a picture, so the draft is still refused."""
    p = str(pic or "").strip().replace(" ", "")
    kind, _, val = p.partition(":")
    kind = {"colour": "color", "shapes": "shape", "dots": "count"}.get(kind.lower(), kind.lower())
    val = val.upper() if kind == "letter" else val.lower().replace("grey", "gray")
    p = f"{kind}:{val}" if val else ""
    if re.fullmatch(PIC_RE, p):
        return p
    a = re.sub(r"[^A-Z0-9 ]", "", str(answer or "").upper()).strip()
    words = a.split()
    for w in words:
        if w.lower() in ("red", "blue", "yellow", "green", "orange", "purple", "pink", "white", "black", "brown", "gray", "grey"):
            return f"color:{w.lower().replace('grey', 'gray')}"
        if w.lower() in ("circle", "square", "triangle", "star", "heart", "rectangle", "diamond", "oval"):
            return f"shape:{w.lower()}"
        if w.lower() in ("full", "half", "crescent") and "MOON" in words:
            return f"moon:{w.lower()}"
        n = NUM_WORDS.get(w) or (int(w) if w.isdigit() else None)
        if n and 1 <= n <= 10:
            return f"count:{n}"
    if len(a) == 1 and a.isalpha():
        return f"letter:{a}"
    return ""


def write(seed=None, tries: int = 6) -> dict:
    p = pick(seed)
    print(f"Little Orbit: {p['idea']} at {p['place']}, lead {p['lead']}", flush=True)
    plan, last, notes, best, fixes, problems = None, None, "", None, 0, ""
    for n in range(tries):
        ed = None
        try:
            s, plan = draft(p, plan, notes, last)
            last = s
            ep = _clean(s, p)
            problems, ed = critic(ep)
            ep['editor'] = ed
        except Bad as e:
            problems = str(e)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            problems = f"the reply was not complete ({type(e).__name__}: {str(e)[:120]})"
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:     # the free AI stayed busy: lose this try, not the episode
            if type(e).__name__ == "Exhausted":
                raise
            print(f"  try {n + 1}: the free AI route stayed busy ({str(e)[:80]}); waiting 5 min", flush=True)
            time.sleep(300)
            continue
        print(f"  try {n + 1}: {problems or 'A+'} {ed or ''}", flush=True)
        if not problems:
            return ep
        sc = sum(v for k, v in (ed or {}).items() if k != 'fix')
        if ed and (best is None or sc > best[0]):
            best = (sc, ep)
        notes, fixes = problems, fixes + 1
        if last is None or fixes >= 3:      # start over with a new plan, keeping the editor's lessons
            plan, last, fixes = None, None, 0
    raise Bad(f"no A+ Little Orbit script after {tries} tries: {problems}" + (f" (best scored {best[0]}/50)" if best else ""))


def jobs(ep: dict) -> tuple[list, dict]:
    """The voice lines (one per voice per line) and the guest's voice for the Qwen voice maker."""
    out, seen = [], set()
    for sh in ep['shots']:
        for l in sh['lines']:
            for w in voices_of(l, sh):
                k = key(w, l['text'])
                if k not in seen:
                    seen.add(k)
                    out.append({"id": k, "say": l['text'], "voice": f"orbit_{w}", "how": l.get('how') or 'cheerful and clear'})
    g = ep['guest']
    first = next((l['text'] for sh in ep['shots'] for l in sh['lines'] if l['who'] == g['name']), f"Hello! I'm {g['name'].title()}.")
    return out, {f"orbit_{g['name']}": {"voice": g['voice'] + " A cartoon character for young children, clear and friendly.", "text": first}}


if __name__ == '__main__':
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
    try:
        ep = write()
    except (Exception, SystemExit) as e:  # noqa: BLE001 - no new script reached the bar: an approved reserve script, or fail as before
        sys.path.insert(0, str(ROOT))
        from worker import reserve
        ep = reserve.take("orbit")
        if ep is None:
            print(f"no new script and the reserve is empty: {str(e)[:300]}", flush=True)
            raise
        ep.pop("reserve", None)
    (d / 'script.json').write_text(json.dumps(ep, indent=1, ensure_ascii=False), encoding='utf-8')
    j, g = jobs(ep)
    (d / 'jobs.json').write_text(json.dumps(j, indent=1, ensure_ascii=False), encoding='utf-8')
    (d / 'guests.json').write_text(json.dumps(g, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f"OK {ep['title']} | {len(j)} voice lines | editor {ep['editor']}")

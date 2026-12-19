"""Writes a new story for every video: same art style, different plot each time.

A lesson (checked by hand, below) + a plot shape + a place + an opening + a cast are drawn so that nothing used
recently comes back. The AI writes the scenes; code checks the numbers, the length, the shots and the novelty.
"""
from __future__ import annotations

import json
import random
import re
from datetime import date
from pathlib import Path

from . import story

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "topics" / "story-log.json"
LESSONS = json.loads((ROOT / "brand" / "story" / "lessons.json").read_text(encoding="utf-8"))

SHAPES = {
    "ntm": ["SPIRAL: a tiny event, the brain makes it bigger and bigger, then the boring truth.", "TRIAL: the brain puts the hero on trial for something small; evidence, verdict, appeal.",
            "SPLIT: the same moment lived twice, once the old way and once the new way.", "DETECTIVE: the brain investigates a harmless clue and accuses the wrong person.",
            "HEIST: the hero and the brain plan something ordinary like a bank robbery; it goes wrong for a psychological reason.", "REWIND: start at the disaster, then go back to the one small moment that caused it.",
            "BET: two friends bet on how people will behave; the result surprises both.", "SALES PITCH: the brain sells the hero a bad idea like a TV salesman.",
            "SWAP: the hero sees the same scene through the other person's eyes and learns they were thinking about something else.", "COUNTDOWN: the hero has one minute to decide and the brain keeps interrupting.",
            "EXPERIMENT: a famous experiment is replayed with ordinary people in a modern place.", "GHOST: a memory from years ago keeps turning up in an everyday scene like an unwanted guest."],
    "cpf": ["NEGOTIATION: a calm buyer finds the hidden problem with short questions until the seller runs out of answers.", "LINE DOWN: a production line stops; the plant manager has minutes to find out why.",
            "INVESTIGATION: parts failed at a customer; someone follows the paper trail back to one blank box.", "TWO LOTS: two identical-looking lots, one fails; find the difference.",
            "DEADLINE: a truck leaves in minutes and one document is missing.", "THE SAMPLE: a perfect sample, then a bad first shipment; what changed?",
            "NEW HIRE: a senior buyer lets a new buyer make the mistake on paper before it costs money.", "THE AUDIT: an auditor asks one question nobody can answer.",
            "SECOND OPINION: the lab result contradicts the supplier; the engineer explains why both are right.", "THE SWITCH: a cheaper grade is approved on Friday; Monday the line shows the cost.",
            "AT THE DOCK: the driver, the receiver and a pallet that should not be opened yet.", "THE EMAIL: one polite supplier email hides a change; the buyer reads it twice."]}
OPENERS = {"ntm": ["start in the middle of an argument", "start with a text message", "start with a whispered confession", "start with the brain already panicking", "start with a very calm line that is clearly a lie", "start one second after something embarrassing", "start with a strange question", "start with someone laughing at the wrong moment"],
           "cpf": ["start with a machine stopping", "start with a price said too confidently", "start with a one-line message on a screen", "start with a question nobody answers", "start with a part breaking", "start with a signature about to happen", "start with a clock", "start with a phone call already in progress"]}
CAST_NTM = ["two coworkers", "two roommates", "a couple on a third date", "a parent and a teenager", "two old friends", "strangers in a queue", "a boss and an employee", "siblings", "cousins", "a student and a teacher", "neighbours", "teammates"]
CAST_CPF = ["buyer (a) and salesman (b)", "plant manager (a) and truck driver (b)", "lab engineer (a) and buyer (b)", "senior buyer (a) and new buyer (b)", "plant manager (a) and lab engineer (b)", "auditor (a) and plant manager (b)", "buyer (a) and plant manager (b)"]

# How the episode is told. The art style stays; this changes the whole structure. "needs" = shots that must appear.
FORMATS = {"ntm": [
    {"id": "sitcom", "music": "playful", "needs": [], "how": "SITCOM SCENE: two people and the Brain in one scene that goes wrong, told through dialogue."},
    {"id": "guess", "music": "playful", "needs": ["quiz"], "how": "YOU DECIDE: the viewer must bet on what a person will do. Set up the situation fast, show a quiz shot (two believable answers, no pick) and dare the viewer to choose. Keep playing the scene. Later show the same quiz shot again with pick = the true answer, which should surprise most people, then say why."},
    {"id": "news", "music": "tense", "needs": ["news"], "how": "BRAIN NEWS: the Brain is a dead-serious news anchor reporting a tiny everyday event as a world crisis (news shots, at least 2), with live cuts to the people it happened to, who are much calmer. The truth arrives as an embarrassing correction."},
    {"id": "wild", "music": "warm", "needs": ["wild"], "how": "NATURE DOCUMENTARY: the narrator whispers about ordinary humans as if they were rare animals in the wild (wild shots, at least 2). The people do not know they are watched; the Brain is annoyed at being observed. Here the narrator may speak up to 6 lines, dry and funny."},
    {"id": "twist", "music": "warm", "needs": [], "how": "WRONG STORY: the first half makes the viewer believe one thing about a person; one detail flips it completely and the viewer realises they did the mistake themselves. Warm, a little moving, with one laugh."},
    {"id": "horror", "music": "tense", "needs": ["clock"], "how": "HORROR TRAILER: an ordinary household annoyance is told like a scary film trailer, dead serious, with time cards (clock shots). The monster turns out to be something very human and silly."},
    {"id": "infomercial", "music": "playful", "needs": ["cards"], "how": "TV SALESMAN: the Brain sells the hero a terrible idea like a late-night shopping channel, with bonus offers (cards shot). The other person asks one plain question and the whole offer collapses."},
    {"id": "heist", "music": "tense", "needs": ["check"], "how": "THE HEIST: two people plan something totally ordinary like a bank robbery: the crew, the plan (check shot), the clock. It fails for the psychological reason, never because of bad luck."},
    {"id": "interrogation", "music": "tense", "needs": ["cards"], "how": "INTERROGATION: one person questions the other about something tiny as if it were a crime; evidence on the board (cards shot). The confession reveals that the questioner did the same thing."},
    {"id": "trick", "music": "playful", "needs": ["quiz"], "how": "THE TRICK IS ON YOU: something is done to the viewer during the scene in plain sight. Near the end the story stops and asks the viewer about it (quiz shot, no pick), then shows the answer (same quiz with pick)."}],
 "cpf": [
    {"id": "thriller", "music": "tense", "needs": [], "how": "THRILLER SCENE: two people, one problem, rising pressure."},
    {"id": "choose", "music": "tense", "needs": ["quiz"], "how": "WHICH ONE WOULD YOU SIGN?: the viewer is the buyer. Show two offers, lots or grades with a quiz shot (no pick) and let them choose. Two people argue for each side. A hidden detail appears. Then the same quiz shot again with pick = the right one, and why."},
    {"id": "casefile", "music": "tense", "needs": ["file"], "how": "CASE FILE: a closed investigation, told like true crime. Open with a file shot (evidence), question one person, follow 2-3 clues in order, name the cause at the end. Here the narrator may speak up to 6 lines."},
    {"id": "rewind", "music": "tense", "needs": ["clock"], "how": "REWIND: start with the damage, then go back step by step (clock shots such as 3 HOURS EARLIER) to the one small decision that caused it."},
    {"id": "mentor", "music": "warm", "needs": [], "how": "THE TEST: an experienced person hands a newcomer something that looks fine and asks 'what is wrong with it?'. The newcomer guesses wrong twice; the viewer tries too; the answer was in plain sight from the first shot."},
    {"id": "lineup", "music": "tense", "needs": ["file"], "how": "THREE SUSPECTS: something went wrong and there are three possible causes, shown as suspects (file shot). Two have an alibi, removed one by one with a fact. The last one is the one nobody mentioned."},
    {"id": "hotline", "music": "tense", "needs": ["msg"], "how": "THE CALL: one urgent phone call between two people in two places (phone hand / headset), with messages arriving on screen (msg shots). The caller is sure of the cause; one question turns the call around."},
    {"id": "bet", "music": "warm", "needs": ["versus"], "how": "THE BET: two professionals bet on which of two options is cheaper, stronger or faster (versus shot). The loser is the one who looks right at first, and the reason is one number they forgot."},
    {"id": "nightshift", "music": "tense", "needs": ["clock"], "how": "NIGHT SHIFT: a quiet plant at night, time cards (clock shots), one small detail that does not fit. Slow tension, few words, the cause is found just before the morning truck."},
    {"id": "confession", "music": "warm", "needs": ["doc"], "how": "THE CONFESSION: an experienced person tells a colleague about the most expensive mistake they ever made, calmly and honestly. One document (doc shot) shows the box they did not read. It ends with the habit they have kept since."}]}

STR, NUM, INT, BOOL = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "INTEGER"}, {"type": "BOOLEAN"}
LIST = {"type": "ARRAY", "items": STR}


def _has_footage() -> bool:
    from . import assets
    return bool(assets._key("PEXELS_API_KEY") or assets._key("PIXABAY_API_KEY"))


def _schema(brand: str) -> dict:
    ntm = brand == "ntm"
    views = sorted(story.VIEWS[brand] - (set() if _has_footage() else {"clip"}))
    person = {"name": STR, "voice": {"type": "STRING", "enum": [v for v in story.VOICES if v.startswith(brand) and v not in ("ntm_brain", "ntm_narrator", "cpf_narrator", "ntm_elder")]}}
    if ntm:
        person |= {"hair": {"type": "STRING", "enum": ["messy", "short", "long", "curly", "bun", "bald", "cap"]}, "hair_color": INT, "skin": INT,
                   "top": {"type": "STRING", "enum": ["purple", "green", "red", "blue", "yellow", "pink", "orange", "teal"]}, "outfit": {"type": "STRING", "enum": ["plain", "hoodie", "suit"]}, "glasses": BOOL, "beard": BOOL}
    else:
        person |= {"role": {"type": "STRING", "enum": ["buyer", "rep", "plant", "driver", "lab", "boss"]}, "light": {"type": "STRING", "enum": ["warm", "cool", "green", "amber", "red"]},
                   "hair": {"type": "STRING", "enum": ["short", "long", "bald"]}, "glasses": BOOL, "beard": BOOL}
    person = {"type": "OBJECT", "properties": person, "required": ["name", "voice"]}
    line = {"who": {"type": "STRING", "enum": ["a", "b", "narr"] + (["brain"] if ntm else [])}, "text": STR, "how": STR, "pause": NUM,
            "view": {"type": "STRING", "enum": views}, "place": {"type": "STRING", "enum": sorted(story.PLACES[brand])}, "items": LIST, "big": STR}
    mood = {"type": "STRING", "enum": sorted(story.MOODS)}
    if ntm:
        line |= {"faces": {"type": "OBJECT", "properties": {"a": mood, "b": mood, "brain": mood}}, "focus": {"type": "STRING", "enum": ["a", "b"]}, "place2": STR, "pick": INT, "alone": BOOL, "typing": BOOL, "slow": BOOL,
                 "hat": {"type": "STRING", "enum": ["none", "helmet", "crown", "party", "detective", "judge", "headset"]}, "prop": {"type": "STRING", "enum": ["phone", "cake", "coffee", "trophy", "book", "plant"]}}
    else:
        tone = {"type": "STRING", "enum": ["bad", "good", "warn"]}
        line |= {"hud": {"type": "OBJECT", "properties": {"head": STR, "value": STR, "label": STR, "tone": tone}}, "phone": {"type": "STRING", "enum": ["none", "hand", "headset"]}, "stamp": STR, "tone": tone, "query": STR, "pick": INT,
                 "item": {"type": "STRING", "enum": ["bucket", "bottle", "cap", "crate", "film", "pipe", "bag"]}, "kind": {"type": "STRING", "enum": ["drop", "flow", "dry", "pull"]}, "value": STR,
                 "count": {"type": "OBJECT", "properties": {"name": STR, "times": INT, "each": NUM, "prefix": STR, "suffix": STR, "item": STR, "load": STR}}}
    top = {"title": STR, "description": STR, "tags": LIST, "hook": STR, "plot": STR, "people": {"type": "OBJECT", "properties": {"a": person, "b": person}, "required": ["a", "b"]},
           "lines": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": line, "required": ["who", "text", "how", "pause", "view", "items"]}}}
    if not ntm:
        top |= {"facts": LIST, "math": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {"left": STR, "equals": STR}, "required": ["left", "equals"]}}, "example": BOOL}
    return {"type": "OBJECT", "properties": top, "required": [k for k in top if k != "math"]}


GUIDE = {"ntm": """SHOTS (view) you can use, and what each needs:
- two: both people together. faces for a and b.
- solo: close-up of one person (focus a or b).
- brain: the hero's BRAIN, a small pink cartoon character who overreacts. Pick a hat and place (control = its control room).
- cards: evidence board. items = 2-4 very short cards (max 3 words), big = the conclusion in the middle (1-2 words).
- phone: a chat screen. items like "me: you ok?" / "them: fine." (max 5 messages, max 6 words each). big = contact name. typing true shows typing dots.
- dream: what the hero imagines. items = 1-3 single words.
- crowd: everybody stares at the hero (big = "ignore" makes nobody care).
- clock: time passing. big = e.g. "11 minutes".
- split: old way / new way. items = exactly 2 labels (1-2 words). place and place2.
- title: names the psychology idea. big = its name, items = exactly 2: what really happened, what the brain added (max 4 words each).
- check: a checklist. big = heading, items = 2-4 like "ok: She said fine" or "x: She hates me".
- quiz: the viewer chooses. big = the question (max 5 words), items = exactly 2 short answers (max 4 words each). pick = 0 while they think; show it again later with pick 1 or 2 for the true answer.
- news: the Brain as news anchor. big = headline (max 4 words), items = 1-3 short funny ticker lines.
- wild: a person seen through leaves like a nature film. big = species name card (max 3 words), items = 1 dry detail. alone false shows both people.
- end: the last line only: one last joke by the brain. Pick a prop.""",
         "cpf": """SHOTS (view) you can use, and what each needs:
- talk: one person speaking, film-noir silhouette. Optional hud {head: max 4 words, value: max 7 characters like $0.63 or 48 H, tone}. The board stays while people talk and flips when the value changes, so use it to build tension.
- two: both people face to face. Same hud.
- doc: a document. big = its name, items = 2-5 rows "Label|value" ("Temperature|blank" for an empty box that gets circled). Optional stamp (max 2 words).
- versus: two values. items = exactly 2 rows "Label|value" (value max 7 characters). Optional stamp, tone.
- count: something that adds up step by step, only when it repeats 3 or more times. count {name: "Truck", times: whole number, each: number, prefix: "$", item: truck/bucket/bottle/cap/crate/film/pipe/bag, load: "44,000 LB"}. big = what is being counted. The total is calculated for you as times x each; say that exact total in the text.
- line: a production line. item, tone bad or good, big, stamp.
- test: kind drop/flow/dry/pull, item, tone, big, stamp; value for flow (e.g. "230°C").
- clock: countdown. value "04:59", big.
- map: where the material travelled. items = 2-4 places (1 word), stamp.
- msg: a message on a screen. big = sender, items = 1-3 short lines.
- list: the takeaway. big = heading, items = 2-3 rows "Question?|why, max 5 words".
- quiz: the viewer chooses. big = the question (max 5 words), items = exactly 2 rows "Title|detail" (max 4 words each). pick = 0 while they think; show it again later with pick 1 or 2 for the right one.
- file: an investigation folder with an evidence photo. big = case name (max 3 words), item, tone, items = 2-3 clue notes (max 3 words each), optional stamp.
- end: the last line only. Names CanPolymer and says what to send (grade, volume, city)."""}


CLIP_NOTE = '''
- clip: real footage behind the words. Use it 2-3 times for places and machines. query = 2-4 plain English search words, e.g. "injection moulding machine", "container port night". Optional big or hud.'''


def _log() -> list:
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


def pick(brand: str, seed: int | None = None) -> dict:
    """Draw ingredients that were not used lately: lesson, shape, opening, cast and place each have their own memory."""
    rng, old = random.Random(seed), [x for x in _log() if x["brand"] == brand]

    def fresh(options, key, keep):
        recent = [x.get(key) for x in old[-keep:]]
        pool = [o for o in options if (o["id"] if isinstance(o, dict) else o) not in recent] or list(options)
        return rng.choice(pool)
    L = LESSONS[brand]
    return {"format": fresh(FORMATS[brand], "format", 7), "lesson": fresh(L, "lesson", max(1, len(L) - 4)), "shape": fresh(SHAPES[brand], "shape", 8), "opener": fresh(OPENERS[brand], "opener", 5),
            "cast": fresh(CAST_NTM if brand == "ntm" else CAST_CPF, "cast", 5), "place": fresh(sorted(story.PLACES[brand] - {"control", "stage"}), "place", 5)}


def prompt(brand: str, p: dict, problems: str = "") -> str:
    old = [x for x in _log() if x["brand"] == brand][-25:]
    used = "\n".join(f"- {x['title']}: {x.get('plot', '')}" for x in old) or "- (none yet)"
    names = ", ".join(sorted({n for x in old[-10:] for n in x.get("names", [])})) or "none"
    l = p["lesson"]
    head = ("You write 30-40 second animated comedy-dramas for the psychology channel Notice the Mind. Think of a tiny sitcom scene with a twist: real people, real dialogue, a Brain character who makes everything worse, and one true idea the viewer keeps."
            if brand == "ntm" else
            "You write 30-40 second thrillers for CanPolymer, a Canadian plastic resin supplier. The viewers buy resin or run plants. Serious and tense, like a scene from a good film about business: short lines, subtext, a problem that gets worse, then the answer. No jokes, no cartoon talk, no slogans.")
    rules = """- 10 to 14 lines, 70-115 words in total. Most lines are 2-9 words. Never more than 18 words in a line. People interrupt, hesitate and dodge. Show the problem through dialogue; nobody explains it like a teacher.
- Line 1 must make a stranger stop: conflict or a strange statement in at most 7 words. "hook" is the on-screen headline for the first seconds, max 5 words, and it must not repeat line 1.
- Use at least 6 different views and never the same view more than 2 times in a row. Change the place when the story moves.
- "how" is an acting note for the voice actor (e.g. "quietly, caught out"). "pause" is the silence after the line in seconds: 0.1 for quick replies, 0.6-0.9 right before a twist or after an awkward answer.
- Words and numbers on screen (big, items, hud, stamp) must agree with what is being said at that moment.
- Write numbers as digits and units normally ($0.58, 230°C, 44,000 lb). The voice reads them correctly.
- The whole story must make sense to someone who hears it once with no explanation: who wants what, what goes wrong, what changes.
- Plain spoken English. No hashtags, no emoji, no "did you know", no greeting. Original characters, no real people or brands."""
    rules += ("""
- The narrator (narr) speaks at most 3 lines: names the idea once, gives one thing to do. The Brain speaks 2-4 lines and is funny because it is so sure.
- Give "faces" for every two, solo, dream and split shot. Faces react: the listener is never just calm.
- Do not diagnose anyone and give no medical advice. State the idea exactly as in the lesson; do not add statistics, years or study results that are not in it.
- The last line is the Brain, proving it learned nothing (view end).""" if brand == "ntm" else """
- The lesson must be shown by what happens, and be technically exact as written below. Do not add technical claims, standards or numbers that are not in the lesson, except simple example prices and quantities.
- Put every number anybody says or shows into "facts" (e.g. "quoted price $0.58"). For every sum, add it to "math", e.g. {"left":"0.58+0.05","equals":"0.63"}. Set example true if prices, costs or test results are invented.
- Never invent how a failure works, test conditions or temperatures; only the lesson's own cause may explain the failure. No extremes like "strength zero" or "every bin failed".
- Say things precisely. Never "one is high, one is low": say high or low in WHAT (melt flow, moisture, price). A buyer must be able to repeat the problem in one sentence.
- The narrator is never seen: for narr use doc, versus, line, test, map, msg, list or end, never talk or two. narr speaks in full sentences, not a row of one-word questions.
- There must be a clear price for being wrong: parts scrapped, a line stopped, a truck waiting, a customer calling. The viewer feels it before the answer comes. Each line pushes the problem further; no filler.
- "hook" names the danger in plain words, e.g. "Same bag. Different plastic." Not a vague title.
- The narrator speaks at most 4 lines. Second to last line: the questions to ask (view list). Every row of the list has a different reason. Last line is one natural sentence like "Or send CanPolymer your grade, volume and city." (view end).""")
    fix = f"\n\nYour last version was rejected: {problems}. Write a corrected, complete story." if problems else ""
    return f"""{head}

THE ONE IDEA (checked; keep it exact):
{l['name']}: {l['fact']}

THIS EPISODE
HOW IT IS TOLD (this decides the structure and wins over the general rules): {p['format']['how']}
Plot idea, use it only where it fits: {p['shape']}
Opening: {p['opener']}
People: {p['cast']}
Main place: {p['place']}
Combine these into ONE specific, surprising little story about something viewers have not seen in a video before. Something changes or gets worse every 3-4 seconds, and there is one turn nobody sees coming. The plot must be different from all of these earlier episodes (different situation, different object, different twist):
{used}
Do not use these first names: {names}

RULES
{rules}

{GUIDE[brand]}{CLIP_NOTE if brand == "cpf" and _has_footage() else ""}

"title": max 60 characters, makes people curious, true. "plot": the story in one sentence. "description": 2 plain sentences for YouTube.{fix}"""


def _words(s: str) -> set[str]:
    stop = set("the a an and or of to in on for is it was with her his their at by he she they that this from but as who".split())
    return {w for w in re.findall(r"[a-z']{3,}", s.lower()) if w not in stop}


def too_similar(s: dict, brand: str) -> str:
    """Different plot every time: compare the plot and the dialogue with everything made before."""
    me_p, me_t = _words(s.get("plot", "")), _words(" ".join(l["text"] for l in s["lines"]))
    for x in _log():
        if x["brand"] != brand:
            continue
        op, ot = set(x.get("plot_words", [])), set(x.get("text_words", []))
        a = len(me_p & op) / max(1, min(len(me_p), len(op))) if op else 0
        b = len(me_t & ot) / max(1, len(me_t | ot)) if ot else 0
        if a > .6 or b > .38:
            return f"too close to the earlier episode '{x['title']}'"
    return ""


def write(brand: str, ask, seed: int | None = None, tries: int = 5, fmt: str = "") -> dict:
    """ask(request) -> text of the model's JSON reply. Returns a checked story; raises if none passes."""
    p, problems = pick(brand, seed), ""
    if fmt:
        p["format"] = next(f for f in FORMATS[brand] if f["id"] == fmt)
    for n in range(tries):
        raw = ask({"contents": [{"parts": [{"text": prompt(brand, p, problems)}]}],
                   "generationConfig": {"responseMimeType": "application/json", "responseSchema": _schema(brand), "temperature": 1.0 if not problems else .7}})
        try:
            s = json.loads(raw)
            s["slug"] = s.get("slug") or s["title"]
            if brand == "cpf":
                s["facts"] = list(s.get("facts") or []) + [p["lesson"]["fact"]]
            s = story.validate(s, brand)
            missing = [v for v in p["format"]["needs"] if v not in [l["view"] for l in s["lines"]]]
            if "quiz" in p["format"]["needs"]:
                picks = [l["pick"] for l in s["lines"] if l["view"] == "quiz"]
                if not (picks and picks[0] == 0 and any(picks[1:])):
                    missing.append("quiz first with pick 0 and later with the answer in pick")
            problems = f"this format needs these shots: {', '.join(missing)}" if missing else too_similar(s, brand) or critic(s, brand, p, ask)
        except (story.StoryError, KeyError, TypeError, ValueError, AttributeError) as e:
            problems = str(e)[:600]
        if not problems:
            s.update(brand=brand, music=p["format"]["music"], theme=len([x for x in _log() if x["brand"] == brand]) % 5, ingredients={k: (v["id"] if isinstance(v, dict) else v) for k, v in p.items()}, lesson=p["lesson"],
                     summary=s.get("plot", ""), sources=[p["lesson"]["source"]], writer_tries=n + 1)
            return s
        print(f"{brand} story try {n + 1}: {problems}", flush=True)
    raise story.StoryError(f"no good {brand} story after {tries} tries: {problems}")


def critic(s: dict, brand: str, p: dict, ask) -> str:
    """A second, separate AI call reads the script like a bored viewer and a strict expert. Empty text = good enough."""
    score = {"type": "INTEGER"}
    script = "\n".join(f"{l['who']}: {l['text']}   [on screen: {l['view']} {l.get('big') or ''} {' / '.join(l['items'])} {(l.get('hud') or {}).get('head') or ''} {(l.get('hud') or {}).get('value') or ''} {l.get('stamp') or ''} {l.get('value') or ''}]" for l in s["lines"])
    who = "someone scrolling comedy clips on their phone" if brand == "ntm" else "a resin buyer with 20 years in plastics who scrolls past anything fake"
    raw = ask({"contents": [{"parts": [{"text": f"""You are a hard-to-please short video editor. Audience: {who}. Judge this 30-second script. Be strict: 5 is average, 8 is something you would send to a friend.

THE FACT IT MUST TEACH (checked, correct): {p['lesson']['fact']}
HOOK ON SCREEN: {s.get('hook', '')}
SCRIPT:
{script}

Score 1-10: hook (would they stop in the first 2 seconds?), surprise (is there a turn they did not see coming?), fun (laugh or real tension), clear (does it make sense heard once?). "wrong" = every statement that contradicts the fact, is technically false, or invents a cause, test condition or study result not in the fact; invented example prices and quantities are allowed, jokes and obvious exaggeration by the cartoon Brain are allowed. Leave "wrong" empty if there is none. "fix" = the two most useful changes, concrete, max 40 words."""}]}],
               "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": ["hook", "surprise", "fun", "clear", "wrong", "fix"],
                   "properties": {"hook": score, "surprise": score, "fun": score, "clear": score, "wrong": LIST, "fix": STR}}}})
    r = json.loads(raw)
    marks = {k: int(r[k]) for k in ("hook", "surprise", "fun", "clear")}
    s["editor"] = {**marks, "fix": str(r.get("fix", ""))[:300]}
    wrong = [str(x) for x in r.get("wrong") or [] if str(x).strip()]
    if wrong:
        return "not accurate: " + "; ".join(wrong)[:400]
    if min(marks.values()) < 6 or sum(marks.values()) < 27:
        return f"a strict editor found it not good enough ({marks}): {s['editor']['fix']}"
    return ""


def most_different(files: list, recent: list[dict]) -> Path:
    """Of the saved stories, the one least like the last few videos (recent[0] = newest). Ties go to the oldest script."""
    def same(f: Path) -> float:
        me, n = json.loads(Path(f).read_text(encoding="utf-8")).get("ingredients", {}), 0.0
        for age, old in enumerate(recent[:6]):
            was = old.get("ingredients", {})
            n += sum(w for k, w in (("format", 5), ("place", 2), ("cast", 1), ("opener", 1), ("lesson", 5)) if me.get(k) and me.get(k) == was.get(k)) / (1 + age)
        return n
    return min(files, key=lambda f: (round(same(f), 3), Path(f).name))


def remember(s: dict) -> None:
    log = _log()
    log.append({"brand": s["brand"], "date": date.today().isoformat(), "title": s["title"], "slug": s["slug"], "plot": s.get("plot", ""), **s["ingredients"],
                "names": [v.get("name", "") for v in s["people"].values()], "plot_words": sorted(_words(s.get("plot", ""))), "text_words": sorted(_words(" ".join(l["text"] for l in s["lines"])))})
    LOG.write_text(json.dumps(log[-400:], indent=0), encoding="utf-8")

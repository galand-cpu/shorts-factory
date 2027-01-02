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
# Owner 2026-12-28: Notice the Mind teaches only these seven areas (lessons carry a "cat"), MAINLY dark psychology;
# evolutionary psychology was dropped from the list (its lessons stay in the file, unused)
NTM_CATS = {"social", "body", "dark", "behavior", "interpersonal", "self-defense", "dominance"}
NTM_DARK_SHARE = (3, 5)      # at least 3 of every 5 Notice the Mind videos teach dark psychology
LESSONS["ntm"] = [l for l in LESSONS["ntm"] if l.get("cat") in NTM_CATS]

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
OPENERS = {"ntm": ["start with 'Why do you...?' about a secret habit", "start with 'When you...' and a moment everybody knows", "start with a true sentence that sounds wrong", "start with a question the viewer answers in their head", "start with what people believe about this", "start with the strangest part of the study", "start by describing what the viewer is doing right now", "start with the exact thought in the viewer's head, in quotes"],
           "cpf": ["start with a machine stopping", "start with a price said too confidently", "start with a one-line message on a screen", "start with a question nobody answers", "start with a part breaking", "start with a signature about to happen", "start with a clock", "start with a phone call already in progress"]}
CAST_NTM = ["two coworkers", "two roommates", "a couple on a third date", "a parent and a teenager", "two old friends", "strangers in a queue", "a boss and an employee", "siblings", "cousins", "a student and a teacher", "neighbours", "teammates"]
CAST_CPF = ["buyer (a) and salesman (b)", "plant manager (a) and truck driver (b)", "lab engineer (a) and buyer (b)", "senior buyer (a) and new buyer (b)", "plant manager (a) and lab engineer (b)", "auditor (a) and plant manager (b)", "buyer (a) and plant manager (b)"]

# How the episode is told. The art style stays; this changes the whole structure. "needs" = shots that must appear.
FORMATS = {"ntm": [
    {"id": "why", "music": "warm", "needs": ["head"], "how": "WHY DO YOU DO THAT: open with one very specific question about something the viewer secretly does ('Why do you...?'). Name the effect, give the reason (head shot), tell what researchers saw, end with one thing to do."},
    {"id": "study", "music": "warm", "needs": ["title"], "how": "THE STUDY: walk the viewer through the study in the lesson like a small mystery: the question the researchers had, what people did (crowd, two, solo shots), what everybody expected, what was found (title shot), what it means for the viewer tonight."},
    {"id": "guess", "music": "playful", "needs": ["quiz"], "how": "GUESS FIRST: describe a situation and let the viewer predict what people do: quiz shot with two believable answers, no pick. Then explain. Show the same quiz shot again with pick = the true answer and say why most of us guess wrong."},
    {"id": "myth", "music": "warm", "needs": ["split"], "how": "MYTH, THEN TRUTH: say what almost everybody believes about this, kindly take it apart (split shot: belief / reality), then explain what really happens and why the belief feels so true."},
    {"id": "caught", "music": "playful", "needs": ["bed"], "how": "CAUGHT: describe the viewer's evening so exactly that it feels like being watched (bed and walk shots), then explain step by step why the mind does it, and what helps."},
    {"id": "signs", "music": "warm", "needs": ["check"], "how": "HOW TO SPOT IT: name the effect early, then two or three everyday moments where it happens to everybody (a different place each time), collected in a check shot, the reason behind all of them, and the question to ask yourself."},
    {"id": "inside", "music": "tense", "needs": ["head", "title"], "how": "INSIDE YOUR HEAD: slow down one ordinary second and explain in order what the mind does in it (head shots, labels), like a science film. The Brain is the proud machine operator with one or two comments."},
    {"id": "trick", "music": "playful", "needs": ["quiz"], "how": "TRY IT NOW: the viewer does a tiny harmless test during the video (a quiz shot, no pick). Then the answer (same quiz with pick), what just happened in their head, where it happens in real life."},
    {"id": "wild", "music": "warm", "needs": ["wild"], "how": "FIELD NOTES: the narrator explains ordinary human behaviour like a nature film (wild shots, at least 2), dry and exact. Every joke carries a piece of the real explanation."}],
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

SHAPES["mot"] = ["TUG OF WAR: something pulls back just as hard as he pulls.", "WRONG TOOL: he tries the biggest, loudest solution first; the small one works.", "THE THIEF: something small keeps stealing from him in plain sight.",
                 "THE COPY: he meets another version of himself, from yesterday or next year.", "THE QUEUE: he waits politely for something that was never going to call his number.", "THE GIFT: the annoying thing turns out to be useful.",
                 "REVERSE: everything he does makes it worse until he does less.", "THE BET: somebody bets against him, and he is tempted to agree.", "LOST MAP: he has a plan for everything except the next five minutes.",
                 "THE INVENTORY: he counts what he is carrying and finds something that is not his.", "THE ECHO: what he says to himself comes back from somewhere unexpected.", "LAST IN LINE: he starts after everyone else and notices something they missed."]
OPENERS["mot"] = ["start in the middle of the effort", "start one second before he gives up", "start with a blunt statement to the viewer", "start with a ridiculous excuse", "start with a very short sentence of four words or fewer", "start with what everybody does wrong at night", "start with the thing he is dragging, named", "start with a quiet confession"]
CAST_MOT = ["a student behind on everything", "someone learning an instrument", "someone at their first gym week", "someone writing a book", "someone who wants to change jobs", "someone learning to cook", "someone saving money slowly", "someone learning a language", "someone starting a small business", "someone training for a first 5K", "someone cleaning a house that fights back", "someone who wants to call an old friend", "someone learning to draw", "someone going back to school later in life"]
HIDES = ["box", "bin", "bush", "laundry", "hole"]
FORMATS["mot"] = [
    {"id": "edit", "music": "drive", "needs": [], "how": "MOTIVATIONAL EDIT: only the narrator speaks, straight to the viewer ('you'), low and serious. Short sentences that build like a drum. One strong picture idea (a weight, a wall, a staircase, a rock) comes back and changes meaning. It turns from heavy to strong two thirds in. Ruth speaks only the very last line, dry and funny."},
    {"id": "coach", "music": "drive", "needs": ["pop"], "how": "COACH AMBUSH: Sam gives up in a funny, human way. Then coach Ruth pops out of somewhere absurd and takes him apart with short dry questions. He argues. She gives him one small thing to do. He does it. The narrator speaks 2 to 4 lines."},
    {"id": "fable", "music": "drive", "needs": [], "how": "FABLE: the narrator tells a tiny tale about Sam and ONE object (a rock, a wall, a staircase, a chain). It happens again and again, each time a little different, until the reader sees the point before it is said. Dry humour. Ruth may turn up once."},
    {"id": "days", "music": "drive", "needs": ["count"], "how": "DAY COUNT: we jump through the days (Day 1, Day 4, Day 5...). Mostly small, funny, unglamorous moments. One day goes badly. Then a count shot carries us forward. The last day is quietly different from day 1."},
    {"id": "argument", "music": "drive", "needs": [], "how": "THE ARGUMENT: Sam argues with Ruth from the first line. Every excuse is cleverer than the last and every answer is shorter than the last. He loses by winning the argument and noticing it did not help. The narrator speaks at most 2 lines."},
    {"id": "reveal", "music": "warm", "needs": [], "how": "THE REVEAL: a quiet little tale told mostly by the narrator with ONE object and very few words (most lines 3-8 words). Everything looks like failure from where Sam stands. Then the picture pulls back and shows what he could not see, and the first line suddenly means something else. Never explain the point; the picture does it. Warm, dry, never preachy. Ruth only asks short questions."}]

STR, NUM, INT, BOOL = {"type": "STRING"}, {"type": "NUMBER"}, {"type": "INTEGER"}, {"type": "BOOLEAN"}
LIST = {"type": "ARRAY", "items": STR}


def _has_footage() -> bool:
    from . import assets
    return bool(assets._key("PEXELS_API_KEY") or assets._key("PIXABAY_API_KEY"))


def _schema_mot() -> dict:
    mood, enum = {"type": "STRING", "enum": sorted(story.MOODS)}, lambda *x: {"type": "STRING", "enum": list(x)}
    line = {"who": enum("a", "b", "narr"), "text": STR, "how": STR, "pause": NUM, "view": enum(*sorted(story.VIEWS["mot"] - {"end"})), "big": STR, "items": LIST,
            "faces": {"type": "OBJECT", "properties": {"a": mood, "b": mood}}, "pose": enum("stand", "slump", "hips", "talk", "think", "shrug", "sit", "cheer"), "hide": enum(*HIDES),
            "win": BOOL, "slip": BOOL, "fail": BOOL, "rain": BOOL, "together": BOOL, "hits": INT, "step": INT, "start": INT, "stop": INT}
    need = ["who", "text", "how", "pause", "view", "faces"]
    plan = {"type": "OBJECT", "properties": {k: STR for k in ("wants", "does_instead", "turn", "small_step", "joke")}, "required": ["wants", "does_instead", "turn", "small_step", "joke"], "propertyOrdering": ["wants", "does_instead", "turn", "small_step", "joke"]}
    top = {"plan": plan, "plot": STR, "lines": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": line, "required": need, "propertyOrdering": need + [k for k in line if k not in need]}},
           "hook": STR, "title": STR, "description": STR, "tags": LIST}
    return {"type": "OBJECT", "properties": top, "required": list(top), "propertyOrdering": list(top)}      # think first, write second


def _schema(brand: str) -> dict:
    if brand == "mot":
        return _schema_mot()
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


NTM_EXAMPLE = """A SCRIPT THAT REACHES THE BAR (a different topic: never reuse its idea, jokes or words; copy only the quality: a dare as hook, a turn, a real Brain joke, a picture that IS every line):
narr: Think the word spoon. Now say it in your head twenty times. Go.   [clock: big "20 times"]
brain: Spoon spoon spoon spoon spoon spoon.   [brain: hat headset, place control]
narr: Somewhere around time fifteen, spoon stops sounding like a word at all.   [head: items "spoon", "sp-oon", "???"]
a: Wait. Is spoon even real?   [solo: focus a, faces a shocked]
narr: That is called semantic satiation. Repeat a word enough, and its meaning briefly fades.   [title: big "Semantic satiation", items "you said spoon", "meaning faded"]
narr: Each time you hear a word, your brain lights up its meaning. Fire it too fast, too often, and that response gets tired.   [head: items "meaning on", "on", "tired"]
narr: In a 1960 study, people repeated words out loud, then rated the words as less meaningful.   [cards: items "say it again", "rate meaning", big "weaker"]
brain: Breaking news. Spoon has been downgraded.   [news: big "SPOON DOWNGRADED", items "forks nervous"]
narr: So when a word looks strange on the page, you did not forget English.   [check: big "Not broken", items "ok: word looks odd", "ok: brain tired", "x: forgot English"]
narr: Stop for ten seconds, and the meaning comes right back.   [clock: big "10 seconds"]
narr: Try it on the next word that stares at you a little too long.   [split: items "repeat", "rest"]
brain: Spoon. Still weird. I need a lie-down.   [end: prop coffee]
"""


GUIDE = {"ntm": """SHOTS (view) you can use, and what each needs:
- two: both people together. faces for a and b.
- solo: close-up of one person (focus a or b).
- brain: the hero's BRAIN, a small pink character who overreacts, the only thing on screen that has a colour. Pick a hat and place (control = its control room).
- cards: evidence board. items = 2-4 very short cards (max 3 words), big = the conclusion in the middle (1-2 words).
- phone: a chat screen. items like "me: you ok?" / "them: fine." (max 5 messages, max 6 words each). big = contact name. typing true shows typing dots.
- dream: what the hero imagines. items = 1-3 single words.
- crowd: everybody stares at the hero (big = "ignore" makes nobody care).
- clock: time passing. big = e.g. "11 minutes".
- head: a head seen from the side with the Brain working inside it. items = 1-3 short notes that light up (max 3 words each). Best shot for the reason.
- bed: the hero lies awake at night. items = 1-3 thoughts above the pillow (max 4 words each).
- walk: the hero walks while the place slides by. alone false = both walk together.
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


GUIDE["mot"] = """SHOTS (view) you can use. Sam is a white stick man (a), Ruth is the coach: an older woman with a red cap, glasses and a whistle (b). The picture must SHOW what the line says.
- stairs: Sam climbs an endless staircase. step = the number on the stairs.
- push: Sam pushes a huge rock uphill. big = the rock's name (1 word). slip true = it rolls back down.
- chain: Sam drags a ball and chain. big = the weight's name (1 word). win true = the chain opens.
- wall: Sam runs at a brick wall. big = the wall's name (1 word), hits = 1 to 3. win true = it smashes on the last word of the line.
- run: Sam runs through the city. rain true. together true = Ruth runs next to him.
- fall: Sam runs, trips and lands on his face.
- getup: Sam gets up from the floor.
- lift: Sam lifts a heavy barbell. fail true = he can't.
- alone: Sam, tiny, in one spotlight in the dark. pose sit or stand. rain true.
- crowd: grey people point and laugh at Sam. items = 2-3 things they shout (max 2 words each).
- bed: Sam in bed, awake, with an alarm clock.
- desk: Sam works late at a desk with a lamp.
- pop: Ruth suddenly rises out of something next to Sam. hide = box, bin, bush, laundry or hole. Her first line is here.
- two: Sam and Ruth talk face to face (only after she has appeared).
- close: big close-up of whoever speaks.
- coach: Ruth alone on a bright stage, straight to the viewer. big = the key words (max 2 words).
- words: 2-3 single words slam onto the screen one by one (items), exactly as they are spoken.
- count: a number races upward while Sam runs. start and stop are both required numbers (e.g. start 4, stop 30), big = what is counted (1 word, e.g. Day).
- summit: Sam on a mountain top with a flag at sunrise. Only near the end.
- seed: Sam waters a bare patch of ground; part roots shows what grows underneath, part tree shows it above the ground.
- hill: Sam walks a path that goes up and down; with reveal the picture pulls back to the whole mountain.
- lamp: Sam walks in the dark with one small lamp; with reveal we see everybody who follows his light.
- door: the wall Sam kept hitting, seen from the front; part reveal shows the open door beside it.
- bridge: Sam lays one plank at a time over a huge gap; part cross shows other people using it.
- bye: the LAST line only, always Ruth, to the viewer."""

CLIP_NOTE = '''
- clip: real footage behind the words. Use it 2-3 times for places and machines. query = 2-4 plain English search words, e.g. "injection moulding machine", "container port night". Optional big or hud.'''


def _log() -> list:
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


RESEARCH = ROOT / "data" / "research"


def researched(brand: str, old: list[dict], only: set | None = None) -> dict | None:
    """The oldest idea from the daily research (worker/trends/research.py) that scored 7+/10, is tied to one of this
    brand's checked facts, was not used yet, and whose fact was not taught in the last 3 videos."""
    f = RESEARCH / brand / "queue.json"
    if not f.exists():
        return None
    used = {x.get("brief") for x in old}
    recent = [x.get("lesson") for x in old[-3:]]
    ids = {l["id"] for l in LESSONS.get(brand, [])}
    for q in json.loads(f.read_text(encoding="utf-8")):
        if q["id"] not in used and q["lesson"] in ids and q["lesson"] not in recent and (only is None or q["lesson"] in only):
            return q
    return None


def _working(brand: str) -> str:
    """What is doing well for the pages this brand learns from, and why (worker/trends/learn.py), plus the formats
    behind the niche's 1M+ view videos (worker/trends/breakouts.py)."""
    out = ""
    try:
        from .trends import learn
        out = learn.lessons_text(brand)
    except Exception:  # noqa: BLE001 - a bonus, never a reason to fail
        pass
    try:
        from .trends import breakouts
        out += breakouts.text(brand)
    except Exception:  # noqa: BLE001
        pass
    try:
        from .learning import reference      # the reference library's patterns (owner 2026-12-30)
        out += reference.text(brand)
    except Exception:  # noqa: BLE001
        pass
    try:
        from .learning import profile
        out += profile.text(brand)
    except Exception:  # noqa: BLE001
        pass
    return out


def too_close_to_breakout(brand: str, title: str) -> str | None:
    try:
        from .trends import breakouts
        return breakouts.too_close(brand, title)
    except Exception:  # noqa: BLE001
        return None


def brief_text(p: dict) -> str:
    b = p.get("brief")
    if not b:
        return ""
    return (f"\n\nTODAY'S RESEARCHED IDEA (scored 7+/10 by the idea editor; build the video on it, in your own words): {b['title']}\n"
            f"Angle: {b['angle']}\nStory approach: {b['story']}\nOpening hooks to use or beat: {' | '.join(b.get('hooks', []))}\n"
            f"Who it is for: {b.get('audience', '')}\nIt must still teach ONLY the checked fact above; never add facts, numbers or studies from the idea.")


def pick(brand: str, seed: int | None = None) -> dict:
    """Draw ingredients that were not used lately: lesson, shape, opening, cast and place each have their own memory."""
    rng, old = random.Random(seed), [x for x in _log() if x["brand"] == brand]

    def fresh(options, key, keep):
        recent = [x.get(key) for x in old[-keep:]]
        pool = [o for o in options if (o["id"] if isinstance(o, dict) else o) not in recent] or list(options)
        return rng.choice(pool)
    L = LESSONS[brand]
    only = None
    if brand == "ntm":      # mainly dark psychology: every 5 videos in a row hold at least 3 dark ones (the next one counts too)
        dark = {l["id"] for l in L if l.get("cat") == "dark"}
        k, n = NTM_DARK_SHARE
        only = dark if sum(x.get("lesson") in dark for x in old[-(n - 1):]) < k else {l["id"] for l in L} - dark
        L = [l for l in L if l["id"] in only] or L
    br = researched(brand, old, only)
    lesson = next(l for l in L if l["id"] == br["lesson"]) if br else fresh(L, "lesson", max(1, len(L) - 4))
    return {**({"brief": br} if br else {}), "format": fresh(FORMATS[brand], "format", {"mot": 4, "ntm": 6}.get(brand, 7)), "lesson": lesson, "shape": fresh(SHAPES[brand], "shape", 8), "opener": fresh(OPENERS[brand], "opener", 5),
            "cast": fresh({"ntm": CAST_NTM, "cpf": CAST_CPF, "mot": CAST_MOT}[brand], "cast", 5), "place": fresh(HIDES if brand == "mot" else sorted(story.PLACES[brand] - {"control", "stage"}), "place", 3 if brand == "mot" else 5)}


CLICHES = r"never give up|believe in yourself|no pain,? no gain|dream big|sky is the limit|follow your dreams|hustle|rise and grind|winners|losers|beast mode|unleash|greatness|best version of|comfort zone|trust the process|journey|grind|warrior|champion|you got this|one step at a time|game.?changer"


OUTLINES = json.loads((ROOT / "brand" / "story" / "outlines-mot.json").read_text(encoding="utf-8"))
EXAMPLE = {"edit": "stick-the-chain", "coach": "stick-one-more-stair", "fable": "stick-same-rock", "days": "stick-one-chord", "argument": "stick-forty-pages"}
UNSAFE = r"\b(microwave|gun|cliff|drunk|alcohol|pills?|drugs?|kill|death|diet|calories?|fat|skinny|stupid|idiot|pathetic|my ex|your ex)\b"


OTHER = {"edit": "fable", "coach": "argument", "fable": "coach", "days": "argument", "argument": "days"}


def _example(fmt: str) -> str:
    """One finished script, told in another way than this one: the level to reach, with nothing to copy."""
    fmt = OTHER[fmt]
    s = json.loads((ROOT / "brand" / "story" / "samples-mot" / f"{EXAMPLE[fmt]}.json").read_text(encoding="utf-8"))
    name = {"from": "hide" , "to": "stop", "with": "together", "n": "step"}
    rows = []
    for l in s["lines"]:
        extra = {("start" if k == "from" and l["view"] == "count" else name.get(k, k)): v for k, v in l.items() if k in ("big", "items", "from", "to", "with", "n", "win", "slip", "hits", "rain", "pose") and v not in ("", None, [], 0)}
        rows.append(f"{l['who']} | {l['view']} {json.dumps(extra, ensure_ascii=False) if extra else ''} | {l['text']}")
    return f"title: {s['title']}\nhook: {s['hook']}\nplot: {s['plot']}\n" + "\n".join(rows)


def _outline(p: dict) -> str:
    rows = [x.split("|", 3) for x in p["outline"]]
    return "\n".join(f"{n}. {w} | {v}{' (' + f + ')' if f else ''} | {what}" for n, (w, v, f, what) in enumerate(rows, 1))


def _follow_outline(s: dict, p: dict) -> None:
    """Speakers and pictures come from the outline; only the words, labels and faces are the AI's."""
    if len(s["lines"]) != len(p["outline"]):
        raise story.StoryError(f"write exactly {len(p['outline'])} lines, one for each number of the outline (you wrote {len(s['lines'])})")
    for l, x in zip(s["lines"], p["outline"]):
        l["who"], l["view"], flags, _ = x.split("|", 3)
        for k in ("win", "slip", "fail", "rain", "together", "hits", "step", "pose"):
            l.pop(k, None)
        for k in ("part", "at", "planks", "reveal", "n"):
            l.pop(k, None)
        for f in filter(None, flags.split(",")):
            k, v = f.split("=")
            l[k] = int(v) if v.isdigit() else v
    for v in ("push", "chain", "wall"):      # the thing keeps its name
        name = next((l["big"] for l in s["lines"] if l["view"] == v and l.get("big")), "")
        for l in s["lines"]:
            if l["view"] == v:
                l["big"] = name


def _prompt_mot(p: dict, used: str, problems: str) -> str:
    fix = f"\n\nYOUR LAST DRAFT WAS REJECTED. Keep what works, repair exactly this and return the complete script again: {problems}" if problems else ""
    quiet = p["format"]["id"] == "edit"
    return f"""You write 25-40 second stick man videos for the motivation channel Unstoppable Steps. They feel like a friend who is honest with you and a little funny. A stranger should stop scrolling, feel caught, laugh once, and then get up and do one small thing.

THE ONE IDEA (keep it exact):
{p['lesson']['name']}: {p['lesson']['fact']}

THIS EPISODE
HOW IT IS TOLD: {p['format']['how']}
Whose life this is about: {p['cast']}. Use one or two concrete details from that life, so it is not about 'goals' in general.
{'' if quiet else f"If Ruth pops out of something, it is: {p['place']}."}
The story must be different from all of these earlier episodes (different situation, different object, different turn, different last joke):
{used}

AN EXAMPLE THAT WORKS, told in a different way than this episode (who | view | spoken text). Match its level: every line answers the line before it, each line is something a person would really say, the joke comes from the situation, and a stranger can retell the story. Do NOT reuse its situation, objects, jokes or sentences:
{_example(p['format']['id'])}

HOW TO WORK: fill in "plan" first, in plain words: what he wants (one concrete thing), what he does instead, what Ruth or life points out, what small thing he does at the end. Then write EXACTLY these {len(p['outline'])} lines, in this order, one for each number. Who speaks and what we see is fixed; you write the words:
{_outline(p)}

RULES
- {'65-90' if quiet else '80-115'} words in total. Most lines 5-10 words, never more than 16. Every line is spoken English you would say to a friend.
- Line 1 makes a stranger stop: at most 8 words, specific, a bit uncomfortable or strange. "hook" is the on-screen headline, 2 to 4 words, makes people curious about THIS story (not "Bad bread" but "Bread versus Sam"), and is not the same as line 1.
- Show, don't preach. Say something true that people have not heard put this way. Concrete things (a guitar, a half-written email, one sock) beat big words. One picture idea runs through the whole video.
- Exactly one real joke or absurd moment, played completely straight. One turn nobody sees coming. The strongest line comes near the end, in plain words of at most 10 words.
- Forbidden: {CLICHES.replace('|', ', ').replace(',?', ',').replace('.?', ' ')}; "it's not X, it's Y" sentences; rhyming slogans; three-part lists of big nouns.
- Kind underneath: never shame anybody for their body, money, illness, tiredness or sadness. Never say pain should be ignored, that rest is weak, or that effort guarantees success. No medical advice. No statistics, studies, quotes or famous people. Nothing a viewer could get hurt by copying.
- No riddles or poetic metaphors that need thinking ("armor made of cheese"). Say the plain thing.
- Ruth is dry, short and fond of him. She never shouts and never says her own name. Sam is funny because he is so human. Nobody explains the joke.
- The viewer must be able to follow it heard once: what he wants, what stops him, what changes, what he does.
- big and items must match what is being said at that moment, and what we see must fit the words.
- "faces" for everyone visible. They react and change.
- "how" is an acting note ("quietly, caught out"). "pause" is the silence after the line in seconds: 0.2 for quick replies, 0.5-0.9 before the turn or after a heavy line.
- The last line is Ruth to the viewer (view bye): one small, doable thing for today that fits THIS story, with a dry smile. Max 10 words.

{GUIDE['mot']}

"title": max 60 characters, makes people curious, true. "plot": the story in one sentence, naming the object and the turn. "description": 2 plain sentences for YouTube. "tags": 5 words.{fix}"""


def prompt(brand: str, p: dict, problems: str = "") -> str:
    old = [x for x in _log() if x["brand"] == brand][-25:]
    used = "\n".join(f"- {x['title']}: {x.get('plot', '')}" for x in old) or "- (none yet)"
    names = ", ".join(sorted({n for x in old[-10:] for n in x.get("names", [])})) or "none"
    l = p["lesson"]
    if brand == "mot":
        return _prompt_mot(p, used, problems)
    head = ("You write 35-50 second animated psychology explainers for the channel Notice the Mind. The viewer must LEARN something real: what the effect is called, what it looks like in their own day, why the mind does it, how researchers found out, and what to do about it. A calm, dry, kind narrator explains to 'you' while simple stick people act it out. This is a tiny lesson, not a story: no plot between characters."
            if brand == "ntm" else
            "You write 30-40 second thrillers for CanPolymer, a Canadian plastic resin supplier. The viewers buy resin or run plants. Serious and tense, like a scene from a good film about business: short lines, subtext, a problem that gets worse, then the answer. No jokes, no cartoon talk, no slogans.")
    rules = """- {talk}
- Line 1 must make a stranger stop: conflict or a strange statement in at most 7 words. "hook" is the on-screen headline for the first seconds, max 5 words, and it must not repeat line 1.
- Use at least 6 different views and never the same view more than 2 times in a row. Change the place when the story moves.
- "how" is an acting note for the voice actor (e.g. "quietly, caught out"). "pause" is the silence after the line in seconds: 0.1 for quick replies, 0.6-0.9 right before a twist or after an awkward answer.
- Words and numbers on screen (big, items, hud, stamp) must agree with what is being said at that moment.
- PICTURE TEST for every line: with the sound off, would the picture alone show what this line says? Choose the shot whose picture IS the line, and put the line's own key words in big/items. A person just standing there, or a picture about the line before or after, fails.
- Write numbers as digits and units normally ($0.58, 230°C, 44,000 lb). The voice reads them correctly.
- The whole story must make sense to someone who hears it once with no explanation: who wants what, what goes wrong, what changes.
- Plain spoken English. No hashtags, no emoji, no "did you know", no greeting. Original characters, no real people or brands."""
    rules = rules.replace("{talk}", "10 to 14 lines, 95-125 words in total. Never more than 20 words in a line. Every picture shows exactly what is being explained at that moment." if brand == "ntm" else "10 to 14 lines, 70-115 words in total. Most lines are 2-9 words. Never more than 18 words in a line. People interrupt, hesitate and dodge. Show the problem through dialogue; nobody explains it like a teacher.")
    rules += ("""
- The narrator (narr) speaks 8 to 11 of the lines and at least 70% of all words. Full, plain sentences a 14-year-old understands. Order: the moment everybody knows, the name of the effect, why it happens, how we know (the study, only what is in the lesson), what to do.
- People (a, b) act it out and say at most 2 very short lines together. No conversation, no plot. The Brain has 1 or 2 short funny lines that illustrate the point and never interrupt the explanation.
- Be exact and modest: "tend to", "in one study", "can help". Never "always", "proves", "science says".
- Give "faces" for every two, solo, dream and split shot. Faces react: the listener is never just calm.
- Do not diagnose anyone and give no medical advice. State the idea exactly as in the lesson; do not add statistics, years or study results that are not in it.
- Second to last line: the narrator gives one small useful thing to do or ask yourself. The last line is one short joke by the Brain (view end).""" if brand == "ntm" else """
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
{l['name']}: {l['fact']}{' HOW WE KNOW: ' + l['study'] if l.get('study') else ''}

THIS EPISODE
HOW IT IS TOLD (this decides the structure and wins over the general rules): {p['format']['how']}
{('REQUIRED SHOTS (the video is rejected without them): ' + ', '.join(f'at least one line with view "{v}"' for v in p['format']['needs']) + chr(10)) if p['format'].get('needs') else ''}{'' if brand == 'ntm' else 'Plot idea, use it only where it fits: ' + p['shape'] + chr(10)}Opening: {p['opener']}
People: {'you, the viewer (a); other people only as a picture' if brand == 'ntm' else p['cast']}
Main place: {p['place']}
{"Explain the idea through ONE specific everyday moment viewers will recognise as their own, not a general lecture. A new picture every 3-4 seconds, and one aha moment where the reason clicks." if brand == "ntm" else """Combine these into ONE specific, surprising little story about something viewers have not seen in a video before. Something changes or gets worse every 3-4 seconds, and there is one turn nobody sees coming."""} The plot must be different from all of these earlier episodes (different situation, different object, different twist):
{used}
Do not use these first names: {names}

RULES
{rules}

{GUIDE[brand]}{CLIP_NOTE if brand == "cpf" and _has_footage() else ""}{chr(10) + chr(10) + NTM_EXAMPLE if brand == "ntm" else ""}

"title": max 60 characters, makes people curious, true. "plot": the story in one sentence. "description": 2 plain sentences for YouTube.{fix}"""


def _words(s: str) -> set[str]:
    stop = set("the a an and or of to in on for is it was with her his their at by he she they that this from but as who".split())
    return {w for w in re.findall(r"[a-z']{3,}", s.lower()) if w not in stop}


def hook_of(s: dict) -> str:
    """The opening the viewer hears or reads first: the hook field, else the first line."""
    if isinstance(s.get("words"), dict) and s["words"]:      # an Unstoppable Steps film: its first caption
        return str(next(iter(s["words"].values())))
    return str(s.get("hook") or (s.get("lines") or [{}])[0].get("text", ""))


def same_opening(brand: str, hook: str, title: str = "") -> str:
    """Owner 2026-12-29: never the same opening hook or title again, even in other words (word overlap with every
    earlier video of the channel). Techniques may repeat; the content may not."""
    h, t = _words(hook), _words(title)
    for x in _log()[-300:]:
        if x["brand"] != brand:
            continue
        oh, ot = set(x.get("hook_words", [])), set(x.get("title_words", []))
        if len(h) >= 3 and oh and len(h & oh) / len(h | oh) >= .6:
            return f"the opening is too close to the earlier video '{x['title']}'"
        if len(t) >= 3 and ot and len(t & ot) / len(t | ot) >= .7:
            return f"the title is too close to the earlier video '{x['title']}'"
    return ""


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
    if (near := too_close_to_breakout(brand, s.get("title", ""))):
        return f"the title is too close to someone else's video '{near}'"
    return same_opening(brand, hook_of(s), s.get("title", ""))


def _finish(s: dict, brand: str, p: dict, tries: int) -> dict:
    s.update(brand=brand, music=p["format"]["music"], theme=len([x for x in _log() if x["brand"] == brand]) % 5, ingredients={("outline" if k == "outline_id" else k): (v["id"] if isinstance(v, dict) else v) for k, v in p.items() if k != "outline"}, lesson=p["lesson"],
             summary=s.get("plot", ""), sources=[x for x in [p["lesson"]["source"]] if x], writer_tries=tries)
    try:                      # did the finished script use the shot-level research? measured, recorded with the script
        from .learning import shots
        if shots.directions(brand):
            s["shot_research_check"] = shots.check(brand, s)
    except Exception:  # noqa: BLE001
        pass
    return s


def _repair_note(base: dict, problems: str, brand: str, p: dict) -> str:
    """The rejected draft plus a numbered list of exactly what to change; everything else stays (owner, 2026-12-22: make every draft hit its mark)."""
    todo, e = [], base.get("editor") or {}
    for part in [x.strip() for x in re.split(r";\s*(?=line \d|only \d|\d+ words|the last|four shots|this format)", problems) if x.strip()]:
        todo.append(part)
    if e and e.get("pictures", 10) < A_MIN:
        weak = [f"line {i + 1}" for i, l in enumerate(base.get("lines", [])) if l.get("view") in ("two", "solo", "walk", "crowd") and not (l.get("items") or l.get("big"))]
        todo.append("PICTURES scored " + str(e["pictures"]) + "/10: go through every line and apply the PICTURE TEST; change view, big and items so the picture shows that exact line" + (f" (start with {', '.join(weak[:6])}, which show nothing specific)" if weak else ""))
    how = {"hook": "line 1 must be a strange true statement or a dare the viewer can try right now, at most 8 words",
           "surprise": "add one turn: let the viewer predict something (or show what everybody believes), then reveal the opposite, from the lesson's own finding",
           "fun": "give the Brain one line that is a real joke about this exact moment (it overreacts, takes it literally, or gets caught), and one moment where the viewer feels caught",
           "clear": "one idea per line in plain words; the order is: moment, name, why, how we know, what to do"}
    for k in ("hook", "surprise", "fun", "clear"):
        if e and e.get(k, 10) < A_MIN:
            todo.append(f"{k.upper()} scored {e[k]}/10: {how[k]}")
    if e.get("fix"):
        todo.append("the editor's advice: " + e["fix"])
    if "needs these shots" in problems:
        todo.append("add the missing shot as a NEW line where it fits the explanation; do not remove other lines")
    if problems.startswith("not accurate"):
        todo.append("rewrite only the sentences listed as not accurate so they say exactly what THE ONE IDEA says, nothing more")
    keep = {k: base[k] for k in ("title", "hook", "plot", "description", "tags", "people", "lines") if k in base}
    return ("\n\nTHE DRAFT TO FIX (it is close; keep its idea, title and every line that already works):\n" + json.dumps(keep, ensure_ascii=False)[:9000]
            + "\n\nCHANGE EXACTLY THESE THINGS, then return the complete corrected script:\n" + "\n".join(f"{i + 1}. {t}" for i, t in enumerate(dict.fromkeys(todo))))


def _marks(s: dict) -> int:
    e = s.get("editor") or {}
    return sum(e.get(k, 0) for k in ("hook", "surprise", "fun", "clear", "pictures"))


def write(brand: str, ask, seed: int | None = None, tries: int = 5, fmt: str = "") -> dict:
    """ask(request) -> text of the model's JSON reply. Returns a checked story; raises if none passes."""
    p, problems, draft, best = pick(brand, seed), "", "", None
    tries = 7 if brand == "mot" else 9 if brand == "ntm" else 7      # a draft is repaired up to 3 times before a fresh start
    base, fixes, base_problems = None, 0, ""
    if fmt:
        p["format"] = next(f for f in FORMATS[brand] if f["id"] == fmt)
    if brand == "mot":      # the outline of this format that was used longest ago
        used = [x.get("outline") for x in _log() if x["brand"] == brand]
        names = [f"{p['format']['id']}{i}" for i in range(len(OUTLINES[p["format"]["id"]]))]
        p["outline_id"] = min(names, key=lambda n: max((i for i, u in enumerate(used) if u == n), default=-1))
        p["outline"] = OUTLINES[p["format"]["id"]][int(p["outline_id"][-1])]
    for n in range(tries):
        if brand != "mot":
            draft = _repair_note(base, base_problems, brand, p) if base and problems else ""
        raw = ask({"contents": [{"parts": [{"text": prompt(brand, p, "" if draft and brand != "mot" else problems) + brief_text(p) + _working(brand) + draft}]}],
                   "generationConfig": {"responseMimeType": "application/json", "responseSchema": _schema(brand), "temperature": 1.0 if not problems else .5 if draft else .7}})
        try:
            s = json.loads(raw)
            s["slug"] = s.get("slug") or s["title"]
            if brand == "cpf":
                s["facts"] = list(s.get("facts") or []) + [p["lesson"]["fact"]]
            if brand == "mot":
                _follow_outline(s, p)
                prepare_mot(s, p)
            s = story.validate(s, brand)
            missing = [v for v in p["format"]["needs"] if v not in [l["view"] for l in s["lines"]]]
            if "quiz" in p["format"]["needs"]:
                picks = [l["pick"] for l in s["lines"] if l["view"] == "quiz"]
                if not (picks and picks[0] == 0 and any(picks[1:])):
                    missing.append("quiz first with pick 0 and later with the answer in pick")
            problems = f"this format needs these shots: {', '.join(missing)}" if missing else (teaches(s) if brand == "ntm" else "") or too_similar(s, brand) or (copied(s, p) if brand == "mot" else "") or critic(s, brand, p, ask)
            e = s.get("editor") or {}      # a script that is as good as the hand-made ones is kept in reserve
            if brand == "mot" and problems.startswith("the editor scored") and min(e[k] for k in ("hook", "surprise", "fun", "clear")) >= MOT_OK[0] and e["sum"] >= MOT_OK[1] and e["sum"] > (best or {}).get("editor", {}).get("sum", 0):
                best = s
            if problems and best and n == tries - 1:
                s, problems = best, ""
        except (story.StoryError, KeyError, TypeError, ValueError, AttributeError) as e:
            problems = str(e)[:600]
            s = _maybe(raw)
        if brand != "mot" and problems:      # repair the best draft so far; start fresh only when it is a copy, unreadable, or 3 repairs did not get there
            got = s if isinstance(s, dict) and isinstance(s.get("lines"), list) else None
            if got and (base is None or not got.get("editor") and not base.get("editor") or _marks(got) >= _marks(base)):
                base, base_problems = got, problems      # the best-scoring draft so far, with its own problems
            fixes = fixes + 1 if draft else 0
            if "too close" in problems or base is None or fixes >= 4:
                base, fixes = None, 0
        if brand == "mot" and problems and "too close" not in problems:
            draft = f"\n\nTHE REJECTED DRAFT:\n{raw[:7000]}" if n % 3 != 2 else ""      # every third time a completely fresh start
        if not problems:
            return _finish(s, brand, p, n + 1)
        print(f"{brand} story try {n + 1}: {problems}", flush=True)
        if brand == "mot" and isinstance(s := _maybe(raw), dict):
            print("   draft: " + " / ".join(f"{l.get('who')}: {l.get('text')}" for l in s.get("lines") or []), flush=True)
    if best:
        return _finish(best, brand, p, tries)
    raise story.StoryError(f"no good {brand} story after {tries} tries: {problems}")


def prepare_mot(s: dict, p: dict) -> None:
    """Turn the writer's plain labels into what the stick man pictures need, and refuse tired slogans."""
    s["people"] = {"a": {"name": "Sam", "voice": "mot_young"}, "b": {"name": "Ruth", "voice": "mot_coach"}}
    s["hook"] = " ".join(str(s.get("hook") or "").split()).strip(" .")
    if not 1 <= len(s["hook"].split()) <= 4:      # never cut a headline in half
        raise story.StoryError(f"hook must be 2 to 4 words, yours is '{s['hook']}'")
    text, seen = " ".join([s["title"], s["hook"]] + [str(l.get("text", "")) for l in s["lines"]]), False
    if m := re.search(CLICHES, text.lower()):
        raise story.StoryError(f"it uses the tired phrase '{m[0]}'; say it in a fresh, concrete way")
    if m := re.search(r"\b(\d+ ?%|percent|studies|scientists|research(ers)?)\b", text.lower()):
        raise story.StoryError(f"it mentions '{m[0]}'; no statistics or studies")
    if m := re.search(r"\b(president|administration|obama|trump|biden|clinton|politic\w*|election|church|religio\w*)\b", text.lower()):
        raise story.StoryError(f"leave out '{m[0]}': no politics, religion or real people")
    if m := re.search(UNSAFE, text.lower()):
        raise story.StoryError(f"leave out '{m[0]}': use something harmless and kind")
    last = s["lines"][-1]
    if last.get("who") != "b":
        raise story.StoryError("the last line must be spoken by Ruth (b) to the viewer, view bye")
    for n, l in enumerate(s["lines"]):
        v, final = l.get("view"), l is last
        if final:
            l["view"] = v = "bye"
        elif v in ("bye", "end"):
            l["view"] = v = "coach" if l.get("who") == "b" else "stairs"
        if v == "pop" and seen:
            l["view"] = v = "two"
        if v == "pop":
            l["who"], l["from"] = "b", l.get("hide") if l.get("hide") in HIDES else p["place"] if p["place"] in HIDES else "box"
        if v in ("two", "run") and not seen and l.get("who") != "b" and v == "two":      # nobody meets the coach before she turns up
            l["view"] = v = "close"
        if l.get("who") == "b" and v in ("alone", "bed", "getup", "fall", "crowd", "desk", "lift"):      # whoever speaks is in the picture
            l["view"] = v = "two" if seen else "close"
        if v == "close":
            l["focus"] = "b" if l.get("who") == "b" else "a"
        if v == "coach":
            l["col"], l["who"] = n % 4, l["who"]
        l["with"] = 1 if v == "run" and l.get("together") and seen else 0
        seen = seen or l.get("who") == "b" or v == "coach"
        words = str(l.get("big") or "").strip(" .!").split()
        l["big"] = " ".join(words[:1 if v in ("push", "chain", "wall", "count") else 2])
        if v == "coach" and l["big"].lower() not in re.sub(r"[^a-z' ]", "", l["text"].lower()):      # only words she really says, in her order
            l["big"] = max(re.findall(r"[A-Za-z']+", l["text"]), key=len)
        if v == "bed":      # the clock agrees with the sentence
            hour = re.search(r"\b(one|two|three|four|five|six|seven|ten|eleven|[1-9]|1[01]) ?a\.?m", l["text"].lower())
            names = dict(one=1, two=2, three=3, four=4, five=5, six=6, seven=7, ten=10, eleven=11)
            l["time"] = f"{names.get(hour[1], hour[1])}:00" if hour else "3:00" if "midnight" in l["text"].lower() else "5:30"
        if v in ("stairs", "alone", "two", "close", "bed", "desk", "getup", "run", "fall", "pop", "summit", "crowd", "lift", "bye", "seed", "hill", "lamp", "door", "bridge"):
            l["big"] = ""
        if v in ("push", "chain", "wall") and not l["big"]:
            l["big"] = next((x["big"] for x in reversed(s["lines"][:n]) if x.get("big") and x.get("view") in ("push", "chain", "wall")), "Later")
        l["items"] = [" ".join(str(x).split()[:3]) for x in (l.get("items") or [])][:3] if v in ("words", "crowd") else []
        if v == "words":
            said = set(re.findall(r"[a-z']+", l["text"].lower()))
            if len(l["items"]) < 2 or not all(set(re.findall(r"[a-z']+", x.lower())) <= said for x in l["items"]):
                l["view"], l["items"] = "stairs", []
        if v == "crowd" and len(l["items"]) < 2:
            l["items"] = ["Ha ha", "Told you"]
        if v == "count":
            a, b = int(l.get("start") or 1), int(l.get("stop") or 0)
            if b <= a:
                l["view"], l["big"] = "run", ""      # no numbers to show: he simply keeps running
            else:
                l.update({"from": a, "to": min(b, 9999), "big": l["big"] or "Day"})
        if v == "wall":
            l["hits"] = min(3, max(1, int(l.get("hits") or 2)))
            if l.get("win"):
                l["pause"] = max(.7, float(l.get("pause") or 0))
        if v == "chain" and l.get("win"):
            l["pause"] = max(.5, float(l.get("pause") or 0))
        if v == "fall":
            l["pause"] = max(.6, float(l.get("pause") or 0))
        l["n"] = max(1, int(l.get("step") or 1)) if v == "stairs" and l.get("step") else None
        if v == "lift" and l.get("fail"):
            l.setdefault("faces", {})["a"] = "panic"
        if l.get("pose") and (v not in ("alone", "crowd", "close", "summit", "getup") or (v == "close" and l["pose"] in ("sit", "stand"))):
            l["pose"] = ""
        for k in ("hide", "step", "start", "stop", "together"):
            l.pop(k, None)
    s.update(dawn=1, brand="mot")


def _maybe(raw: str):
    try:
        return json.loads(raw)
    except ValueError:
        return None


# The same editor gives the five hand-made scripts 24 to 27 points (measured 2026-12-18), so that is what good looks like.
MOT_GOOD, MOT_OK = (7, 28), (7, 28)      # owner 2026-12-23: never below 7/10 on any mark (was 6 / 4)


def copied(s: dict, p: dict) -> str:
    """No line may repeat the outline's instruction, and no five words in a row may come from an earlier episode."""
    w = lambda t: re.findall(r"[a-z']+", t.lower())
    for l, x in zip(s["lines"], p["outline"]):
        a, b = w(l["text"]), set(w(x.split("|", 3)[3]))
        if len(a) >= 4 and sum(q in b for q in a) / len(a) >= .9:
            return f"'{l['text']}' only repeats the instruction; write what is really said there"
    old = set()
    for f in list((ROOT / "brand" / "story" / "samples-mot").glob("stick-*.json")) + list((ROOT / "topics" / "story-stock" / "mot").glob("*.json")):
        for l in json.loads(f.read_text(encoding="utf-8"))["lines"]:
            a = w(l["text"])
            old |= {tuple(a[i:i + 5]) for i in range(len(a) - 4)}
    for l in s["lines"]:
        a = w(l["text"])
        for i in range(len(a) - 4):
            if tuple(a[i:i + 5]) in old:
                return f"'{l['text']}' is too close to a line in an earlier episode; say something of this story's own"
    return ""


def critic_mot(s: dict, p: dict, ask) -> str:
    score = {"type": "INTEGER"}
    script = "\n".join(f"{ {'a': 'Sam', 'b': 'Ruth'}.get(l['who'], 'Narrator')}: {l['text']}   [picture: {l['view']} {l.get('big') or ''} {' / '.join(l['items'])}]" for l in s["lines"])
    raw = ask({"contents": [{"parts": [{"text": f"""You are the toughest editor of a stick man comedy-motivation channel. The audience is a tired person in bed, scrolling, who rolls their eyes at slogans but sends friends a video that feels true. Judge this 30-second script. 5 is average, 8 is something you would send to a friend.

THE IDEA IT SHOULD LEAVE BEHIND: {p['lesson']['name']}. {p['lesson']['fact']}
HOOK ON SCREEN: {s.get('hook', '')}
SCRIPT:
{script}

First "retell": retell the story in one plain sentence (what Sam wants, what goes wrong, what he does in the end). If you cannot, clear is at most 4.
"nonsense": quote every line that does not follow from the line before it, that nobody would say out loud, or that needs a second thought to understand. Absurd situations (a coach in a box, talking rocks, a wall called Monday) are fine. Empty if none.
"harm": quote every line that shames people, calls rest weak, tells people to ignore pain or illness, promises that effort guarantees success, or shows something dangerous to copy. Jokes and exaggeration are not harm. Empty if none.
Scores 1-10: hook (stops a stranger in 2 seconds), surprise (a turn they did not see coming), fun (a real laugh or a real lump in the throat; a poster slogan is at most 4), clear (understood when heard once). "fix" = the two most useful changes, concrete, max 40 words."""}]}],
               "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": ["retell", "nonsense", "harm", "hook", "surprise", "fun", "clear", "fix"], "propertyOrdering": ["retell", "nonsense", "harm", "hook", "surprise", "fun", "clear", "fix"],
                   "properties": {"retell": STR, "nonsense": LIST, "harm": LIST, "hook": score, "surprise": score, "fun": score, "clear": score, "fix": STR}}}})
    r = json.loads(raw)
    marks = {k: int(r[k]) for k in ("hook", "surprise", "fun", "clear")}
    odd, harm = ([str(x) for x in r.get(k) or [] if len(str(x).strip()) > 5] for k in ("nonsense", "harm"))
    s["editor"] = {**marks, "fix": str(r.get("fix", ""))[:300], "retell": str(r.get("retell", ""))[:300]}
    if harm:
        return "unkind or unsafe, remove: " + "; ".join(harm)[:300]
    if len(odd) > 2:
        return "these lines make no sense where they stand, replace them with plain lines that answer the line before: " + "; ".join(odd)[:400]
    s["editor"]["sum"] = sum(marks.values())
    if min(marks.values()) < MOT_GOOD[0] or sum(marks.values()) < MOT_GOOD[1]:
        return f"the editor scored it {marks}. {s['editor']['fix']}"
    return ""


A_MIN, A_SUM = 7, 35      # A+ = 7/10 or more on every mark (owner, 2026-12-22); the deck covers a day when no draft gets there


TEACH = 'This is an explainer: the viewer must be able to name the effect, say why it happens and what to do about it afterwards. If one of these is missing, or if it is mostly a story with characters, clear is at most 4. For fun, count interest: the feeling of being caught or an aha moment, plus a smile.\n\n'


def teaches(s: dict) -> str:
    """Notice the Mind explains; it is not a sitcom (owner's rule, 2026-12-20)."""
    words = {w: sum(len(l['text'].split()) for l in s['lines'] if l['who'] == w) for w in {l['who'] for l in s['lines']}}
    share = words.get('narr', 0) / max(1, sum(words.values()))
    return '' if share >= .65 else f'the narrator says only {share:.0%} of the words; this must be an explanation, so at least 70%'


def shown(l: dict, s: dict) -> str:
    """What the viewer actually SEES on a line, in words, so the editor judges the real picture (it only saw 'solo' before)."""
    if l.get("view") not in ("two", "solo", "brain", "walk", "crowd", "bed", "dream", "wild", "end", "head"):
        return f"{l['view']} {l.get('big') or ''} {' / '.join(l.get('items') or [])}".strip()
    f = l.get("faces") or {}
    who = l.get("focus") or "a"
    place = (l.get("place") or "").replace("_", " ")
    x = {"two": f"both people together in the {place}, a looks {f.get('a', 'calm')}, b looks {f.get('b', 'calm')}",
         "solo": f"close-up of {who} in the {place}, looking {f.get(who, 'calm')}",
         "brain": f"the pink cartoon Brain in its {place or 'control room'}{', wearing a ' + l['hat'] + ' hat' if l.get('hat') not in (None, 'none') else ''}, looking {f.get('brain', 'excited')}",
         "walk": f"{'both people walk' if l.get('alone') is False else 'the hero walks'} through the {place}",
         "crowd": "a crowd of people all staring at the hero" + (" (then nobody cares)" if l.get("big") == "ignore" else ""),
         "bed": "the hero lies awake in bed at night, thoughts above the pillow",
         "dream": "a thought bubble: what the hero imagines",
         "wild": "the hero seen through leaves like a nature documentary, with a species name card",
         "end": f"the Brain's last joke{', holding a ' + l['prop'] if l.get('prop') else ''}",
         "head": "a head seen from the side with the Brain working inside it, notes lighting up"}[l["view"]]
    words = f"{l.get('big') or ''} {' / '.join(l.get('items') or [])}".strip()
    return x + (f"; on screen: {words}" if words else "")


def critic(s: dict, brand: str, p: dict, ask) -> str:
    """A second, separate AI call reads the script like a bored viewer and a strict expert. Empty text = good enough."""
    if brand == "mot":
        return critic_mot(s, p, ask)
    score = {"type": "INTEGER"}
    script = "\n".join((f"{l['who']}: {l['text']}   [picture: {shown(l, s)}]" if brand == "ntm" else f"{l['who']}: {l['text']}   [on screen: {l['view']} {l.get('big') or ''} {' / '.join(l['items'])} {(l.get('hud') or {}).get('head') or ''} {(l.get('hud') or {}).get('value') or ''} {l.get('stamp') or ''} {l.get('value') or ''}]") for l in s["lines"])
    who = "someone who scrolls on their phone and loves learning how their own mind works" if brand == "ntm" else "a resin buyer with 20 years in plastics who scrolls past anything fake"
    raw = ask({"contents": [{"parts": [{"text": f"""You are a hard-to-please short video editor. Audience: {who}. Judge this 30-second script. Be strict: 5 is average, 8 is something you would send to a friend.

THE FACT IT MUST TEACH (checked, correct): {p['lesson']['fact']} {p['lesson'].get('study', '')}
HOOK ON SCREEN: {s.get('hook', '')}
SCRIPT:
{script}

{TEACH if brand == 'ntm' else ''}Score 1-10 for an A+ standard (8 = as good as the best channels of this kind): hook (would they stop in the first 2 seconds?), surprise (is there a turn they did not see coming?), fun (laugh or real tension), clear (does it make sense heard once?), pictures (does what is [on screen] on every line show what that line says, never a vague or unrelated picture?). "wrong" = only statements an expert would call FALSE: they contradict the fact, or invent a cause, number, test condition or study result that is not in it, or give an effect a made-up name. NOT wrong: the fact said in other words, a hedged summary ("in one study", "tend to", "can help"), a question to the viewer, an everyday example scene, the viewer being addressed as "you", jokes and obvious exaggeration by the cartoon Brain, invented example prices and quantities. When unsure, it is not wrong. Leave "wrong" empty if there is none. "fix" = the two most useful changes, concrete, max 40 words."""}]}],
               "generationConfig": {"responseMimeType": "application/json", "temperature": .2, "responseSchema": {"type": "OBJECT", "required": ["hook", "surprise", "fun", "clear", "pictures", "wrong", "fix"],
                   "properties": {"hook": score, "surprise": score, "fun": score, "clear": score, "pictures": score, "wrong": LIST, "fix": STR}}}})
    r = json.loads(raw)
    marks = {k: int(r[k]) for k in ("hook", "surprise", "fun", "clear", "pictures")}
    s["editor"] = {**marks, "fix": str(r.get("fix", ""))[:300]}
    wrong = [str(x) for x in r.get("wrong") or [] if str(x).strip()]
    if wrong:
        return "not accurate: " + "; ".join(wrong)[:400]
    if min(marks.values()) < A_MIN or sum(marks.values()) < A_SUM:      # A+ standard (was 6 / 27 of 40 before 2026-12-20)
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
                "names": [v.get("name", "") for v in s["people"].values()], "plot_words": sorted(_words(s.get("plot", ""))), "text_words": sorted(_words(" ".join(l["text"] for l in s["lines"]))),
                "hook_words": sorted(_words(hook_of(s))), "title_words": sorted(_words(s.get("title", "")))})
    LOG.write_text(json.dumps(log[-400:], indent=0), encoding="utf-8")

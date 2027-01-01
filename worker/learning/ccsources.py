"""Creative Commons reference videos for every channel, studied frame by frame and by ear.

Owner 2026-12-31: research high-performing Creative Commons videos for ALL channels; each channel its own categories,
library and recommendations; animated AND live-action; popularity first (CC alone is not enough); learn from real
storytelling, not public-domain or stock footage; tell original uploads from re-uploads; authorised downloads only;
delete the media after analysis.

SOURCES (each checked; why the others are not used is in SOURCES_CONSIDERED):
- Wikimedia Commons: every file's licence is checked by the Commons community (YouTube / Vimeo / Flickr imports go
  through licence review). Popularity = official plays in the last 12 months (Wikimedia mediarequests API).
- Internet Archive, trusted original publishers only (NASA, Prelinger, Blender Foundation open movies): an Archive
  uploader's own licence field is never trusted (TV cartoons marked "CC" were found there). Popularity = downloads.
- YouTube is never a download source, even for CC videos (its Terms forbid downloading; the licence is the
  creator's permission, not YouTube's).
LICENCES: CC BY, CC BY-SA, CC0, public domain. Non-commercial (NC) licences are left out: these channels are a
business, and downloading for a business's research is not clearly non-commercial (owner can decide otherwise).
WHAT IS KEPT: measured techniques only (pace, cuts, colour, sound mix, captions, hook timing). Never another creator's
words, footage, music, characters or voice. Video, audio, frames and transcripts are deleted right after analysis.
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

UA = {"User-Agent": "shorts-factory-research/1.0 (free Creative Commons video study)"}
IA = "https://archive.org"
COMMONS = "https://commons.wikimedia.org/w/api.php"
PLAYS = "https://wikimedia.org/api/rest_v1/metrics/mediarequests/per-file/all-referers/user"
MAX_MB, MAX_S, MIN_S = 250, 20 * 60, 15
MAX_TMP_MB = 600              # temporary storage per video (download + frames + transcripts), checked and then wiped
MIN_FREE_DISK_MB = 2000       # never fill the laptop's disk
GENERIC = {"explained", "explain", "process", "film", "films", "short", "animation", "animated", "how", "works",
           "made", "what", "documentary", "for", "kids", "children", "computer", "the", "and", "video", "cartoon"}
MIN_POP = {"commons": 2000, "ia": 5000}        # plays in 12 months / all-time downloads: below this it is not "high-performing"
FREE = re.compile(r"\b(cc0|cc[ -]?by(?:[ -]sa)?(?:[ -][\d.]+)?|public domain|pd[- ]|no restrictions)\b", re.I)
NOT_FREE = re.compile(r"\bnc\b|\bnd\b|non-?commercial|no ?deriv|fair use|all rights reserved", re.I)
REUPLOAD = re.compile(r"re-?upload|full episode|compilation|credit(s)? to|not mine|no copyright intended|fan ?edit|\bamv\b|"
                      r"\bripped\b|\bofficial (video|trailer)\b|\bS\d\dE\d\d\b", re.I)
FOOTAGE = re.compile(r"\bb-?roll\b|stock footage|raw footage|webcam|surveillance|dashcam|\bclip \d+\b|timelapse|time-lapse|"
                     r"screen ?recording|test (card|pattern)", re.I)
BLENDER = ("Big Buck Bunny", "Sintel", "Tears of Steel", "Elephants Dream", "Caminandes", "Spring", "Cosmos Laundromat",
           "Agent 327", "Hero", "Coffee Run", "Sprite Fright", "Charge", "Wing It")
TRUSTED_IA = {"nasa": "public domain (US government work, NASA)", "prelinger": "public domain (Prelinger Archives)"}

# Each channel: its OWN categories. No Commons search word and no film is shared between channels (tests check it).
# Animated and live-action both, aimed at narrated / edited / scored videos, not footage.
CATEGORIES = {
    "ntm": {"commons": ["body language explained", "persuasion psychology", "social psychology experiment", "manipulation tactics",
                        "nonverbal communication", "cognitive bias explained", "confidence psychology"], "ia": []},
    "lab": {"commons": ["psychology animation", "habit formation science", "how memory works", "neuroscience explained",
                        "sleep science", "emotions explained"], "ia": []},
    "tmrw": {"commons": ["future technology explained", "robot documentary", "spaceflight animation", "Mars mission explained",
                         "artificial intelligence explained"],
             "ia": ["collection:(nasa) AND mediatype:movies AND title:(explained OR animation OR ScienceCasts OR \"what is\" OR how OR why)"]},
    "cpf": {"commons": ["injection molding process", "plastic extrusion process", "how plastic is made", "plastic recycling process",
                        "polymer chemistry explained"],
            "ia": ["collection:(prelinger) AND mediatype:movies AND title:(plastic OR plastics OR polyethylene OR nylon OR polymer)"]},
    "mot": {"commons": ["animated short film", "inspirational short film", "marathon documentary", "mountaineering film"],
            "ia": ["mediatype:movies AND NOT collection:(prelinger) AND title:(Spring OR Hero OR \"Cosmos Laundromat\" OR \"Coffee Run\" OR Charge)"],
            "films": ["Spring", "Hero", "Cosmos Laundromat", "Coffee Run", "Charge"]},
    "orbit": {"commons": ["3D animated short", "space cartoon for kids", "computer animated film children"],
              "ia": ["mediatype:movies AND NOT collection:(prelinger) AND title:(\"Sprite Fright\" OR \"Agent 327\" OR \"Wing It\")"],
              "films": ["Sprite Fright", "Agent 327", "Wing It"]},
    "acorn": {"commons": ["cartoon animals", "2D animation for preschool", "animated short animals"],
              "ia": ["mediatype:movies AND NOT collection:(prelinger) AND title:(\"Big Buck Bunny\" OR Caminandes)"],
              "films": ["Big Buck Bunny", "Caminandes"]},
}

SOURCES_CONSIDERED = {
    "Wikimedia Commons": "used - community licence review, official play counts, direct downloads",
    "Internet Archive (NASA, Prelinger, Blender)": "used - trusted original publishers, download counts",
    "Internet Archive (other uploaders)": "not used - uploader-declared licences are unreliable (TV shows marked CC found)",
    "YouTube Creative Commons": "not a download source - YouTube's Terms forbid downloading; its public numbers come from the daily research",
    "Vimeo Creative Commons": "possible later - needs a free Vimeo developer token from the owner, and only videos whose creator enabled downloads",
    "PeerTube": "not used - licences are uploader-declared with no review",
    "Pexels / Pixabay / Mixkit": "not used - stock footage, not storytelling (owner's rule)",
    "TED, TED-Ed, Khan Academy, Crash Course, MIT OCW": "not used - non-commercial (NC) licences; owner can approve analysis-only use",
}


TRANSIENT = re.compile(r"429|too many requests|timed out|temporar|50[234]|busy", re.I)      # retry later, never a permanent skip


def _get(url: str, timeout: int = 40) -> dict:
    time.sleep(1.5)            # polite pace: Wikimedia answers 429 "Too Many Requests" to fast clients
    for n in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read())
        except Exception as e:  # noqa: BLE001
            if n == 2 or not TRANSIENT.search(str(e)):
                raise
            time.sleep(20 * (n + 1))


def plays(file_url: str) -> int | None:
    """Official plays of a Commons file in the last 12 months (Wikimedia mediarequests)."""
    try:
        path = urllib.parse.quote(urllib.parse.unquote(urllib.parse.urlparse(file_url).path), safe="")
        end = date.today().replace(day=1) - timedelta(days=1)
        start = (end - timedelta(days=365)).replace(day=1)
        r = _get(f"{PLAYS}/{path}/monthly/{start:%Y%m%d}/{end:%Y%m%d}")
        return sum(x["requests"] for x in r.get("items", []))
    except Exception:  # noqa: BLE001
        return None


def origin_ia(meta: dict) -> tuple[str | None, str | None]:
    """-> (licence, origin) for a trusted original publisher on the Internet Archive, else (None, why not)."""
    m = meta.get("metadata", {})
    coll = m.get("collection") or []
    coll = [coll] if isinstance(coll, str) else coll
    lic, title = str(m.get("licenseurl") or ""), str(m.get("title") or "")
    if REUPLOAD.search(title):
        return None, "looks like a re-upload"
    if lic and NOT_FREE.search(lic.replace("/", " ").replace("-", " ")):       # even a trusted publisher's NC / ND item is refused
        return None, f"licence not usable ({lic})"
    for k, v in TRUSTED_IA.items():
        if k in coll:
            return (lic or v), f"original publisher ({k})"
    if any(t.lower() in title.lower() for t in BLENDER) and "creativecommons.org/licenses/by/" in lic and "-nc" not in lic:
        mirror = "blender" not in str(m.get("uploader") or m.get("creator") or "").lower()
        return lic, ("Blender Foundation open movie (CC BY)" + ("; Archive copy by another uploader, which the licence allows" if mirror else ", uploaded by Blender"))
    return None, "uploader is not a trusted original publisher"


def relevant(word: str, *texts: str) -> bool:
    """The file must really be about the channel's category: its meaningful words in the title, description or
    Commons categories (a search hit on unrelated description text, e.g. a music video for 'psychology', is refused).
    Tightened 2027-01-01: every meaningful word must be there (two-word categories), or 2 of 3 for longer ones - one
    common word such as 'body' no longer lets a drug-education video into 'body language'."""
    keys = [w for w in re.findall(r"[a-z]{3,}", word.lower()) if w not in GENERIC]
    if not keys:
        return True
    hay = re.sub(r"mould", "mold", re.sub(r"colour", "color", " ".join(texts).lower()))      # British spellings match too
    hits = sum(1 for k in keys if re.search(r"\b" + re.escape(k[:-1] if len(k) > 5 else k), hay))
    return hits >= (len(keys) if len(keys) <= 2 else -(-len(keys) * 2 // 3))


# What each channel is about: at least one of these must be in the TITLE or the Commons CATEGORIES (a description
# mentions many things; the title and categories say what the video is). Stems, matched at a word start.
CORE = {
    "ntm": ["psycholog", "body language", "nonverbal", "non-verbal", "persua", "manipulat", "bias", "emotion", "behavio", "social",
            "mind", "confiden", "gaslight", "narcissis", "relationship", "communicat", "perception", "liar", "lying", "decision"],
    "lab": ["psycholog", "brain", "neuro", "memor", "habit", "sleep", "emotion", "mind", "cogniti", "behavio", "trauma", "anxiety",
            "bias", "decision", "attract", "friend", "mental"],
    "tmrw": ["future", "technolog", "robot", "space", "mars", "rocket", "artificial intelligence", "industrial revolution", "innovation",
             "automation", "satellite", "spaceflight", "energy", "housing", "city", "cities", "transport", "nasa"],
    "cpf": ["plastic", "polymer", "resin", "injection mo", "extru", "recycl", "pellet", "polyethylene", "polypropylene", "pvc", "nylon",
            "moulding", "molding", "packaging"],
    "mot": ["climb", "marathon", "mountain", "runner", "running", "inspir", "motivat", "athlet", "journey", "summit", "endurance",
            "short film", "animated short"],
    "orbit": ["space", "planet", "rocket", "astronaut", "star", "moon", "orbit", "galaxy", "3d animat", "computer animat", "cgi"],
    "acorn": ["animal", "bunny", "rabbit", "bear", "fox", "squirrel", "owl", "duck", "cat", "dog", "puppy", "kitten", "bird", "parrot",
              "mouse", "hedgehog", "farm", "forest", "preschool", "nursery", "toddler"],
}
# Never a reference for these channels, whatever the search matched (drug education, coding tutorials, fashion adverts).
OFF_NICHE = re.compile(r"\b(drugslab|drugs?|cocaine|mdma|lsd|2c-b|thc|weed|cannabis|peyote|mescaline|ketamine|modafinil|temazepam|"
                       r"html|javascript|programming|coding tutorial|campaign|fashion|advert|commercial)\b", re.I)
KIDS = {"orbit", "acorn"}
# Preschool suitability (ages 2-5). A red flag anywhere in the title, description or categories refuses the video.
KIDS_RED = re.compile(r"\b(violen\w*|war|wartime|blackout|world war|propaganda|nazi\w*|gun\w*|weapon\w*|shoot\w*|kill\w*|murder\w*|"
                      r"death|dead|dies?|blood\w*|gore|horror|scary|terrif\w*|torment\w*|atormentad\w*|zombie\w*|demon\w*|"
                      r"police|acab|prison|crime|drugs?|alcohol|beer|wine|drunk\w*|smok\w*|cigar\w*|sex\w*|nud\w*|adult|mature|"
                      r"racis\w*|minstrel|blackface|stereotyp\w*|bully\w*|fight\w*|bomb\w*|abuse\w*|suicid\w*)\b", re.I)
# ...and it must say who it is for: an explicit children's / family audience (or be one of the named open films).
KIDS_OK = re.compile(r"\b(preschool\w*|pre-school|toddler\w*|nursery|kids?|children\w*|child|baby|babies|family|families|"
                     r"all ages|educational|learning|lullab\w*|rhymes?)\b", re.I)
OLD_CARTOON = re.compile(r"\b(19[0-5]\d)\b")      # before 1960: common racial and violent stereotypes - never automatic for a kids' channel
BRAND_OF = {w: b for b, v in CATEGORIES.items() for w in v["commons"]}


def suitable(brand: str, title: str, desc: str, cats: str) -> str | None:
    """None when the video may be studied for this channel, else the reason it may not. Text checks only: they cannot
    see the pictures, so a kids' reference that passes is 'provisionally suitable', never 'verified safe'."""
    head, all_ = f"{title} {cats}".lower(), f"{title} {desc} {cats}"
    if OFF_NICHE.search(f"{title} {cats}"):
        return "off-niche subject (drugs, coding, advertising)"
    film = any(f.lower() in title.lower() for f in CATEGORIES.get(brand, {}).get("films", []))      # the named open films
    core = CORE.get(brand)
    if core and not film and not any(re.search(r"\b" + re.escape(k), head) for k in core):
        return "title and categories are not about this channel's subject"
    if brand in KIDS:
        m = KIDS_RED.search(all_)
        if m:
            return f"not suitable for young children ('{m.group(0)}' in its text)"
        if OLD_CARTOON.search(f"{title} {cats}"):
            return "cartoon from before 1960 - needs a human look before any kids' channel studies it"
        if not KIDS_OK.search(all_) and not film:
            return "does not say it is made for children or families"
    return None


def origin_commons(em: dict, title: str) -> tuple[str | None, str | None]:
    """-> (licence, origin) when Commons shows the licence is free and the upload is the creator's own or reviewed."""
    lic = str((em.get("LicenseShortName") or {}).get("value") or "")
    credit = re.sub(r"<[^>]+>", " ", str((em.get("Credit") or {}).get("value") or ""))
    artist = html.unescape(re.sub(r"<[^>]+>", " ", str((em.get("Artist") or {}).get("value") or ""))).strip()
    cats = str((em.get("Categories") or {}).get("value") or "")
    if not FREE.search(lic) or NOT_FREE.search(lic):
        return None, f"licence not usable ({lic or 'none'})"
    if REUPLOAD.search(title) or REUPLOAD.search(credit):
        return None, "looks like a re-upload"
    if FOOTAGE.search(title) or re.search(r"stock footage|b-roll", cats, re.I):
        return None, "footage, not a story"
    if re.search(r"\bown work\b", credit, re.I):
        return lic, f"original creator's own upload ({artist[:60] or 'uploader'})"
    if re.search(r"license review|reviewed by|LicenseReview", cats + credit, re.I):
        return lic, f"licence-reviewed import of {artist[:60] or 'the creator'}'s upload"
    if artist and re.search(r"https?://|youtube|vimeo|flickr", str((em.get("Credit") or {}).get("value") or ""), re.I):
        return lic, f"attributed to the named creator ({artist[:60]}), source linked"
    return None, "creator and source not shown - originality cannot be checked"


def _free_ram_mb():
    try:
        import psutil
        return int(psutil.virtual_memory().available / 1e6)
    except Exception:  # noqa: BLE001
        return None


def _count(vals) -> dict:
    out = {}
    for v in vals:
        k = str(v).split(" (")[0]
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


class _Monitor:
    """Watches memory each second while a video is analysed: peak memory of research (this process + WatchReel/FFmpeg),
    lowest free memory. Too little free memory or local video production -> WatchReel/FFmpeg are PAUSED (suspended) and
    resumed automatically; research over its limit, almost no memory left, or paused too long -> they are stopped, the
    memory is freed and the video goes to the retry queue."""
    def __init__(self):
        self.peak, self.low, self._on, self._t, self.stopped, self.paused_s = 0, None, False, None, None, 0

    def start(self):
        try:
            import psutil
            import threading
        except Exception:  # noqa: BLE001
            return
        me = psutil.Process()
        self._on = True

        def kids():
            try:
                return me.children(recursive=True)
            except Exception:  # noqa: BLE001
                return []

        def act(fn):
            for ch in kids():
                try:
                    getattr(ch, fn)()
                except Exception:  # noqa: BLE001
                    pass

        def loop():
            paused_at = None
            while self._on:
                try:
                    rss = me.memory_info().rss + sum(ch.memory_info().rss for ch in kids())
                    self.peak = max(self.peak, rss)
                    free = psutil.virtual_memory().available
                    self.low = free if self.low is None else min(self.low, free)
                    fmb, prod = free / 1e6, production_running()
                    if rss / 1e6 > LIMITS["max_mb"] or fmb < LIMITS["stop_free_mb"] or \
                            (paused_at and time.time() - paused_at > LIMITS["pause_max_min"] * 60):
                        self.stopped = ("postponed: research used %d MB (limit %d)" % (rss / 1e6, LIMITS["max_mb"]) if rss / 1e6 > LIMITS["max_mb"]
                                        else "postponed: paused too long" if paused_at and fmb >= LIMITS["stop_free_mb"]
                                        else "postponed: only %d MB of memory free" % fmb)
                        act("resume")
                        act("kill")
                        break
                    if not paused_at and (fmb < LIMITS["pause_free_mb"] or prod):
                        act("suspend")
                        paused_at = time.time()
                    elif paused_at and fmb >= LIMITS["resume_free_mb"] and not prod:
                        act("resume")
                        self.paused_s += round(time.time() - paused_at)
                        paused_at = None
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(1)
            if paused_at:
                act("resume")
                self.paused_s += round(time.time() - paused_at)
        self._t = threading.Thread(target=loop, daemon=True)
        self._t.start()

    def stop(self):
        self._on = False
        if self._t:
            self._t.join(timeout=5)
        return (round(self.peak / 1e6) if self.peak else None), (round(self.low / 1e6) if self.low else None)


def find(brand: str) -> list[dict]:
    """Every candidate for the channel, highest popularity first."""
    out = []
    for q in CATEGORIES.get(brand, {}).get("ia", []):
        try:
            docs = _get(f"{IA}/advancedsearch.php?" + urllib.parse.urlencode(
                {"q": q, "fl[]": ["identifier", "title", "downloads"], "sort[]": "downloads desc", "rows": 30, "output": "json"}, doseq=True))["response"]["docs"]
        except Exception:  # noqa: BLE001
            continue
        films = CATEGORIES[brand].get("films")          # named films: the title must BE that film (not 'A Case of Spring Fever')
        ok = lambda t: not films or any(re.match(re.escape(f) + r"(\b|$)", t.strip(), re.I) for f in films)
        out += [{"src": "ia", "id": d["identifier"], "title": str(d.get("title")), "popularity": d.get("downloads") or 0,
                 "unit": "downloads (all time)", "category": q} for d in docs if (d.get("downloads") or 0) >= MIN_POP["ia"] and ok(str(d.get("title")))]
    k = date.today().toordinal()
    words = CATEGORIES.get(brand, {}).get("commons", [])
    words = words[k % max(1, len(words)):] + words[: k % max(1, len(words))]       # a different category leads each day
    for word in words:
        for _ in range(3):
            try:
                d = _get(COMMONS + "?" + urllib.parse.urlencode({"action": "query", "list": "search", "srnamespace": 6,
                                                                  "srsearch": f"{word} filetype:video", "srlimit": 8, "format": "json"}))
            except Exception:  # noqa: BLE001
                d = {}
            if "query" in d:
                out += [{"src": "commons", "id": x["title"], "title": x["title"].removeprefix("File:"), "popularity": None,
                         "unit": "plays (last 12 months)", "category": word} for x in d["query"]["search"]]
                break
            time.sleep(6)            # "search is too busy": wait and retry; a busy night is simply skipped
    seen, uniq = set(), []
    for c in out:
        if c["id"] not in seen:
            seen.add(c["id"])
            uniq.append(c)
    return uniq


def resolve(c: dict) -> tuple[dict | None, str]:
    """-> (download info, '') for an authorised, original, popular-enough story video, else (None, why skipped)."""
    try:
        if c["src"] == "ia":
            meta = _get(f"{IA}/metadata/{urllib.parse.quote(c['id'])}")
            lic, why = origin_ia(meta)
            if not lic:
                return None, why
            files = [f for f in meta.get("files", []) if re.search(r"mpeg4|h\.264", f.get("format", ""), re.I) and f.get("size")
                     and int(f["size"]) <= MAX_MB * 1e6 and MIN_S <= float(f.get("length") or MIN_S) <= MAX_S]
            if not files:
                return None, "no downloadable file under the size/length limits"
            f = min(files, key=lambda f: int(f["size"]))
            return {"url": f"{IA}/download/{c['id']}/{urllib.parse.quote(f['name'])}", "licence": lic, "origin": why, "page": f"{IA}/details/{c['id']}",
                    "creator": meta["metadata"].get("creator") or meta["metadata"].get("uploader"), "popularity": c["popularity"]}, ""
        d = _get(COMMONS + "?" + urllib.parse.urlencode({"action": "query", "titles": c["id"], "prop": "imageinfo",
                                                        "iiprop": "url|size|extmetadata|metadata", "format": "json", "formatversion": 2}))
        ii = d["query"]["pages"][0]["imageinfo"][0]
        em = ii.get("extmetadata", {})
        lic, why = origin_commons(em, c["title"])
        if not lic:
            return None, why
        desc = re.sub(r"<[^>]+>", " ", str((em.get("ImageDescription") or {}).get("value") or ""))
        cats = str((em.get("Categories") or {}).get("value") or "")
        if not relevant(c["category"], c["title"], desc, cats):
            return None, "not relevant to this channel's category"
        bad = suitable(c.get("brand") or BRAND_OF.get(c["category"], ""), c["title"], desc, cats)
        if bad:
            return None, bad
        dur = next((float(m["value"]) for m in (ii.get("metadata") or []) if m.get("name") == "playtime_seconds"), None)
        if ii.get("size", 0) > MAX_MB * 1e6 or (dur and not MIN_S <= dur <= MAX_S):
            return None, "outside the size/length limits"
        pop = plays(ii["url"])
        if pop is None or pop < MIN_POP["commons"]:
            return None, f"not high-performing ({pop} plays in 12 months)"
        artist = html.unescape(re.sub(r"<[^>]+>", "", str((em.get("Artist") or {}).get("value") or ""))).strip()[:120]
        return {"url": ii["url"], "licence": lic, "origin": why, "page": ii.get("descriptionurl"), "creator": artist or None, "popularity": pop}, ""
    except Exception as e:  # noqa: BLE001
        return None, f"could not be checked ({str(e)[:60]})"


def approach(rec: dict) -> str:
    """The creative approach, from the whole experience - not a quality verdict. Slow, static or minimal videos are
    as valid as fast-cut ones (owner 2026-12-31: identify different successful approaches)."""
    n, e, v, m = rec.get("narration") or {}, rec.get("editing") or {}, rec.get("visual") or {}, rec.get("music_and_sound") or {}
    dur = rec.get("duration_s") or 0
    if e.get("hard_cuts") is not None and dur:          # real cuts: "picture changes" also count animated motion inside one shot
        cuts = e["hard_cuts"] / dur * 60
        pace = "fast-cut" if cuts >= 12 else "steady" if cuts >= 5 else "slow cinematic"
    else:
        cpm = e.get("picture_changes_per_min") or 0
        pace = "fast-cut" if cpm >= 25 else "steady" if cpm >= 8 else "slow cinematic"
    wpm = n.get("words_per_minute") or 0
    voice = ("narrated" if wpm >= 90 else "sparse dialogue, music-led" if (m.get("music_share") or 0) >= .15 else "sparse dialogue") if n.get("has_speech") \
        else "music-led" if (m.get("music_share") or 0) >= .15 else "sound-design led"
    look = " static illustrations" if (v.get("still_share") or 0) >= .6 else ""
    text = ", text on screen" if ((rec.get("captions") or {}).get("on_screen_text_share") or 0) >= .5 else ""
    return f"{pace}{look}, {voice}{text}"


def is_story(rec: dict) -> tuple[bool, str]:
    """Footage (no narration, no music) teaches no storytelling. Few cuts or little animation is NOT a reason to reject."""
    n, m = rec.get("narration") or {}, rec.get("music_and_sound") or {}
    if not n.get("has_speech") and (m.get("music_share") or 0) < .15 and ((rec.get("captions") or {}).get("on_screen_text_share") or 0) < .2:
        return False, "no narration, no music and no on-screen story: footage"
    return True, approach(rec)


# ---- never compete with video production for the laptop's memory (owner 2026-12-31) ----------------------------------
def _env(k: str, d: int) -> int:
    try:
        return int(os.environ.get(k, d))
    except ValueError:
        return d


LIMITS = {   # all in MB / minutes; set in the environment to change. Measured 2026-12-31: one video peaks at 633-908 MB.
    "max_mb": _env("REF_MAX_MB", 1200),             # research's own memory (this process + WatchReel/FFmpeg): above it the video stops
    "start_free_mb": _env("REF_START_FREE_MB", 900),  # a new video starts only with this much memory free
    "pause_free_mb": _env("REF_PAUSE_FREE_MB", 300),  # below this the analysis pauses (WatchReel/FFmpeg suspended)
    "resume_free_mb": _env("REF_RESUME_FREE_MB", 600),  # ...and resumes automatically above this
    "stop_free_mb": _env("REF_STOP_FREE_MB", 150),    # below this the video is stopped at once, its memory freed, retried next run
    "pause_max_min": _env("REF_PAUSE_MAX_MIN", 20),   # longest wait / pause before the video goes to the retry queue
                                                        # (kept well under the nightly's 60-min limit per channel, so it is always recorded)
}
PRODUCTION_NAMES = re.compile(os.environ.get("REF_YIELD_TO_PROGRAMS", r"^(blender|blender-launcher)(\.exe)?$"), re.I)   # the program itself
PRODUCTION = re.compile(os.environ.get("REF_YIELD_TO", r"uvicorn\s+worker\.app|hyperframes(\.cmd)?\s+render|remotion\s+render|"
                                       r"canpolymer-factory[\\/](worker|bin[\\/]start-worker)"), re.I)            # factory jobs by command
# (the Blender MCP helper 'uv ... mcp-for-blender' is NOT production: matched by program name, not any mention of 'blender')
RETRY_MAX = 5


def production_running() -> str | None:
    """A video-production process on THIS computer (the factory itself renders in the cloud). Research always yields to it."""
    try:
        import psutil
    except Exception:  # noqa: BLE001
        return None
    me = os.getpid()
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if p.info["pid"] == me:
                continue
            cmd = " ".join(p.info["cmdline"] or [])
            if (PRODUCTION_NAMES.search(p.info["name"] or "") or PRODUCTION.search(cmd)) and "ccsources" not in cmd and "reference-daily" not in cmd:
                return (p.info["name"] or "process") + f" (pid {p.info['pid']})"
        except Exception:  # noqa: BLE001
            continue
    return None


def low_priority() -> None:
    """Research runs below normal priority, and WatchReel/FFmpeg inherit it: production always gets the CPU first."""
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 10)
    except Exception:  # noqa: BLE001
        pass


def wait_for_room(log=print, sleep=time.sleep) -> str | None:
    """Before a video: wait until enough memory is free and no production runs. -> None, or why it gave up for now."""
    t0 = time.time()
    while True:
        free, prod = _free_ram_mb(), production_running()
        if (free is None or free >= LIMITS["start_free_mb"]) and not prod:
            return None
        if time.time() - t0 > LIMITS["pause_max_min"] * 60:
            return f"waited {LIMITS['pause_max_min']} min: " + (f"video production running ({prod})" if prod else f"only {free} MB of memory free")
        log(f"waiting: " + (f"video production running ({prod})" if prod else f"{free} MB free, need {LIMITS['start_free_mb']}"))
        sleep(30)


def run(brand: str, max_new: int = 1, log=print) -> list[str]:
    """Analyse up to max_new new references for ONE channel into its own library, then delete every media file.
    Progress is saved after every video and every refusal; failures wait in a retry queue; a page already analysed
    is never downloaded again; the library is never emptied or replaced."""
    from . import reference as R
    low_priority()
    for old in Path(tempfile.gettempdir()).glob("cc-*-*"):        # media left by a run that was killed (e.g. low memory)
        if old.is_dir() and old.name.split("-")[1] in CATEGORIES:
            shutil.rmtree(old, ignore_errors=True)
    lib = R.load(brand)
    known = {v.get("page") for v in lib["videos"].values() if v.get("page")}
    skipped = dict(lib.get("cc_skipped", {})) if isinstance(lib.get("cc_skipped"), dict) else {}
    retry = dict(lib.get("cc_retry", {})) if isinstance(lib.get("cc_retry"), dict) else {}
    fresh_c = sorted(find(brand), key=lambda c: -(c["popularity"] or 0))
    cands = [q["candidate"] for q in retry.values() if q.get("candidate")] + [c for c in fresh_c if c["id"] not in retry]   # retry queue first
    done, out, fails = 0, [], []

    def keep(update):                       # save progress now: reload, change only our keys, write safely
        nonlocal lib
        lib = R.load(brand)
        update(lib)
        lib["cc_skipped"] = dict(list(skipped.items())[-800:])
        lib["cc_retry"] = retry
        lib["cc_failures"] = (lib.get("cc_failures", []) + fails)[-200:]
        fails.clear()
        R.save(brand, lib)

    def queue(c, reason, permanent=False):
        q = retry.get(c["id"], {"candidate": c, "attempts": 0, "first": date.today().isoformat()})
        q.update(attempts=q["attempts"] + 1, last=reason[:160], date=date.today().isoformat())
        fails.append({"date": date.today().isoformat(), "title": c["title"], "reason": reason[:160], "retry": not permanent and q["attempts"] < RETRY_MAX})
        if permanent or q["attempts"] >= RETRY_MAX:
            retry.pop(c["id"], None)
            skipped[c["id"]] = (f"gave up after {q['attempts']} attempts: " if not permanent else "failed: ") + reason[:100]
        else:
            retry[c["id"]] = q

    for c in cands:
        if done >= max_new:
            break
        if c["id"] in skipped:
            retry.pop(c["id"], None)
            continue
        r, why = resolve(c)
        if not r:
            if TRANSIENT.search(why):
                queue(c, why)                          # temporary (e.g. 429 rate limit): retry queue, tried again next run
            else:
                retry.pop(c["id"], None)
                skipped[c["id"]] = why
            keep(lambda L: None)
            continue
        if r["page"] in known:                         # already analysed: never downloaded again
            retry.pop(c["id"], None)
            continue
        if shutil.disk_usage(tempfile.gettempdir()).free / 1e6 < MIN_FREE_DISK_MB:
            queue(c, "postponed: disk nearly full")
            keep(lambda L: None)
            break
        busy = wait_for_room(log=log)
        if busy:
            queue(c, "postponed: " + busy)
            out.append(f"{brand}: stopped for now - {busy} (in the retry queue)")
            keep(lambda L: None)
            break
        tmp = Path(tempfile.mkdtemp(prefix=f"cc-{brand}-"))
        mon = _Monitor()
        try:
            f = tmp / ("ref" + (Path(urllib.parse.urlparse(r["url"]).path).suffix or ".mp4"))
            got = 0
            with urllib.request.urlopen(urllib.request.Request(r["url"], headers=UA), timeout=900) as resp, open(f, "wb") as fh:
                for chunk in iter(lambda: resp.read(1 << 20), b""):          # streamed to disk 1 MB at a time, never held in RAM
                    got += len(chunk)
                    if got > MAX_MB * 1e6:
                        raise RuntimeError(f"download larger than {MAX_MB} MB")
                    fh.write(chunk)
            mon.start()
            meta = {"url": r["url"], "page": r["page"], "creator": r["creator"], "views": r["popularity"], "source": "cc",
                    "permission": f"{r['licence']} - studied for techniques only; media deleted after analysis"}
            vid, rec, fresh = R.analyse(brand, f, meta, work=tmp / "work")
            peak, low = mon.stop()
            if mon.stopped:
                raise RuntimeError(mon.stopped)
            tmp_mb = round(sum(x.stat().st_size for x in tmp.rglob("*") if x.is_file()) / 1e6, 1)
            if tmp_mb > MAX_TMP_MB:
                fails.append({"date": date.today().isoformat(), "title": c["title"], "reason": f"used {tmp_mb} MB of temporary storage (limit {MAX_TMP_MB})", "retry": False})
            story, kind = is_story(rec)

            def upd(L):
                L["videos"][vid].update({"page": r["page"], "title": c["title"], "category": c["category"], "licence": r["licence"],
                                         "origin": r["origin"], "popularity_unit": c["unit"],
                                         "source_site": "Wikimedia Commons" if c["src"] == "commons" else "Internet Archive",
                                         "role": "reference" if story else "footage", "role_why": kind, "approach": approach(rec),
                                         "attribution": f"\"{c['title']}\" by {r['creator'] or 'unknown creator'}, {r['licence']}, {r['page']}",
                                         "resources": {"peak_memory_mb": peak, "lowest_free_memory_mb": low, "temp_storage_mb": tmp_mb,
                                                       "paused_s": mon.paused_s}, "key_frames": [], "deleted_media": True})
            retry.pop(c["id"], None)
            keep(upd)                                  # saved straight after each video
            known.add(r["page"])
            done += bool(fresh)
            out.append(f"{brand}: {c['title'][:60]} | {r['popularity']} {c['unit']} | {r['licence'][:30]} | {r['origin'][:50]} | "
                       + ("analysed" if story else f"analysed, kept out of recommendations ({kind})"))
        except Exception as e:  # noqa: BLE001
            mon.stop()
            reason = mon.stopped or str(e)
            queue(c, reason, permanent=not (mon.stopped or TRANSIENT.search(reason)) and "postponed" not in reason)
            keep(lambda L: None)
            out.append(f"{brand}: {c['title'][:60]} not finished - {reason[:120]}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)        # video, audio, frames and transcripts of others' work: gone
    keep(lambda L: L.update(cc_last_run={"date": date.today().isoformat(), "candidates": len(cands), "analysed": done,
                                         "retry_queue": len(retry), "skip_reasons": _count(skipped.values())}))
    for line in out:
        log(line)
    return out


def table(brands=None) -> list[dict]:
    """Every reference analysed so far: title, channel, site, licence, origin, popularity, role."""
    from . import reference as R
    rows = []
    for b in brands or CATEGORIES:
        for v in R.load(b)["videos"].values():
            if v.get("source") == "cc":
                rows.append({"channel": b, "title": v.get("title"), "site": v.get("source_site"), "licence": v.get("licence"),
                             "origin": v.get("origin"), "popularity": v.get("views"), "unit": v.get("popularity_unit"),
                             "role": v.get("role"), "why": v.get("role_why"), "page": v.get("page"), "length_s": v.get("duration_s")})
    return rows


NAMES = {"ntm": "Notice the Mind", "lab": "The Mind Lab", "tmrw": "Tomorrow Explained", "cpf": "CanPolymer", "mot": "Unstoppable Steps",
         "orbit": "Little Orbit", "acorn": "Acorn Lane Pals"}


def lessons(rec: dict, ours: dict | None = None) -> list[str]:
    """Plain-language techniques this channel can take from one reference (measured; never its words or pictures).
    `ours` = the channel's own medians, so each lesson says how it differs from what we do now."""
    n, e, v, m = rec.get("narration") or {}, rec.get("editing") or {}, rec.get("visual") or {}, rec.get("music_and_sound") or {}
    h, cap, end = rec.get("opening_hook") or {}, rec.get("captions") or {}, rec.get("ending") or {}
    ours, out = ours or {}, []
    ss = h.get("speech_starts_s")
    if ss is not None:
        out.append(f"Hook: the voice starts at {ss:.1f} s" + (" - speak from the first frame" if ss < .5 else f" - lets the picture work alone for {ss:.0f} s first"))
    if h.get("first_frame_text"):
        out.append("Hook: text is on screen in the very first frame")
    if n.get("words_per_minute"):
        w, ow = n["words_per_minute"], ours.get("wpm")
        out.append(f"Narration: {w:.0f} words/min" + (f" (ours {ow:.0f})" if ow else "") + (", calm and deliberate" if w < 140 else ", brisk" if w > 175 else ""))
    pc = ((n.get("pauses") or {}).get("count"))
    if pc:
        out.append(f"Delivery: {pc} pause{'s' * (pc != 1)} of 0.3 s or longer" + (" - silence used for emphasis" if pc >= 5 else " - almost continuous voice"))
    ms = m.get("music_share")
    if ms is not None:
        lr = (m.get("loudness") or {}).get("range_lu")
        out.append(f"Sound: music on {ms:.0%} of the soundtrack" + (f", loudness range {lr:.1f} LU" + (" (big swells and quiet moments)" if lr and lr > 8 else " (steady level)") if lr else ""))
    cpm, oc = e.get("picture_changes_per_min"), ours.get("cpm")
    if cpm is not None:
        cut = f"{e['hard_cuts'] / rec['duration_s'] * 60:.1f} cuts a minute, " if e.get("hard_cuts") is not None and rec.get("duration_s") else ""
        out.append(f"Pacing: {cut}{cpm:.0f} picture changes a minute" + (f" (ours {oc:.0f})" if oc else "") + f" - approach: {approach(rec)}")
    if (v.get("still_share") or 0) >= .6 and n.get("has_speech"):
        out.append("Visuals: mostly still pictures held while the narration carries the story - a valid slower style")
    if v.get("palette"):
        out.append(f"Colour: palette {', '.join(v['palette'][:4])}, contrast {v.get('contrast')}, colourfulness {v.get('colourfulness')}")
    if cap.get("on_screen_text_share") is not None:
        out.append(f"Captions: text on {cap['on_screen_text_share']:.0%} of frames" + (", word by word" if cap.get("word_by_word") else ""))
    if end.get("call_to_action") is not None:
        out.append("Ending: " + ("asks the viewer to act" if end["call_to_action"] else "ends on the story, no call to action"))
    return out


def report() -> Path:
    """data/learning/cc-report.md: per channel - videos analysed (title, publisher, popularity, licence, approach,
    lessons), resources used, failures and why candidates were refused."""
    from . import reference as R
    import statistics
    L = [f"# Creative Commons research report - {date.today().isoformat()}", "",
         "Only authorised downloads (Wikimedia Commons, trusted original publishers on the Internet Archive). Media deleted after analysis.",
         "Popularity is the source's own count (Commons plays in 12 months, Archive downloads) - not YouTube views.", ""]
    for b in CATEGORIES:
        lib = R.load(b)
        vs = [x for x in lib["videos"].values() if x.get("source") == "cc"]
        own = [x for x in lib["videos"].values() if x.get("source") == "own"]
        med = lambda xs: statistics.median(xs) if xs else None
        ours = {"wpm": med([x["narration"]["words_per_minute"] for x in own if (x.get("narration") or {}).get("words_per_minute")]),
                "cpm": med([x["editing"]["picture_changes_per_min"] for x in own if (x.get("editing") or {}).get("picture_changes_per_min")])}
        lr = lib.get("cc_last_run") or {}
        L += [f"## {NAMES.get(b, b)} ({b})", f"Categories: {', '.join(CATEGORIES[b]['commons'] + (['trusted Archive publishers'] if CATEGORIES[b]['ia'] else []))}",
              f"Last run {lr.get('date', '-')}: {lr.get('candidates', 0)} candidates, {lr.get('analysed', 0)} analysed, {lr.get('failures', 0)} failures", ""]
        if not vs:
            L += ["No video analysed yet.", ""]
        for x in sorted(vs, key=lambda x: -(x.get("views") or 0)):
            res = x.get("resources") or {}
            L += [f"### {x.get('title')}", f"- Publisher: {x.get('creator') or '-'} | origin: {x.get('origin')} | site: {x.get('source_site')} ({x.get('page')})",
                  f"- Popularity: {x.get('views'):,} {x.get('popularity_unit')} | licence: {x.get('licence')} | length {x.get('duration_s')} s",
                  f"- Attribution: {x.get('attribution') or (chr(34) + str(x.get('title')) + chr(34) + ' by ' + str(x.get('creator')) + ', ' + str(x.get('licence')) + ', ' + str(x.get('page')))}",
                  f"- Role: {x.get('role')} ({x.get('role_why')}) | approach: {x.get('approach')}",
                  f"- Resources: peak memory {res.get('peak_memory_mb', '-')} MB, lowest free memory {res.get('lowest_free_memory_mb', '-')} MB, temp storage {res.get('temp_storage_mb', '-')} MB (deleted), paused {res.get('paused_s', 0)} s for memory",
                  "- What this channel can learn:"] + [f"  - {t}" for t in lessons(x, ours)] + [""]
        fails = lib.get("cc_failures", [])[-10:]
        if fails:
            L += ["Failures:"] + [f"- {f['date']}: {str(f['title'])[:70]} - {f['reason']}" + (" (retried next run)" if f.get("retry") else "") for f in fails] + [""]
        if lr.get("skip_reasons"):
            L += ["Candidates refused: " + "; ".join(f"{k}: {v}" for k, v in lr["skip_reasons"].items()), ""]
    f = R.DATA / "cc-report.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(L), encoding="utf-8")
    return f

"""Shared Little Orbit rules for the writer, voices and timing."""
import hashlib

CORE = ['zoomi', 'kiko', 'tumble', 'pip', 'bolt']           # the five who ride the Star Hopper
CREW = CORE + ['hoot', 'dot']                               # everyone who is always in the show
CHORUS = ['zoomi', 'kiko', 'tumble', 'pip', 'dot']          # voices of a "crew" line (Bolt and Hoot have their own sound)
SETS = ['meadow', 'garden', 'beach', 'snow', 'desert', 'forest', 'moon', 'candy', 'ocean']
KINDS = ['talk', 'launch', 'fly', 'game', 'song', 'fact', 'home', 'finale']
ACTS = ['jump', 'cheer', 'wave', 'point', 'fall', 'plop', 'wobble', 'spin', 'hug', 'think', 'shrug', 'present', 'laugh', 'sneak']
EMOS = ['up', 'happy', 'curious', 'think', 'worry', 'sad', 'surprised']
GUEST_KINDS = ['bug', 'bear', 'owl', 'alien', 'robot']


def key(who: str, text: str) -> str:
    return f"{who}_{hashlib.md5(text.encode()).hexdigest()[:8]}"


def voices_of(line: dict, shot: dict) -> list[str]:
    """Who actually speaks a line: a "crew" line is said by the chorus members who are in the scene."""
    if line['who'] != 'crew':
        return [line['who']]
    here = [c for c in CHORUS if c in (shot.get('cast') or [])]
    return here if len(here) >= 2 else CHORUS

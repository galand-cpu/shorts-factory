"""Tightened relevance + preschool suitability, on the real cases Commons discovery found on 2027-01-01 (text only,
no network). Kids' references that pass are 'provisionally suitable' - text cannot see the pictures."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker.learning import ccsources as C  # noqa: E402

# one common word is no longer enough
assert not C.relevant("body language explained", "Weed (THC) - Drugslab", "what it does to your body")
assert C.relevant("body language explained", "Reading body language", "")
assert not C.relevant("sleep science", "Micro. Silly Sleeping", "a kitten sleeping")
assert C.relevant("sleep science", "The science of sleep", "")
assert C.relevant("injection molding process", "Injection moulding of a plastic part")

S = C.suitable
assert S("ntm", "Weed (THC) - Drugslab", "", "") == "off-niche subject (drugs, coding, advertising)"
assert S("ntm", "HTML Explained", "", "") is not None
assert S("ntm", "6 Phrases Manipulators Say To Make You Feel Crazy", "", "Psych2Go") is None
assert S("cpf", "Gigaset Cordless Telephone Production II", "Engel injection machine", "Factories") is not None
assert S("cpf", "Plastic Injection Molding", "", "") is None
assert S("lab", "Walking On Air", "NASA astronaut sleep", "NASA videos") is not None

# preschool: red flags, old cartoons, and no stated audience are all refused
for t, d in [("Eni Talic - ACAB (2019)", ""), ("Renato Rodriguez - Atormentados (2025)", "animated animals"),
             ("Outpaws (2024)", "cat gunfights in the west"), ("Looney Tunes - Wacky Blackout (1942)", "animals in wartime")]:
    assert S("acorn", t, d, "Animated films") is not None, t
assert "before 1960" in S("acorn", "The Animal Olympics (1928)", "animals", "")
assert S("acorn", "Kara Fern - The Dog Interview", "an animated short", "") == "does not say it is made for children or families"
assert S("acorn", "The Parrot - Toyor Baby English", "songs for kids", "Animated animals") is None
assert S("acorn", "How I Met My Baby Polar Bear - SEALOOK", "a cartoon for children", "") is None
assert S("acorn", "Caminandes 2", "a llama", "") is None, "the named open films need no audience line"
assert S("orbit", "Rocket to the moon", "a 3D cartoon for kids", "") is None
assert S("orbit", "Space war", "for kids", "") is not None
assert S("tmrw", "Documentary - The Fourth Industrial Revolution", "", "") is None, "adult channels skip the kids' checks"
# every channel has its subject words, and the search words still belong to one channel each
assert set(C.CORE) == set(C.CATEGORIES)
assert len(C.BRAND_OF) == sum(len(v["commons"]) for v in C.CATEGORIES.values())
print("test_relevance: PASS")

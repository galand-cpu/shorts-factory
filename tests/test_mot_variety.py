"""Offline: Unstoppable Steps never posts the same-looking film again (owner 2026-12-27: "new content that doesn't repeat itself").
A month of films (3 a day) uses every one-person picture (owner 2026-12-29: one person only), never repeats a picture within 7 films, never repeats a colour within 4 films,
and never sends the same picture + look twice. Every film has a timeline, sounds and a picture."""
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import film, writer  # noqa: E402

assert len(film.SCENES) >= 12 and set(film.SCENES) == set(film.TIMELINES) == set(film.FITS)
js = (ROOT / "brand/story/film.js").read_text(encoding="utf-8")
for sc in film.SCENES:
    assert f"FILM.{sc}=" in js, f"no picture for {sc}"
    f = film.TIMELINES[sc]()
    assert 14 <= f["total"] <= 24, (sc, f["total"])
    keys = {k for k, _, _ in film.SCENES[sc][1]}
    texts = f.get("texts") or film.TEXTS[sc](f)
    assert {x["k"] for x in texts} == keys, (sc, keys)
    if sc != "stairs":
        assert abs(film.play(f)).max() > .1, sc
assert film.as_she("He lights the candle of the person next to him and his own") == "She lights the candle of the person next to her and her own"

tmp = Path(tempfile.mkdtemp())
writer.LOG, writer.RESEARCH = tmp / "log.json", tmp / "research"
n = [0]


def ask(req):
    t = req["contents"][0]["parts"][0]["text"]
    if "toughest editor" in t:
        return json.dumps({**{k: 9 for k in film.MARKS}, "fix": "-"})
    keys = re.findall(r"^- (\w+): at most", t, re.M)
    n[0] += 1
    w = {k: "Most stop." for k in keys}
    w[keys[0]], w[keys[-1]] = "You know this.", f"Who stayed {n[0]}?"
    lesson = re.findall(r"^- ([a-z-]+): ", t.split("PICK ONE LESSON")[1], re.M)[0]
    return json.dumps({"lesson": lesson, "words": w, "title": "T", "description": "d", "tags": ["a"]})


seq = []
for _ in range(90):
    ep = film.write(ask)
    writer.remember(ep)
    seq.append((ep["film"]["scene"], ep["look"]["pal"], ep["look"]["bg"], ep["look"]["fig"]))
assert {x[0] for x in seq} == set(film.SCENES) - film.NOT_SOLO, "every one-person film is used, never candle/split/run"
for i, (sc, pal, _, _) in enumerate(seq):
    assert sc not in [x[0] for x in seq[max(0, i - 6):i]], f"picture {sc} again after less than 7 films"
    assert pal not in [x[1] for x in seq[max(0, i - 4):i]], f"colour {pal} again within 4 films"
assert len(set(seq)) == len(seq), "the same picture + look went out twice"
assert {x[3] for x in seq} == {"he", "she"}
# a film from the old stock (no look yet) still gets a look of its own
s = {"slug": "what-one-tiny-flame-can-do", "film": {"scene": "candle"}, "words": {}}
film.prepare(s)
assert s["film"]["look"]["pal"] in film.PALS
print("mot variety ok")

for sc, key in film.SOLO_DROP.items():
    assert film.TIMELINES[sc]()[key] in ([], None), f"{sc} still draws other people"
for sc in set(film.SCENES) - film.NOT_SOLO:
    assert "other people" not in film.SCENES[sc][0] and "others" not in " ".join(w for _, _, w in film.SCENES[sc][1]), sc
print("mot one person only ok")

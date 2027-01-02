"""A reserve of APPROVED backup scripts for the kids' channels (Little Orbit, Acorn Lane Pals).

When the free AI is available, `fill` writes extra scripts with the channel's normal writer. They go through the SAME
editor and the same 7/10 (A+) bar as any episode - a reserve script is never a weaker script, and none is ever written
or approved by hand. When a later episode cannot be written (every free AI out, or no draft reached the bar), the writer
takes the oldest reserve script that is still fresh: its title is not in the channel's history and its idea/lesson was
not used recently. A script counts as used once its title is in the history (the workflows log it after upload), so no
extra bookkeeping commit is needed. Usage:  python -m worker.reserve fill orbit|acorn [n]   |   status
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "reserve"
TARGET = {"orbit": 4, "acorn": 6}          # about two days of episodes each
FRESH = {"orbit": ("idea", 12), "acorn": ("lesson", 24)}      # the same window the writers use to avoid repeats
HISTORY = {"orbit": ROOT / "orbit" / "history.json", "acorn": ROOT / "acorn" / "history.json"}


def _history(brand: str) -> list:
    h = HISTORY[brand]
    return json.loads(h.read_text(encoding="utf-8")) if h.exists() else []


def _approved(brand: str, s: dict) -> bool:
    ed = s.get("editor") or {}
    if brand == "acorn":
        marks = [float(ed.get(k, 0)) for k in ("story", "fun", "kids", "learn", "characters")]
        return bool(marks) and min(marks) >= 7 and not str(ed.get("wrong") or "").strip()
    return bool(ed) and not s.get("below_a_plus")      # orbit's write() returns only scripts its critic passed


def scripts(brand: str) -> list[tuple[Path, dict]]:
    out = []
    for f in sorted((DIR / brand).glob("*.json")):
        try:
            out.append((f, json.loads(f.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            continue
    return out


def fresh(brand: str) -> list[tuple[Path, dict]]:
    h = _history(brand)
    titles = {str(e.get("title", "")).strip().lower() for e in h}
    field, n = FRESH[brand]
    recent = {e.get(field) for e in h[-n:]}
    return [(f, s) for f, s in scripts(brand)
            if str(s.get("title", "")).strip().lower() not in titles and s.get(field) not in recent and _approved(brand, s)]


def save(brand: str, s: dict, via: str = "") -> Path:
    if not _approved(brand, s):
        raise ValueError("only scripts the editor approved go into the reserve")
    d = DIR / brand
    d.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", str(s.get("title", "episode")).lower()).strip("-")[:50]
    f = d / f"{date.today().isoformat()}-{slug}.json"
    f.write_text(json.dumps({**s, "reserve": {"written": date.today().isoformat(), "via": via}}, indent=1, ensure_ascii=False), encoding="utf-8")
    return f


def take(brand: str) -> dict | None:
    """The oldest fresh approved script, or None. Nothing is deleted: history marks it used after upload."""
    got = fresh(brand)
    if not got:
        return None
    f, s = got[0]
    print(f"RESERVE: using approved backup script '{s.get('title')}' (written {s.get('reserve', {}).get('written')}, editor {s.get('editor')})", flush=True)
    return s


def _write(brand: str) -> dict:
    if brand == "orbit":
        from orbit.pipeline import write as W
        return W.write()
    from acorn.pipeline import write as W
    return W.write(slot=9)


def fill(brand: str, n: int = 1) -> int:
    """Write up to n new approved scripts while the free AI answers; stop at the first sign it is out. Returns how many."""
    from worker import ai
    have, added = len(fresh(brand)), 0
    while added < n and have < TARGET[brand]:
        try:
            s = _write(brand)
        except ai.Exhausted as e:
            print(f"reserve {brand}: the free AI is out ({str(e)[:160]}); stopping", flush=True)
            break
        except (Exception, SystemExit) as e:  # noqa: BLE001 - a failed draft is simply not kept
            print(f"reserve {brand}: no approved script this time ({str(e)[:160]})", flush=True)
            break
        f = save(brand, s)
        have, added = have + 1, added + 1
        print(f"reserve {brand}: + {s.get('title')} -> {f.name} ({have}/{TARGET[brand]})", flush=True)
    return added


if __name__ == "__main__":
    if sys.argv[1:2] == ["status"]:
        for b in TARGET:
            print(b, f"{len(fresh(b))} fresh of {len(scripts(b))} stored (target {TARGET[b]})")
    elif sys.argv[1:2] == ["fill"]:
        print("added", fill(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1))

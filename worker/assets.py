"""Footage and sound library with a licence record for every file.

  python -m worker.assets find <cpf|ntm> "plastic pellets factory"     search Pexels/Pixabay and keep the best new clip
  python -m worker.assets add <file> <cpf|ntm> <topic> <page url>      file a clip or sound you downloaded by hand
  python -m worker.assets check                                        every file has a source, a licence and is not a duplicate

Automatic: Pexels and Pixabay (free keys PEXELS_API_KEY / PIXABAY_API_KEY in config/secrets/worker.env).
By hand only: Mixkit (its terms ban bots) and Freesound (its API is free for non-commercial use only).
Files live in library/<brand>/<topic>/ (not in git); the record is topics/footage-ledger.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "library"
LEDGER = ROOT / "topics" / "footage-ledger.json"   # saved with the status files, so cloud runs remember what was used
UA = {"User-Agent": "video-factory/1.0"}
RULES = {
    "pexels": {"licence": "Pexels License", "url": "https://www.pexels.com/license/", "commercial": True, "credit": "appreciated, not required", "not_allowed": "resell unaltered, imply endorsement, show people in a bad light"},
    "pixabay": {"licence": "Pixabay Content License", "url": "https://pixabay.com/service/license-summary/", "commercial": True, "credit": "appreciated, not required", "not_allowed": "resell on its own, logos or trademarks on goods, misleading use"},
    "mixkit": {"licence": "", "url": "https://mixkit.co/license/", "commercial": None, "credit": "", "not_allowed": "read the licence named on the item's page; 'Restricted' items are not for business videos"},
    "freesound": {"licence": "", "url": "https://freesound.org/help/faq/#licenses", "commercial": None, "credit": "", "not_allowed": "'NonCommercial' sounds may not be used on these channels"}}


def _ledger() -> list[dict]:
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else []


def _save(rows: list[dict]) -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")


def _key(name: str) -> str:
    f = ROOT / "config" / "secrets" / "worker.env"
    if not os.environ.get(name) and f.exists():
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.startswith(name + "="):
                return ln.split("=", 1)[1].strip()
    return os.environ.get(name, "")


def _get(url: str, headers: dict) -> dict:
    """One polite request; the answer is kept 24 hours (Pixabay's rule, good manners elsewhere). Keys are never stored."""
    cache = LIB / ".cache" / (hashlib.sha1(re.sub(r"key=[^&]+", "", url).encode()).hexdigest() + ".json")
    if cache.exists() and time.time() - cache.stat().st_mtime < 86400:
        return json.loads(cache.read_text(encoding="utf-8"))
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **headers}), timeout=30) as r:
        d = json.loads(r.read())
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(d), encoding="utf-8")
    return d


def parse_pexels(d: dict) -> list[dict]:
    out = []
    for v in d.get("videos", []):
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("height") and 1080 <= max(f["height"], f["width"]) <= 2200]
        if files:
            f = min(files, key=lambda f: abs(max(f["height"], f["width"]) - 1920))
            out.append({"source": "pexels", "source_id": str(v["id"]), "page": v["url"], "creator": v.get("user", {}).get("name", ""), "seconds": v.get("duration", 0), "link": f["link"], "w": f["width"], "h": f["height"]})
    return out


def parse_pixabay(d: dict) -> list[dict]:
    out = []
    for v in d.get("hits", []):
        f = next((v["videos"][k] for k in ("medium", "large", "small") if v.get("videos", {}).get(k, {}).get("url")), None)
        if f:
            out.append({"source": "pixabay", "source_id": str(v["id"]), "page": v["pageURL"], "creator": v.get("user", ""), "seconds": v.get("duration", 0), "link": f["url"], "w": f["width"], "h": f["height"]})
    return out


def search(query: str) -> list[dict]:
    hits, q = [], urllib.parse.quote(query[:95])
    if _key("PEXELS_API_KEY"):
        hits += parse_pexels(_get(f"https://api.pexels.com/v1/videos/search?query={q}&orientation=portrait&size=medium&per_page=20", {"Authorization": _key("PEXELS_API_KEY")}))
    if _key("PIXABAY_API_KEY"):
        hits += parse_pixabay(_get(f"https://pixabay.com/api/videos/?key={_key('PIXABAY_API_KEY')}&q={q}&video_type=film&safesearch=true&per_page=20", {}))
    return hits


def find(brand: str, query: str) -> dict | None:
    """Best clip that neither channel has used yet: upright first, 5 s or longer. None if no key is set or nothing is new."""
    rows = _ledger()
    have = {(r["source"], r.get("source_id")) for r in rows}
    new = [h for h in search(query) if (h["source"], h["source_id"]) not in have and h["seconds"] >= 5]
    if not new:
        return None
    best = max(new, key=lambda h: (h["h"] > h["w"], -abs(h["seconds"] - 12)))
    topic = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")[:40]
    dst = LIB / brand / topic / f"{best['source']}-{best['source_id']}.mp4"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(best["link"], headers=UA), timeout=180) as r, dst.open("wb") as f:
        shutil.copyfileobj(r, f)
    return _record(rows, dst, brand, topic, best["source"], best["page"], RULES[best["source"]]["licence"], True, best["creator"], best["source_id"])


def _record(rows, dst: Path, brand, topic, source, page, licence, commercial, creator="", source_id="") -> dict:
    sha = hashlib.sha256(dst.read_bytes()).hexdigest()
    twin = next((r for r in rows if r["sha256"] == sha), None)
    if twin:
        dst.unlink()
        raise SystemExit(f"already in the library: {twin['file']}")
    row = {"file": str(dst.relative_to(LIB)).replace("\\", "/"), "brand": brand, "topic": topic, "source": source, "source_id": source_id, "page": page, "creator": creator, "licence": licence,
           "licence_url": RULES[source]["url"], "commercial": commercial, "not_allowed": RULES[source]["not_allowed"], "added": date.today().isoformat(), "sha256": sha, "used_in": []}
    rows.append(row)
    _save(rows)
    return row


def add(file: str, brand: str, topic: str, page: str, licence: str = "") -> dict:
    """A file downloaded by hand. The licence must be typed in, because each item can have a different one."""
    source = next((s for s in RULES if s in urllib.parse.urlparse(page).netloc), None)
    if not source or brand not in ("cpf", "ntm"):
        raise SystemExit("give a page from pexels, pixabay, mixkit or freesound, and cpf or ntm")
    licence = licence or RULES[source]["licence"]
    if not licence:
        raise SystemExit(f"add the licence shown on the {source} page as the last word, e.g. \"CC0\" or \"Mixkit Stock Video Free License\"")
    if re.search(r"non.?commercial|\bNC\b|restricted|sampling", licence, re.I):
        raise SystemExit(f"not added: '{licence}' does not allow business use")
    src = Path(file)
    dst = LIB / brand / topic / src.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)
    return _record(_ledger(), dst, brand, topic, source, page, licence, True)


def usable(brand: str, topic: str = "", video: str = "") -> dict | None:
    """Next clip for a video: allowed for business, belongs to this channel, least used, never twice in a row."""
    ok = [r for r in _ledger() if r["brand"] == brand and r["commercial"] and (not topic or topic in r["topic"]) and video not in r["used_in"] and (LIB / r["file"]).exists()]
    return min(ok, key=lambda r: (len(r["used_in"]), r["added"])) if ok else None


def credits(files: list[str]) -> str:
    rows = [r for r in _ledger() if r["file"] in files]
    return "\n".join(f"Footage: {r['creator'] or 'see page'} / {r['source'].title()} ({r['licence']}) {r['page']}" for r in rows)


def check() -> list[str]:
    rows, bad, seen = _ledger(), [], set()
    for r in rows:
        if not (r.get("page") and r.get("licence")):
            bad.append(f"{r['file']}: no source or licence")
        if not r.get("commercial"):
            bad.append(f"{r['file']}: not cleared for business use")
        if r["sha256"] in seen:
            bad.append(f"{r['file']}: duplicate")
        seen.add(r["sha256"])
    known = {r["file"] for r in rows}
    for p in LIB.glob("*/*/*"):
        if p.is_file() and str(p.relative_to(LIB)).replace("\\", "/") not in known:
            bad.append(f"{p.relative_to(LIB)}: not in the licence record")
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["find"]:
        if not (_key("PEXELS_API_KEY") or _key("PIXABAY_API_KEY")):
            raise SystemExit("No Pexels or Pixabay key yet, so nothing can be searched automatically.")
        print(json.dumps(find(a[1], a[2]), indent=1))
    elif a[:1] == ["add"]:
        print(json.dumps(add(*a[1:6]), indent=1))
    else:
        probs = check()
        print("\n".join(probs) or f"OK: {len(_ledger())} files, all with source and licence")
        sys.exit(bool(probs))

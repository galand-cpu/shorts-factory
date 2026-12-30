"""Measure + score one finished kids episode for the daily learning cycle (Little Orbit, Acorn Lane Pals run in their
own workflows, so they call this after uploading):  python -m worker.learning.record <brand> <video> <script.json> <youtube id>
Writes data/learning/<brand>/av/<youtube id>.json. A report, never a blocker: it always exits 0."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

if __name__ == "__main__":
    brand, video, script, vid = sys.argv[1:5]
    try:
        from worker.learning import av
        r = av.inspect(Path(video), Path(script), brand, ROOT / "data" / "learning" / brand / "av" / f"{vid}.json")
        print(f"LEARN {brand}: production score {r['overall']}/10 " + ", ".join(f"{k} {v}" for k, v in r["scores"].items()))
    except Exception as e:  # noqa: BLE001
        print("learning measurement skipped:", type(e).__name__, str(e)[:200])

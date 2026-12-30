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
        import json, shutil
        out, done = ROOT / "data" / "learning" / brand / "av" / f"{vid}.json", Path(video).parent / "av.json"
        if done.exists():      # already measured by the look-and-sound grade before upload: reuse it (saves ~5 min)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(done, out)
            r = json.loads(out.read_text(encoding="utf-8"))
        else:
            r = av.inspect(Path(video), Path(script), brand, out)
        print(f"LEARN {brand}: production score {r['overall']}/10 " + ", ".join(f"{k} {v}" for k, v in r["scores"].items()))
    except Exception as e:  # noqa: BLE001
        print("learning measurement skipped:", type(e).__name__, str(e)[:200])

"""Daily Instagram trend research for every connected page: python -m ci.trends [page ...]"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci.run import gateway  # noqa: E402  (free Gemini route, only for writing a new page's profile)
from worker.trends import engine  # noqa: E402


def ask(request: dict) -> str:
    return gateway("story", {"request": request}, timeout=600, tries=2)["text"]


if __name__ == "__main__":
    t = time.time()
    only = set(sys.argv[1:])
    if only:
        cfg = engine.config()
        for b in only:
            engine.research(b, engine.pages(ask=ask)[b], cfg.get("budget", {}))
    else:
        engine.run_all(ask=ask)
    print(f"trend research done in {time.time() - t:.0f} s")

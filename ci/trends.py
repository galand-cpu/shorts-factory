"""Daily Instagram trend research ($0): python -m ci.trends [page ...]
Add a sound you saw by hand: python -m ci.trends add <page|all> <source> "<sound>" ["<artist>"] ["<link>"] [rank] [uses]
  sources: edits, instagram_app, tiktok_cc, snaplytics, competitor_reel, other"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__" and sys.argv[1:2] == ["add"]:
    from worker.trends import sources
    a = sys.argv[2:] + [""] * 7
    sources.add_to_inbox(a[0], a[1], a[2], a[3], a[4], a[5], a[6])
    print(f"added to {sources.INBOX}: {a[2]} ({a[1]}, page {a[0]})")
    sys.exit(0)

from ci.run import gateway  # noqa: E402  (free Gemini route + loads the page keys)
from worker.trends import engine  # noqa: E402


def ask(request: dict) -> str:
    return gateway("story", {"request": request}, timeout=600, tries=2)["text"]


if __name__ == "__main__":
    t = time.time()
    only = sys.argv[1:]
    if only:
        allp = engine.pages(ask=ask)
        for b in only:
            engine.research(b, allp[b], ask)
    else:
        engine.run_all(ask=ask)
    print(f"trend research done in {time.time() - t:.0f} s (cost $0)")

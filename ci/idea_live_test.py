# TEMPORARY live test of the idea pipeline (removed before merge): scratch data only, publishes nothing.
import json, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from ci.run import gateway
from worker.trends import research as R, engine
R.DATA = Path(sys.argv[2])
def ask(req): return gateway("story", {"request": req}, timeout=600, tries=2)["text"]
from worker.trends import pages
profs = None
for page in sys.argv[3:]:
    t = time.time()
    prof = pages.profile_for(page)
    ev = json.loads((R.DATA / page / "evidence" / "2026-12-24.json").read_text(encoding="utf-8"))
    log = []
    allx = R.rounds(page, prof, ev, ask, log)
    R._save(R.DATA / page / "ideas" / "2026-12-24.json", allx)
    print(f"===== {page} ({time.time()-t:.0f} s)")
    for l in log: print("  ", l)
    for i in allx:
        print(f"   [{i['status']}] {i['title']} | {i.get('marks','')} | {i.get('reason','')}" + (f" | lesson {i.get('lesson_name')}" if i.get('lesson_name') else ""))
    sys.stdout.flush()

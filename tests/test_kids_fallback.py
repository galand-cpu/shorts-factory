"""Kids' fallback: the circuit breaker stops asking dead routes, 'every AI out' is raised at once, and the writers
fall back to an APPROVED reserve script (never an unapproved one), or fail exactly as before when the reserve is empty."""
import io
import json
import sys
import tempfile
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from worker import ai, reserve  # noqa: E402

calls = []


def err(code, ra=None):
    h = {"retry-after": str(ra)} if ra else {}
    return urllib.error.HTTPError("u", code, "x", h, io.BytesIO(b""))


def gem(req, t, log):
    calls.append("gemini")
    ai.down("gemini", 6 * 3600, "HTTP 402", log=lambda *a: None)      # what gemini() does after 402 on every model
    raise ai.Failed("Gemini direct: HTTP 402")


def groq_429(req, t, log):
    calls.append("groq")
    return ai._chat("http://x", {}, ["a"], "Groq", req, t, lambda *a: None)


def gw_timeout(req, t, log):
    calls.append("gateway")
    raise TimeoutError("The read operation timed out")


ai._post = lambda *a, **k: (_ for _ in ()).throw(err(429, 1200))
ai.order = lambda: [("gemini", gem, 300), ("groq", groq_429, 150), ("gateway", gw_timeout, 600)]
q = {"contents": [{"parts": [{"text": "hi"}]}]}
logs = []
try:
    ai.story(q, log=logs.append)
except ai.Exhausted:
    raise AssertionError("one gateway timeout is not yet 'out'")
except ai.Failed:
    pass
assert calls == ["gemini", "groq", "gateway"], calls
assert ai.is_down("gemini") > 3600 and 1100 < ai.is_down("groq") <= 1200, (ai.is_down("gemini"), ai.is_down("groq"))   # Retry-After respected
t = time.time()
try:
    ai.story(q, log=logs.append)
    raise AssertionError("should fail")
except ai.Exhausted as e:
    assert "gemini" in str(e) and "groq" in str(e) and "gateway" in str(e), e
assert calls == ["gemini", "groq", "gateway", "gateway"], calls      # paused routes are not asked again
assert time.time() - t < 2, "the 'all out' answer comes at once, not after more timeouts"
ai._DOWN.clear(); ai._STRIKES.clear()

# a short 429 pause is 'busy', not 'out' -> normal Failed so the writers' own short waits apply
ai._post = lambda *a, **k: (_ for _ in ()).throw(err(429, 30))
ai.order = lambda: [("groq", groq_429, 150)]
try:
    ai.story(q, log=logs.append)
except ai.Exhausted:
    raise AssertionError("a 2-minute pause is busy, not out")
except ai.Failed:
    pass
assert 100 < ai.is_down("groq") <= 120
ai._DOWN.clear()

# keys come from the factory's secrets file when the workflow did not pass them as variables
tmp = Path(tempfile.mkdtemp())
ai.ENV_FILE = tmp / "worker.env"
ai.ENV_FILE.write_text("OTHER=1\nOPENROUTER_API_KEY=sk-or-test\n", encoding="utf-8")
import os  # noqa: E402
os.environ.pop("OPENROUTER_API_KEY", None)
assert ai.key("OPENROUTER_API_KEY") == "sk-or-test" and ai.key("NOPE") == ""

# the reserve: only approved scripts, never one already used or with a recent lesson/idea
reserve.DIR = tmp / "reserve"
reserve.HISTORY = {"orbit": tmp / "oh.json", "acorn": tmp / "ah.json"}
good = {"title": "Pip Shares the Acorns", "lesson": "sharing", "scenes": [{"lines": [{"text": "Hi!"}]}], "editor": {"story": 8, "fun": 8, "kids": 9, "learn": 8, "characters": 8, "wrong": ""}}
weak = {"title": "Weak One", "lesson": "colours", "editor": {"story": 6, "fun": 8, "kids": 9, "learn": 8, "characters": 8, "wrong": ""}}
try:
    reserve.save("acorn", weak)
    raise AssertionError("an unapproved script must never enter the reserve")
except ValueError:
    pass
reserve.save("acorn", good)
assert reserve.take("acorn")["title"] == "Pip Shares the Acorns"
reserve.HISTORY["acorn"].write_text(json.dumps([{"title": "Other", "lesson": "sharing"}]), encoding="utf-8")
assert reserve.take("acorn") is None, "the same lesson was used recently"
reserve.HISTORY["acorn"].write_text(json.dumps([{"title": "Pip Shares the Acorns", "lesson": "x"}] + [{"lesson": f"l{i}"} for i in range(30)]), encoding="utf-8")
assert reserve.take("acorn") is None, "already posted (title in history)"
reserve.save("orbit", {"title": "Bolt Finds the Moon Key", "idea": "lost-key", "editor": {"story": 9, "fix": ""}})
assert reserve.take("orbit")["idea"] == "lost-key"
assert reserve.take("orbit") is not None, "taking does not delete: history marks it used after upload"

# the writers: a failed write uses the reserve; an empty reserve fails exactly as before
from acorn.pipeline import write as AW  # noqa: E402
import runpy  # noqa: E402
out = tmp / "ep"
AW_write = AW.write


def boom(*a, **k):
    raise ai.Exhausted("every free AI is out for a while: gemini, groq, gateway")


reserve.HISTORY["acorn"].write_text("[]", encoding="utf-8")
sys.modules["acorn.pipeline.write"].write = boom
src = (ROOT / "acorn" / "pipeline" / "write.py").read_text(encoding="utf-8")
main = src[src.index('if __name__ == "__main__":'):].replace('if __name__ == "__main__":', "if True:")
g = {**vars(AW), "write": boom, "sys": type("S", (), {"argv": ["x", str(out), "1"]})()}
exec(main, g)
assert json.loads((out / "script.json").read_text(encoding="utf-8"))["title"] == "Pip Shares the Acorns"
assert "reserve" not in json.loads((out / "script.json").read_text(encoding="utf-8"))
for f in (reserve.DIR / "acorn").glob("*.json"):
    f.unlink()
try:
    exec(main, g)
    raise AssertionError("empty reserve must fail as before")
except ai.Exhausted:
    pass
print("test_kids_fallback: PASS")

"""Offline: the $0 LLM Council (python tests/test_council.py)."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from worker import council  # noqa: E402

SCHEMA = {"type": "OBJECT", "properties": {"hook": {"type": "INTEGER"}}}


def run():
    council.USE = Path(tempfile.mkdtemp()) / "calls.json"
    asked = []

    def ask(req):
        t = req["contents"][0]["parts"][0]["text"]
        asked.append(t)
        return json.dumps({"hook": 6 if "chair a council" in t else 9})
    os.environ.pop("OPENROUTER_API_KEY", None)
    log = []
    assert json.loads(council.judge("rate it", SCHEMA, ask, log))["hook"] == 9 and len(asked) == 1      # no key: the usual editor
    assert "only one editor this time" in log[-1]

    sent = []

    def fake_or(model, text, timeout=180):
        sent.append(model)
        return json.dumps({"hook": 5})
    real = council.openrouter
    council.openrouter = fake_or
    asked.clear()
    log = []
    v = json.loads(council.judge("rate it", SCHEMA, ask, log))
    assert v["hook"] == 6 and sent == council.MEMBERS                       # chairman's verdict, every member asked
    chair = asked[-1]
    assert "Opinion A" in chair and "Opinion C" in chair and "glm" not in chair.lower() and "nemotron" not in chair.lower()   # anonymised
    # a busy first model -> the seat's next model sits in
    sent.clear()

    def busy_first(model, text, timeout=180):
        sent.append(model)
        if model == council.SEATS[0][0]:
            raise OSError("429")
        return json.dumps({"hook": 5})
    council.openrouter = busy_first
    council.judge("rate it", SCHEMA, ask, [])
    assert sent[:2] == council.SEATS[0][:2] and council.SEATS[1][0] in sent
    council.openrouter = real
    try:
        council.openrouter("openai/gpt-5.1", "x")
        raise AssertionError("paid model allowed")
    except ValueError:
        pass
    os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"
    council.USE.write_text(json.dumps({__import__("datetime").date.today().isoformat(): council.CAP}))
    try:
        council.openrouter(council.MEMBERS[0], "x")
        raise AssertionError("cap ignored")
    except LookupError:
        pass
    os.environ.pop("OPENROUTER_API_KEY")
    assert all(m.endswith(":free") for seat in council.SEATS for m in seat)
    print("LLM council ($0): all checks passed")


def test_council():
    run()


if __name__ == "__main__":
    run()

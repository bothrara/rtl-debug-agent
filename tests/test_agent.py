"""The graph itself, with a scripted model, so CI needs no model access."""
import json

from rtldebug import agent
from rtldebug.dataset import VISIBLE
from rtldebug.sim import DESIGNS


def test_agent_investigates_then_fixes(monkeypatch):
    bad = (DESIGNS / "fifo" / "dut.sv").read_text().replace("wptr - rptr", "wptr + rptr")
    script = iter([{"tool": "trace_drivers", "signal": "level"},
                   {"edits": [{"line": 12, "text": "assign level   = wptr - rptr;"}], "root_cause": "wrong operator"}])
    monkeypatch.setattr(agent, "ask", lambda system, prompt, usage: json.dumps(next(script)))
    s = agent.debug("fifo", bad, VISIBLE)
    assert s["solved"] and s["steps"] == 2 and "L12" in s["notes"][0]


def test_agent_reviews_with_fresh_eyes_when_stuck_and_stops_at_the_limit(monkeypatch):
    bad = (DESIGNS / "fifo" / "dut.sv").read_text().replace("wptr - rptr", "wptr + rptr")
    seen = []

    def ask(system, prompt, usage):
        seen.append(system is agent.REVIEW)
        return json.dumps({"edits": [{"line": 13, "text": "assign empty = 1'b0;"}], "root_cause": "wrong"})

    monkeypatch.setattr(agent, "ask", ask)
    s = agent.debug("fifo", bad, VISIBLE, max_steps=5)
    assert not s["solved"] and s["steps"] == 5 and seen == [False, False, True, False, True]

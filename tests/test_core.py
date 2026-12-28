import random

import pytest

from rtldebug import agent, tools
from rtldebug.dataset import HIDDEN, VISIBLE, names
from rtldebug.llm import Usage, last_json
from rtldebug.mutate import inject, sites
from rtldebug.rtl import drivers
from rtldebug.sim import DESIGNS, parse_vcd, simulate, value_at


def src(d):
    return (DESIGNS / d / "dut.sv").read_text()


@pytest.mark.parametrize("d", names())
def test_reference_designs_pass_every_seed(d):
    assert all(r.passed for r in simulate(d, src(d), VISIBLE + HIDDEN))


@pytest.mark.parametrize("d", names())
def test_every_injected_bug_still_compiles(d):
    text = src(d)
    for s in sites(text):
        r = simulate(d, text[:s["start"]] + s["new"] + text[s["end"]:], [1])[0]
        assert r.compiled, (s, r.compile_log)


def test_injection_records_the_true_lines():
    good = src("fifo")
    bad, truth = inject(good, 3, random.Random(1))
    diff = [i for i, (a, b) in enumerate(zip(good.splitlines(), bad.splitlines()), 1) if a != b]
    assert diff == [t["line"] for t in truth] and len(diff) == 3


def test_drivers_follow_guards_and_fan_in():
    d = drivers(src("fifo"), "level", 2)
    assert d[0]["text"] == "level = wptr - rptr"
    assert any(a["target"] == "wptr" and "do_push" in a["guards"] for a in d)


def test_waveform_values():
    r = simulate("fifo", src("fifo"), [1], want_vcd=True)[0]
    ch = parse_vcd(r.vcd)
    assert value_at(ch["level"], 34) == "0"
    assert "unknown signals: nope" in tools.read_waveform("fifo", src("fifo"), 1, ["level", "nope"], 60)


def test_apply_edits_keeps_indentation_and_rejects_bad_lines():
    assert tools.apply_edits("a\n  b\n", [{"line": 2, "text": "c"}]) == "a\n  c\n"
    with pytest.raises(ValueError):
        tools.apply_edits("a\n", [{"line": 9, "text": "c"}])


def test_last_json_ignores_prose():
    assert last_json('L3 {ok} fine\n```json\n{"edits": [{"line": 1, "text": "x"}]}\n```')["edits"][0]["line"] == 1


def _state(design, bad, edits, **kw):
    s = dict(design=design, source=bad, seeds=VISIBLE, usage=Usage(), split=True)
    s.update(agent.reproduce(s))
    s["action"] = {"edits": edits, "root_cause": "test"}
    s.update(kw)
    return s


def test_verify_saves_the_right_edit_from_a_mixed_patch():
    good = src("uart_tx")
    bad = good.replace("tx <= shreg[1];", "tx <= shreg[0];")
    line = next(i for i, l in enumerate(bad.splitlines(), 1) if "tx <= shreg[0];" in l and i > 45)
    edits = [{"line": line, "text": "tx <= shreg[1];"}, {"line": 11, "text": "assign tick = (baud == DIV);"}]
    assert agent.verify(_state("uart_tx", bad, edits))["solved"]
    assert not agent.verify(_state("uart_tx", bad, edits, split=False)).get("solved")


def test_pool_joins_fixes_that_hide_each_other():
    good = src("multiplier")
    bad = good.replace("if (mplier[0])", "if (!mplier[0])").replace("mcand << 1", "mcand >> 1")
    n = {k: next(i for i, l in enumerate(bad.splitlines(), 1) if k in l) for k in ("!mplier[0]", "mcand >> 1")}
    first = _state("multiplier", bad, [{"line": n["!mplier[0]"], "text": "if (mplier[0]) begin"}])
    out = agent.verify(first)
    assert not out.get("solved") and out["pool"]
    second = _state("multiplier", bad, [{"line": n["mcand >> 1"], "text": "mcand <= mcand << 1;"}], pool=out["pool"])
    assert agent.verify(second)["solved"]

"""LangGraph debug agent: reproduce, investigate with tools, patch, verify, and learn from failed patches."""
from __future__ import annotations

import itertools
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import tools
from .llm import Usage, ask, last_json
from .sim import DESIGNS

SYSTEM = """You are a chip verification engineer debugging SystemVerilog. The specification is correct and the
testbench is correct; the RTL has one or more small bugs. Reply with ONE JSON object and nothing after it.
To investigate: {"tool": "trace_drivers", "signal": "x", "depth": 2}
            or {"tool": "read_waveform", "signals": ["a", "b"], "around": <failure time>}
To fix:         {"edits": [{"line": 12, "text": "the full corrected line"}], "root_cause": "one sentence"}
Edits replace whole lines of the CURRENT source. Several bugs may be present, so check every line against the
specification before you patch. Values in logs are hexadecimal."""


REVIEW = """You are a chip verification engineer reviewing SystemVerilog with fresh eyes. The specification is correct;
the RTL has one or more small bugs such as a wrong operator, an inverted condition or a wrong constant. Go through the
always and assign blocks in order. For each line write its number and, in a few words, whether it matches the
specification. Work out register values cycle by cycle where timing matters. Then finish with ONE JSON object:
{"edits": [{"line": 12, "text": "the full corrected line"}], "root_cause": "one sentence"}
Change only lines you found wrong. Edits replace whole lines."""


class State(TypedDict, total=False):
    design: str
    source: str          # best source so far
    original: str
    seeds: list[int]
    log: str             # current simulation result
    notes: list[str]     # tool results and failed patches
    action: dict
    steps: int
    patches: int
    solved: bool
    split: bool          # test the parts of a failed patch
    usage: Usage
    root_causes: list[str]
    pool: list[dict]     # edits tried so far, kept because one bug can hide the fix of another
    stuck: int           # failed patches since the last progress


def _first_failure(log: str) -> int:
    for line in log.splitlines():
        if line.startswith("t="):
            return int(line[2:].split()[0])
    return -1


def reproduce(s: State) -> State:
    log = tools.run_simulation(s["design"], s["source"], s["seeds"])
    return dict(log=log, solved=log == "PASS", notes=[], steps=0, patches=0, root_causes=[], pool=[], stuck=0)


def think(s: State, max_steps: int) -> State:
    left = max_steps - s["steps"]
    prompt = (f"SPECIFICATION\n{(DESIGNS / s['design'] / 'spec.md').read_text()}\n"
              f"CURRENT SOURCE\n{tools.numbered(s['source'])}\n\nSIMULATION\n{s['log']}\n\n"
              + ("WHAT YOU TRIED\n" + "\n---\n".join(s["notes"][-6:]) + "\n\n" if s["notes"] else "")
              + (f"You have {left} steps left." if left > 1 else "Last step: you must reply with edits now."))
    try:
        action = last_json(ask(SYSTEM, prompt, s["usage"]))
    except ValueError as e:
        action = {"tool": "invalid", "error": str(e)}
    return dict(action=action, steps=s["steps"] + 1)


def review(s: State) -> State:
    """Fresh eyes: drop the failed ideas and read the code line by line."""
    prompt = (f"SPECIFICATION\n{(DESIGNS / s['design'] / 'spec.md').read_text()}\n"
              f"SOURCE\n{tools.numbered(s['source'])}\n\nSIMULATION\n{s['log']}")
    try:
        action = last_json(ask(REVIEW, prompt, s["usage"]))
    except ValueError as e:
        action = {"tool": "invalid", "error": str(e)}
    return dict(action=action, steps=s["steps"] + 1, stuck=0)


def investigate(s: State) -> State:
    a = s["action"]
    try:
        if a["tool"] == "trace_drivers":
            r = tools.trace_drivers(s["source"], a["signal"], int(a.get("depth", 2)))
        elif a["tool"] == "read_waveform":
            seed = int(s["log"].split("seed ")[1].split(")")[0]) if "seed " in s["log"] else s["seeds"][0]
            r = tools.read_waveform(s["design"], s["source"], seed, a["signals"], int(a["around"]))
        else:
            r = "unknown tool"
    except (KeyError, ValueError, TypeError) as e:
        r = f"bad tool call: {e}"
    return dict(notes=s["notes"] + [f"CALL {tools.dumps(a)}\n{r}"])


def _rank(log: str) -> float:
    """How far the design now runs before its first failure. A pass beats everything, a compile error nothing."""
    if log == "PASS":
        return float("inf")
    return -1.0 if log.startswith("COMPILE") else float(_first_failure(log))


def _subsets(edits: list[dict], limit: int = 40):
    """Smaller versions of a patch: single edits, pairs, then the patch with one edit removed."""
    n = len(edits)
    combos = [c for k in sorted({1, 2, n - 1}) if 0 < k < n for c in itertools.combinations(range(n), k)]
    return [[edits[i] for i in c] for c in combos[:limit]]


def verify(s: State) -> State:
    """Simulate the patch. If it fails, test its parts: models often mix a right edit with wrong ones."""
    a, seen = s["action"], []
    why = str(a.get("root_cause", ""))
    try:
        tried = [a["edits"]]
        if s.get("split", True):
            lines = {e["line"] for e in a["edits"]}
            old = [e for e in s["pool"] if e["line"] not in lines]
            tried += _subsets(a["edits"]) + [a["edits"] + [e] for e in old] + [[x, e] for x in a["edits"] for e in old]
        for part in tried[:80]:
            new = tools.apply_edits(s["source"], part)
            log = tools.run_simulation(s["design"], new, s["seeds"])
            seen.append((_rank(log), -len(part), part, new, log))
            if log == "PASS":
                break
    except (ValueError, KeyError, TypeError) as e:
        if not seen:
            return dict(notes=s["notes"] + [f"PATCH REJECTED: {e}"], patches=s["patches"] + 1, stuck=s["stuck"] + 1)
    rank, _, part, new, log = max(seen, key=lambda x: x[:2])
    out: State = dict(patches=s["patches"] + 1)
    if rank == float("inf"):
        return dict(out, source=new, log=log, solved=True, root_causes=s["root_causes"] + [why])
    if rank > _rank(s["log"]):
        note = (f"KEPT {tools.dumps(part)}: the first failure moved later, so another bug remains. "
                f"The source and the simulation above already include it.")
        return dict(out, source=new, log=log, stuck=0, notes=s["notes"] + [note], root_causes=s["root_causes"] + [why])
    note = (f"REVERTED {tools.dumps(a['edits'])} (your reason: {why}). The design still fails at the same time. "
            f"Do not send this patch again; look at other lines too.\n{seen[0][4]}")
    known = {tools.dumps(e) for e in s["pool"]}
    pool = s["pool"] + [e for e in a["edits"] if tools.dumps(e) not in known]
    return dict(out, notes=s["notes"] + [note], pool=pool[-12:], stuck=s["stuck"] + 1)


def build(max_steps: int = 8):
    g = StateGraph(State)
    g.add_node("reproduce", reproduce)
    g.add_node("think", lambda s: think(s, max_steps))
    g.add_node("investigate", investigate)
    g.add_node("verify", verify)
    g.add_node("review", review)

    def done(s: State) -> str:
        if s["solved"] or s["steps"] >= max_steps:
            return END
        return "review" if s["stuck"] >= 2 and s.get("split", True) else "think"

    g.add_edge(START, "reproduce")
    g.add_conditional_edges("reproduce", done, ["think", "review", END])
    for n in ("think", "review"):
        g.add_conditional_edges(n, lambda s: "verify" if "edits" in s["action"] else "investigate",
                                ["verify", "investigate"])
    g.add_conditional_edges("investigate", done, ["think", "review", END])
    g.add_conditional_edges("verify", done, ["think", "review", END])
    return g.compile()


def debug(design: str, source: str, seeds: list[int], max_steps: int = 8, split: bool = True) -> State:
    s: State = dict(design=design, source=source, original=source, seeds=seeds, usage=Usage(),
                    split=split)
    return build(max_steps).invoke(s, {"recursion_limit": 60})

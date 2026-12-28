"""The debug tools an agent can call. Used in process by the agent and served over MCP by server.py."""
from __future__ import annotations

import json

from .rtl import drivers
from .sim import parse_vcd, simulate, value_at


def numbered(source: str) -> str:
    return "\n".join(f"{i:3d}| {l}" for i, l in enumerate(source.splitlines(), 1))


def run_simulation(design: str, source: str, seeds: list[int]) -> str:
    """Compile and run the testbench. Returns the first failing checks, or PASS."""
    r = simulate(design, source, seeds)[-1]
    if not r.compiled:
        return "COMPILE ERROR\n" + r.compile_log
    if r.passed:
        return "PASS"
    return f"FAIL (seed {r.seed})\n" + "\n".join(
        f"t={f['time']} {f['signal']}: expected {f['expected']} got {f['got']}" for f in r.failures[:8])


def trace_drivers(source: str, signal: str, depth: int = 2) -> str:
    """Every assignment that can change a signal, following its inputs back `depth` levels."""
    d = drivers(source, signal, depth)
    if not d:
        return f"no assignment drives '{signal}' (it may be an input)"
    return "\n".join(f"L{a['line']} [level {a['level']}] {a['text']}" +
                     (f"   when {' and '.join(a['guards'])}" if a["guards"] else "") for a in d)


def read_waveform(design: str, source: str, seed: int, signals: list[str], around: int, cycles: int = 4) -> str:
    """Values of internal signals (hex) just before each clock edge near a time. Clock period is 10."""
    r = simulate(design, source, [seed], want_vcd=True)[0]
    if not r.vcd:
        return "no waveform: " + (r.compile_log or "simulation did not start")
    ch = parse_vcd(r.vcd)
    known = [s for s in signals if s in ch]
    missing = [s for s in signals if s not in ch]
    edges = [t for t in range(4, around + 1, 10)][-cycles:]
    rows = ["time  " + "  ".join(f"{s:>8}" for s in known)]
    rows += [f"{t:<6}" + "  ".join(f"{value_at(ch[s], t):>8}" for s in known) for t in edges + [around]]
    if missing:
        rows.append("unknown signals: " + ", ".join(missing) + ". Available: " + ", ".join(sorted(ch)))
    return "\n".join(rows)


def apply_edits(source: str, edits: list[dict]) -> str:
    """Replace whole lines. Each edit is {"line": n, "text": "new line"}."""
    lines = source.splitlines()
    for e in edits:
        n = int(e["line"])
        if not 1 <= n <= len(lines):
            raise ValueError(f"line {n} is outside the file")
        pad = lines[n - 1][: len(lines[n - 1]) - len(lines[n - 1].lstrip())]
        lines[n - 1] = pad + str(e["text"]).strip()
    return "\n".join(lines) + "\n"


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False)

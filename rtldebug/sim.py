"""Compile and run a design with Icarus Verilog, and read failures and waveforms back."""
from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

DESIGNS = Path(__file__).resolve().parent.parent / "designs"
ERR = re.compile(r"ERROR t=(\d+) signal=(\S+) expected=(\S+) got=(\S+)")


@dataclass
class SimResult:
    compiled: bool
    passed: bool
    seed: int
    compile_log: str = ""
    failures: list[dict] = field(default_factory=list)
    vcd: str = ""


def _run(cmd: list[str], timeout: float) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def simulate(design: str, source: str, seeds: list[int], want_vcd: bool = False,
             stop_on_fail: bool = True) -> list[SimResult]:
    """Run `source` against the testbench of `design`, one result per seed."""
    out: list[SimResult] = []
    with tempfile.TemporaryDirectory() as d:
        dut, vvp = Path(d) / "dut.sv", Path(d) / "a.vvp"
        dut.write_text(source)
        rc, log = _run(["iverilog", "-g2012", "-I", str(DESIGNS), "-o", str(vvp),
                        str(DESIGNS / design / "tb.sv"), str(dut)], 20)
        log = "\n".join(l for l in log.replace(d + "/", "").splitlines()
                        if "Unable to get version" not in l)
        if rc != 0:
            return [SimResult(False, False, seeds[0], compile_log=log[:1500])]
        for s in seeds:
            vcd = Path(d) / f"{s}.vcd"
            cmd = ["vvp", "-n", str(vvp), f"+seed={s}"] + ([f"+vcd={vcd}"] if want_vcd else [])
            _, text = _run(cmd, 20)
            fails = [dict(time=int(t), signal=n, expected=e, got=g) for t, n, e, g in ERR.findall(text)]
            res = SimResult(True, "RESULT PASS" in text, s, failures=fails)
            if want_vcd and vcd.exists():
                res.vcd = vcd.read_text()
            out.append(res)
            if stop_on_fail and not res.passed:
                break
    return out


def parse_vcd(text: str) -> dict[str, list[tuple[int, str]]]:
    """Signal name (inside the dut) -> list of (time, binary value) changes."""
    ids: dict[str, str] = {}
    scope: list[str] = []
    changes: dict[str, list[tuple[int, str]]] = {}
    t = 0
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("$scope"):
            scope.append(line.split()[2])
        elif line.startswith("$upscope"):
            scope.pop()
        elif line.startswith("$var"):
            p = line.split()
            if scope == ["tb", "dut"]:
                ids[p[3]] = p[4]
                changes[p[4]] = []
        elif line.startswith("#"):
            t = int(line[1:])
        elif line and line[0] in "01xz" and line[1:] in ids:
            changes[ids[line[1:]]].append((t, line[0]))
        elif line.startswith("b"):
            v, i = line[1:].split()
            if i in ids:
                changes[ids[i]].append((t, v))
    return changes


def value_at(ch: list[tuple[int, str]], t: int) -> str:
    v = "x"
    for ct, cv in ch:
        if ct > t:
            break
        v = cv
    return v if set(v) - {"0", "1"} else format(int(v, 2), "x")

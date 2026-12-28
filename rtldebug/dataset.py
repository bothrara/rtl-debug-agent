"""Build the benchmark: buggy designs that compile and fail, with the true bug lines kept for scoring."""
from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .mutate import inject
from .sim import DESIGNS, simulate

VISIBLE = [1, 2, 3]
HIDDEN = list(range(101, 121))


def names() -> list[str]:
    return sorted(p.name for p in DESIGNS.iterdir() if (p / "dut.sv").exists())


def _fails_alone(design: str, src: str, b: dict) -> bool:
    one = src[:b["start"]] + b["new"] + src[b["end"]:]
    return not simulate(design, one, VISIBLE)[-1].passed


def build(per_cell: int, levels: list[int], seed: int) -> list[dict]:
    def cell(args):
        design, bugs = args
        rng = random.Random(f"{seed}-{design}-{bugs}")
        src = (DESIGNS / design / "dut.sv").read_text()
        cases, seen = [], set()
        for _ in range(per_cell * 30):
            m = inject(src, bugs, rng)
            if not m or m[0] in seen:
                continue
            seen.add(m[0])
            r = simulate(design, m[0], VISIBLE)[-1]
            if not r.compiled or r.passed:
                continue
            # every bug must break the design on its own, so no bug is invisible to the tests
            if bugs > 1 and not all(_fails_alone(design, src, b) for b in m[1]):
                continue
            cases.append(dict(id=f"{design}-{bugs}-{len(cases)}", design=design, bugs=bugs, source=m[0],
                              truth=[{k: b[k] for k in ("line", "kind", "old", "new")} for b in m[1]]))
            if len(cases) == per_cell:
                break
        return cases

    with ThreadPoolExecutor(8) as ex:
        return [c for cs in ex.map(cell, [(d, b) for b in levels for d in names()]) for c in cs]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cell", type=int, default=5)
    ap.add_argument("--levels", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="results/benchmark.jsonl")
    a = ap.parse_args()
    cases = build(a.per_cell, a.levels, a.seed)
    Path(a.out).write_text("".join(json.dumps(c) + "\n" for c in cases))
    print(f"{len(cases)} cases written to {a.out}")

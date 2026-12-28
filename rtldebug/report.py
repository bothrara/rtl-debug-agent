"""Turn results/runs.jsonl into the tables used in the README."""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a proportion."""
    p = k / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> tuple[int, int, float]:
    """Cases only a fixed, cases only b fixed, and the exact two-sided p-value."""
    ids = a.keys() & b.keys()
    x, y = sum(a[i] and not b[i] for i in ids), sum(b[i] and not a[i] for i in ids)
    n = x + y
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(x, y) + 1)) / 2**n) if n else 1.0
    return x, y, p


def main(path: str = "results/runs.jsonl") -> None:
    by = defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        by[r["method"]].append(r)
    print("| Method | Fixed | 95% interval | 1 bug | 2 bugs | 3 bugs | Passed shown seeds only | "
          "Model calls | Seconds |\n|---|---|---|---|---|---|---|---|---|")
    fixed = {}
    for m, rows in by.items():
        failed = sum("error" in r for r in rows)
        rows = [r for r in rows if "error" not in r]
        fixed[m] = {r["id"]: r["fixed"] for r in rows}
        k, n = sum(fixed[m].values()), len(rows)
        lo, hi = wilson(k, n)
        parts = [f"{sum(r['fixed'] for r in rows if r['bugs'] == b)}/{sum(r['bugs'] == b for r in rows)}"
                 for b in (1, 2, 3)]
        over = sum(r["visible"] and not r["fixed"] for r in rows)
        print(f"| {m} | {k}/{n} ({k / n:.0%}) | {lo:.0%} to {hi:.0%} | {' | '.join(parts)} | {over} | "
              f"{sum(r['calls'] for r in rows) / n:.1f} | {sum(r['seconds'] for r in rows) / n:.0f} |"
              + (f" ({failed} errors)" if failed else ""))
    names = list(fixed)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            x, y, p = mcnemar(fixed[a], fixed[b])
            print(f"\nOnly {a} fixed {x}, only {b} fixed {y}, exact McNemar p = {p:.2g}")


if __name__ == "__main__":
    main(*sys.argv[1:])

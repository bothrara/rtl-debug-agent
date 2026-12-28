"""Score three ways of fixing the same bugs. A fix counts only if it also passes 20 random seeds never shown."""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import agent, tools
from .dataset import HIDDEN, VISIBLE
from .llm import MODEL, Usage, last_json
from .sim import simulate


def single_shot(c: dict) -> dict:
    """One model call with the source and the failure log, no tools and no second try."""
    s = agent.reproduce(dict(design=c["design"], source=c["source"], seeds=VISIBLE))
    s.update(design=c["design"], source=c["source"], seeds=VISIBLE, usage=Usage(), split=False)
    s.update(agent.think(s, 1))
    if "edits" in s["action"]:
        s.update(agent.verify(s))
    return s


def no_split(c: dict) -> dict:
    """Ablation: the same agent, but a failed patch is thrown away whole."""
    return agent.debug(c["design"], c["source"], VISIBLE, split=False)


def full_agent(c: dict) -> dict:
    return agent.debug(c["design"], c["source"], VISIBLE)


METHODS = {"single": single_shot, "agent_no_split": no_split, "agent": full_agent}


def score(c: dict, method: str) -> dict:
    t = time.time()
    try:
        s = METHODS[method](c)
    except RuntimeError as e:
        return dict(id=c["id"], method=method, bugs=c["bugs"], design=c["design"], error=str(e))
    hidden = s["solved"] and all(r.passed for r in simulate(c["design"], s["source"], HIDDEN))
    changed = {i for i, (a, b) in enumerate(zip(c["source"].splitlines(), s["source"].splitlines()), 1)
               if a.strip() != b.strip()}
    truth = {b["line"] for b in c["truth"]}
    return dict(id=c["id"], method=method, model=MODEL, bugs=c["bugs"], design=c["design"],
                visible=s["solved"], fixed=hidden, lines_found=len(truth & changed), lines_true=len(truth),
                lines_changed=len(changed), steps=s.get("steps", 1), patches=s.get("patches", 0),
                seconds=round(time.time() - t, 1), **s["usage"], root_causes=s.get("root_causes", []))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="results/benchmark.jsonl")
    ap.add_argument("--methods", nargs="+", default=list(METHODS))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", default="results/runs.jsonl")
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(a.data)][: a.limit]
    out = Path(a.out)
    done = {(r["id"], r["method"]) for r in map(json.loads, out.read_text().splitlines()) if "error" not in r} \
        if out.exists() else set()
    todo = [(c, m) for m in a.methods for c in cases if (c["id"], m) not in done]
    with ThreadPoolExecutor(a.workers) as ex, out.open("a") as f:
        for r in ex.map(lambda x: score(*x), todo):
            f.write(json.dumps(r) + "\n")
            f.flush()


if __name__ == "__main__":
    main()

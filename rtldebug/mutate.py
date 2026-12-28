"""Inject realistic single-line bugs through the syntax tree, so every bug still parses."""
from __future__ import annotations

import random
import re

from .rtl import line_of, parse, walk

SWAP = {"+": "-", "-": "+", "==": "!=", "!=": "==", "<": ">=", ">": "<=", "&&": "||", "||": "&&",
        "&": "|", "|": "&", "^": "&", "<<": ">>", ">>": "<<"}


def sites(source: str) -> list[dict]:
    """All possible bugs: where, what kind, and the replacement text."""
    out = []

    def add(kind, a, b, new):
        if source[a:b] != new:
            out.append(dict(kind=kind, start=a, end=b, new=new, line=line_of(source, a), old=source[a:b]))

    for n in walk(parse(source).root):
        k = type(n).__name__
        if k == "BinaryExpressionSyntax" and "Assignment" not in str(n.kind):
            tok = n.operatorToken
            op, a = tok.valueText, tok.location.offset
            if op in SWAP:
                add("operator", a, a + len(op), SWAP[op])
        elif k == "PrefixUnaryExpressionSyntax" and n.operatorToken.valueText == "!":
            a = n.operatorToken.location.offset
            add("negation", a, a + 1, "")
        elif k == "ConditionalStatementSyntax":
            p = n.predicate
            a, b = p.sourceRange.start.offset, p.sourceRange.end.offset
            add("condition", a, b, f"!({source[a:b]})")
        elif k == "ConditionalExpressionSyntax":
            l, r = n.left, n.right
            a, b = l.sourceRange.start.offset, r.sourceRange.end.offset
            lt = source[l.sourceRange.start.offset:l.sourceRange.end.offset]
            rt = source[r.sourceRange.start.offset:r.sourceRange.end.offset]
            add("swapped arms", a, b, f"{rt} : {lt}")
    body = source.index(");") if ");" in source else 0
    for m in re.finditer(r"(\d+)'([dbh])([0-9a-fA-F]+)", source):
        if m.start() < body or "localparam" in source[source.rfind("\n", 0, m.start()):m.start()]:
            continue
        w, base = int(m[1]), {"d": 10, "b": 2, "h": 16}[m[2]]
        v = (int(m[3], base) + 1) % (1 << w)
        txt = {"d": str(v), "b": format(v, f"0{len(m[3])}b"), "h": format(v, f"0{len(m[3])}x")}[m[2]]
        add("constant", m.start(), m.end(), f"{w}'{m[2]}{txt}")
    for m in re.finditer(r"\w\[(\d+)\]", source):
        if m.start() > body and int(m[1]) > 0:
            add("bit index", m.start(1), m.end(1), str(int(m[1]) - 1))
    return out


def inject(source: str, n: int, rng: random.Random) -> tuple[str, list[dict]] | None:
    """Apply `n` bugs on different lines."""
    pool = sites(source)
    rng.shuffle(pool)
    chosen: list[dict] = []
    for s in pool:
        if all(s["line"] != c["line"] for c in chosen):
            chosen.append(s)
        if len(chosen) == n:
            break
    if len(chosen) < n:
        return None
    for s in sorted(chosen, key=lambda s: -s["start"]):
        source = source[:s["start"]] + s["new"] + source[s["end"]:]
    return source, sorted(chosen, key=lambda s: s["line"])

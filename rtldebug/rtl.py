"""Static analysis of the RTL with the slang SystemVerilog parser."""
from __future__ import annotations

import re

import pyslang
from pyslang import syntax as S


def parse(source: str):
    return S.SyntaxTree.fromText(source)


def walk(node):
    """Depth-first over every syntax node and token."""
    yield node
    if hasattr(node, "__iter__") and not isinstance(node, str) and not type(node).__name__ == "Token":
        for c in node:
            if c is not None:
                yield from walk(c)


def line_of(source: str, offset: int) -> int:
    return source.count("\n", 0, offset) + 1


def assignments(source: str) -> list[dict]:
    """Every assignment with its target, the signals it reads and the conditions that guard it."""
    out: list[dict] = []
    ident = re.compile(r"(?<!['\w])[A-Za-z_]\w*")
    kw = {"begin", "end", "if", "else", "case", "default", "signed", "int", "posedge", "negedge"}

    def names(t: str) -> list[str]:
        return sorted({x for x in ident.findall(re.sub(r"\d+'[sS]?[bdhBDH][0-9a-fA-F_xz]+", " ", t))} - kw)

    def go(n, guards):
        k = type(n).__name__
        if k == "Token":
            return
        if k == "BinaryExpressionSyntax" and "Assignment" in str(n.kind):
            lhs = str(n.left).strip()
            out.append(dict(target=re.match(r"[\w$]+", lhs)[0] if re.match(r"[\w$]+", lhs) else lhs,
                            line=line_of(source, n.sourceRange.start.offset),
                            text=" ".join(str(n).split()),
                            reads=sorted(set(names(str(n.right)) + names(lhs)[1:] + sum(map(names, guards), []))),
                            guards=list(guards)))
            return
        if k == "ConditionalStatementSyntax":
            c = " ".join(str(n.predicate).split())
            go(n.statement, guards + [c])
            if n.elseClause:
                go(n.elseClause, guards + [f"!({c})"])
            return
        if k == "CaseStatementSyntax":
            c = " ".join(str(n.expr).split())
            for it in n.items:
                go(it, guards + [c])
            return
        for ch in n:
            if ch is not None:
                go(ch, guards)

    go(parse(source).root, [])
    return out


def drivers(source: str, signal: str, depth: int = 1) -> list[dict]:
    """Assignments that can change `signal`, following its fan-in `depth` levels back."""
    asg = assignments(source)
    seen, frontier, out = set(), {signal}, []
    for level in range(depth):
        nxt = set()
        for a in asg:
            if a["target"] in frontier and a["target"] not in seen:
                out.append(dict(a, level=level))
                nxt |= set(a["reads"])
        seen |= frontier
        frontier = nxt - seen
    return out

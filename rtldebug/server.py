"""MCP server: lets any MCP client (Claude Code, an IDE, another agent) debug these designs."""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from . import tools
from .sim import DESIGNS

mcp = MCPServer("rtl-debug")


def _design(name: str) -> str:
    if name not in {p.name for p in DESIGNS.iterdir() if p.is_dir()}:
        raise ValueError(f"unknown design '{name}'")
    return name


@mcp.tool()
def list_designs() -> list[str]:
    """Names of the designs that have a testbench."""
    return sorted(p.name for p in DESIGNS.iterdir() if p.is_dir())


@mcp.tool()
def read_design(design: str) -> str:
    """The specification and the numbered reference source of a design."""
    d = DESIGNS / _design(design)
    return (d / "spec.md").read_text() + "\n" + tools.numbered((d / "dut.sv").read_text())


@mcp.tool()
def run_simulation(design: str, source: str, seeds: list[int]) -> str:
    """Compile SystemVerilog source and run the design's testbench with these random seeds."""
    return tools.run_simulation(_design(design), source, seeds[:20])


@mcp.tool()
def trace_drivers(source: str, signal: str, depth: int = 2) -> str:
    """Assignments that can change a signal, following its fan-in back `depth` levels."""
    return tools.trace_drivers(source, signal, min(depth, 4))


@mcp.tool()
def read_waveform(design: str, source: str, seed: int, signals: list[str], around: int) -> str:
    """Internal signal values around a failure time."""
    return tools.read_waveform(_design(design), source, seed, signals, around)


if __name__ == "__main__":
    mcp.run()

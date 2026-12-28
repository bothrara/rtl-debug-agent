"""Talk to the MCP server the way a real client does: over stdio."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from rtldebug.sim import DESIGNS


def test_client_can_find_a_bug_through_mcp():
    bad = (DESIGNS / "crc8" / "dut.sv").read_text().replace("8'h07", "8'h08")

    async def go():
        async with stdio_client(StdioServerParameters(command=sys.executable, args=["-m", "rtldebug.server"])) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = {t.name for t in (await s.list_tools()).tools}
                sim = await s.call_tool("run_simulation", {"design": "crc8", "source": bad, "seeds": [1]})
                drv = await s.call_tool("trace_drivers", {"source": bad, "signal": "crc"})
                return tools, sim.content[0].text, drv.content[0].text

    tools, sim, drv = asyncio.run(go())
    assert {"run_simulation", "trace_drivers", "read_waveform"} <= tools
    assert sim.startswith("FAIL") and "8'h08" in drv

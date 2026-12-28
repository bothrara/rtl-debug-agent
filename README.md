# rtl-debug-agent

An LLM agent that debugs SystemVerilog. Give it a design whose testbench fails, and it runs the simulation, follows the
failing signal back through the code, patches the source and simulates again until every check passes.

Hardware bugs are awkward for a language model because the failure shows up at an output many cycles after the wrong
line did its damage. So the agent gets the tools a verification engineer uses, and nothing counts as fixed until the
simulator agrees.

## Results

120 buggy designs, 1 to 3 injected bugs each, model `claude-haiku-4-5` with hidden reasoning turned off.
A case counts as fixed only if the patched design also passes **20 random seeds the agent never saw**.

| Method | Fixed | 95% interval | 1 bug | 2 bugs | 3 bugs | Model calls | Seconds |
|---|---|---|---|---|---|---|---|
| One prompt (source, spec, failure log) | 72/120 (60%) | 51% to 68% | 26/40 | 22/40 | 24/40 | 1.0 | 7 |
| Agent without patch splitting | 91/120 (76%) | 67% to 83% | 35/40 | 26/40 | 30/40 | 3.1 | 26 |
| **Full agent** | **107/120 (89%)** | 82% to 94% | 36/40 | 35/40 | 36/40 | 2.0 | 17 |

The full agent fixed 36 cases that one prompt missed and lost 1 (exact McNemar p < 0.001). Every run is in
`results/runs.jsonl`; `python -m rtldebug.report` rebuilds the numbers.

## How it works

```mermaid
flowchart LR
  A[reproduce] --> B[think]
  B -->|tool call| C[investigate]
  C --> B
  B -->|patch| D[verify]
  D -->|all checks pass| E[done]
  D -->|still failing| B
  D -->|two failed patches| F[review]
  F --> D
```

* **Tools** (`rtldebug/tools.py`): run the simulation, trace what drives a signal, read a waveform, edit lines.
  `trace_drivers` walks the [slang](https://github.com/MikePopoloski/slang) syntax tree and lists each assignment with
  the conditions that guard it.
* **Patch splitting**: the model often sends the right edit together with wrong ones. When a patch fails, `verify`
  simulates its parts and keeps the part that moves the first failure later.
* **Edit pool**: one bug can hide the fix of another, so failed edits are kept and tried together with later ones.
* **Review**: after two failed patches the agent drops its theories and reads the code again line by line.
  The middle row of the table runs without splitting, the edit pool and this review.
* **MCP server** (`rtldebug/server.py`): the same tools for Claude Code or any other MCP client.

## The benchmark

`designs/` holds 8 small designs (ALU, arbiter, CRC-8, FIFO, multiplier, sequence detector, skid buffer, UART
transmitter). Each has a short specification and a randomized self-checking testbench.

`rtldebug/mutate.py` injects bugs through the syntax tree: wrong operators, missing negations, inverted conditions,
swapped branches, wrong constants and wrong bit indexes. A case is kept only if it compiles, fails, and each of its bugs
fails on its own. The agent was tuned on a separate set of 48 cases (`results/dev.jsonl`), then frozen.

## Run it

Needs Python 3.11+, [Icarus Verilog](https://github.com/steveicarus/iverilog) 12 or newer and, for the agent, the
Claude Code command line signed in. The tests need no model.

```bash
pip install -e ".[dev]"
pytest -q
python -m rtldebug.bench --limit 5 --out /tmp/runs.jsonl   # calls the model
claude mcp add rtl-debug -- python -m rtldebug.server
```

## Limits

* The designs are 29 to 62 lines long. Industrial blocks are far bigger, and this says nothing about them yet.
* Injected bugs are one-token mistakes. Real bugs are often missing logic or a misread specification.
* The tuning set uses different bugs but the same 8 designs, so results on new designs may be lower.
* The one-prompt baseline gets one try, while the agent gets up to 8 steps and more simulator time.
* 9 of the 13 misses are in two designs, the skid buffer and the UART. In one more case the patch passed the seeds the
  agent saw but failed the hidden ones.

Built with Claude Code.

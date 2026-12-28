"""Model access. Uses the Claude Code command line in headless mode, so no API key is stored here."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time

MODEL = os.environ.get("RTLDEBUG_MODEL", "claude-haiku-4-5")
THINKING = os.environ.get("RTLDEBUG_THINKING", "0")  # hidden reasoning tokens per call


class Usage(dict):
    def add(self, d: dict) -> None:
        for k, v in d.items():
            self[k] = self.get(k, 0) + v


def ask(system: str, prompt: str, usage: Usage, retries: int = 3) -> str:
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "json", "--system-prompt", system,
           "--tools", "", "--strict-mcp-config", "--no-session-persistence"]
    for k in range(retries):
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=150, cwd="/tmp",
                               env={**os.environ, "MAX_THINKING_TOKENS": THINKING})
            j = json.loads(r.stdout)
            if not j.get("is_error"):
                u = j["usage"]
                usage.add(dict(calls=1, output_tokens=u["output_tokens"],
                               input_tokens=u["input_tokens"] + u.get("cache_read_input_tokens", 0)
                               + u.get("cache_creation_input_tokens", 0)))
                return j["result"]
        except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError):
            pass
        time.sleep(4 * (k + 1))
    raise RuntimeError("model call failed")


def last_json(text: str) -> dict:
    """The last top-level JSON object in a reply."""
    best = None
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = json.JSONDecoder().raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and ("tool" in obj or "edits" in obj):
            best = obj
            if "edits" in obj:
                break
    if best is None:
        raise ValueError("no JSON action in the reply")
    return best

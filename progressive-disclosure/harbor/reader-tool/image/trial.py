"""One trial, inside the container. Reads VERSION, MODEL, MAX_CALLS and /logs/agent/question.txt.

Writes row.json, history.json and calls.jsonl, the server's own record, to /logs/agent.
With SCRIPTED set, the question holds several messages split by a line of three dashes.
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

VERSION = os.environ["VERSION"]
os.environ["FAST_AGENT_READER_TOOL"] = VERSION if VERSION in ("less", "read_result", "slice_file") else ""

from fast_agent import FastAgent  # noqa: E402  (reads the setting on import)
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

out, closed = Path("/logs/agent"), VERSION == "closed"
question = (out / "question.txt").read_text(encoding="utf-8")
workspace = {
    "command": sys.executable,
    "args": ["/opt/experiment/server.py"],
    "env": {"CALL_LOG": str(out / "calls.jsonl")},
}
config = {
    "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
    "ptc": {"enabled": False},
    "mcp": {"servers": {"workspace": workspace}},
}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
fast = FastAgent("reader-tool", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


@fast.agent(
    name="worker",
    servers=[] if closed else ["workspace"],
    harness_tools=not closed,
    shell=False,
    model=os.environ["MODEL"],
    instruction="You answer questions about an engineering handbook and about the services a team runs."
    + ("" if closed else " Use the resources and tools you need."),
    # fast-agent makes one more model call than max_iterations.
    request_params=RequestParams(max_iterations=int(os.environ["MAX_CALLS"]) - 1),
)
async def worker() -> None:
    return None


async def main() -> None:
    async with fast.run() as app:
        agent = app.worker
        tools = {t.name: sorted((t.input_schema or {}).get("properties", {})) for t in (await agent.list_tools()).tools}
        start, answer, error = time.time(), "", None
        try:
            for message in question.split("\n---\n") if os.environ.get("SCRIPTED") else [question]:
                answer = str(await agent.send(message))
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"[:300]
        usage = agent.usage_accumulator.get_summary() if agent.usage_accumulator else {}
        (out / "history.json").write_text(to_json(agent.message_history), encoding="utf-8")
    row = {
        "answer": answer[:600],
        "error": error,
        "seconds": round(time.time() - start, 1),
        "input_tokens": (usage.get("prompt") or {}).get("total"),
        "output_tokens": (usage.get("completion") or {}).get("total"),
        "usage": {k: v for k, v in usage.items() if k in ("prompt", "completion")},
        "tools": tools,
    }
    (out / "row.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")


asyncio.run(main())

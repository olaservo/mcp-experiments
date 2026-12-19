"""One trial: run_one.py <version> <task> <sample> <out folder>

version: params, less, read_result, or closed (no tools, the memory check). MODEL picks the model.
Run it with the Python of the fast-agent build named in the README. Writes <label>.json, <label>.history.json
and <label>.calls.jsonl, the server's own record.
"""

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

VERSION, TASK, SAMPLE, OUT = sys.argv[1:5]
os.environ["FAST_AGENT_READER_TOOL"] = VERSION if VERSION in ("less", "read_result") else ""

from fast_agent import FastAgent  # noqa: E402  (reads the setting on import)
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

from tasks import TASKS, correct  # noqa: E402

here = Path(__file__).resolve().parent
out = Path(OUT).resolve()
out.mkdir(parents=True, exist_ok=True)
label = f"{VERSION}-{TASK}-{SAMPLE}"
model = os.environ.get("MODEL", "hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:fireworks-ai")
closed = VERSION == "closed"
calls = out / f"{label}.calls.jsonl"
calls.unlink(missing_ok=True)
work = Path(tempfile.mkdtemp(prefix="reader-tool-"))
(work / "fastagent.config.yaml").write_text(
    json.dumps(
        {
            "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
            "ptc": {"enabled": False},
            "mcp": {
                "servers": {
                    "workspace": {
                        "command": sys.executable,
                        "args": [str(here / "server.py")],
                        "env": {"CALL_LOG": str(calls)},
                    }
                }
            },
        }
    ),
    encoding="utf-8",
)
fast = FastAgent("reader-tool", parse_cli_args=False, quiet=True, config_path=str(work / "fastagent.config.yaml"))


@fast.agent(
    name="worker",
    servers=[] if closed else ["workspace"],
    harness_tools=not closed,
    shell=False,
    cwd=work,
    model=model,
    instruction="You answer questions about an engineering handbook and about the services a team runs."
    + ("" if closed else " Use the resources and tools you need."),
    request_params=RequestParams(max_iterations=30),
)
async def worker() -> None:
    return None


async def main() -> None:
    question = os.environ.get("SCRIPT") or TASKS[TASK][0]
    async with fast.run() as app:
        agent = app.worker
        tools = {t.name: sorted((t.input_schema or {}).get("properties", {})) for t in (await agent.list_tools()).tools}
        start, error = time.time(), None
        try:
            answer = str(await asyncio.wait_for(agent.send(question), timeout=420))
        except Exception as exc:  # noqa: BLE001
            answer, error = "", f"{type(exc).__name__}: {exc}"[:300]
        usage = agent.usage_accumulator.get_summary() if agent.usage_accumulator else {}
        record = {
            "version": VERSION,
            "task": TASK,
            "sample": int(SAMPLE),
            "model": model,
            "correct": correct(TASK, answer),
            "answer": answer[:600],
            "error": error,
            "seconds": round(time.time() - start, 1),
            "input_tokens": (usage.get("prompt") or {}).get("total"),
            "output_tokens": (usage.get("completion") or {}).get("total"),
            "tools": tools,
        }
        (out / f"{label}.history.json").write_text(to_json(agent.message_history), encoding="utf-8")
    (out / f"{label}.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")


asyncio.run(main())

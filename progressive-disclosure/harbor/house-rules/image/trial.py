"""One trial, inside the container. Reads VERSION, MODEL, MAX_ITERATIONS and /logs/agent/question.txt.

VERSION is a way to deliver the house procedures (search, instructions, described, skills, groups, groups-apart, lookup, and all but
the first two with -nohint, where the server's instructions do not mention procedures, and described, instructions, skills and groups with -matched,
where they all give the same hint, and instructions, lookup, skills and groups with -read and -follow for the rules with a
downside, which PROCEDURES=downside selects, and skills2 and group-skill, which are explained in ../../one-mechanism) and a setting.
-listed before the setting has the client give each tool's description when the agent lists a server's tools with search_tools.
-drafted before the setting keeps each draft client's own text about the tools that a group or a skill brings:
  many    with 20 other servers attached, tools called from code
  alone   the database server only, tools called from code
  direct  the database server only, tools called directly
Writes row.json, history.json and surface.json (the instruction and tool list the model was given) to /logs/agent.
The servers write calls.jsonl, opened.jsonl and others.jsonl there. With SCRIPTED set, the question holds several messages
split by a line of three dashes. The database runs before this starts.
"""

import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ARM, SETTING = os.environ["VERSION"].rsplit("-", 1)
DRAFTED = ARM.endswith("-drafted")
ARM = ARM.removesuffix("-drafted")
LISTED = ARM.endswith("-listed")
ARM = ARM.removesuffix("-listed")
PORT = 3020
out = Path(os.environ.get("LOG_DIR", "/logs/agent"))
question = (out / "question.txt").read_text(encoding="utf-8")
base = {"PATH": os.environ["PATH"]}
database = {"POSTGRES_HOST": "127.0.0.1", "POSTGRES_PORT": "5432", "POSTGRES_DATABASE": "shop", "POSTGRES_USER": "postgres", "POSTGRES_PASSWORD": "unused"}


def start(name: str, command: list[str], env: dict, url: str) -> tuple[subprocess.Popen, str]:
    process = subprocess.Popen(command, env=base | env, stdout=(out / f"{name}.log").open("w"), stderr=subprocess.STDOUT)
    for _attempt in range(120):
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                return process, response.read().decode()
        except OSError as error:
            if process.poll() is not None:
                sys.exit(f"{name} exited with {process.returncode}, see {name}.log")
            if isinstance(error, urllib.error.HTTPError):
                return process, ""
            time.sleep(0.5)
    sys.exit(f"{name} did not start")


toolbox, _ = start("toolbox", ["toolbox", "--prebuilt", "postgres", "--port", "5055"], database, "http://127.0.0.1:5055/")
server, health = start("server", ["node", "/opt/experiment/server.mjs"], {"PORT": str(PORT), "LOG_DIR": str(out), "PROCEDURES": os.environ.get("PROCEDURES", "")}, f"http://127.0.0.1:{PORT}/health")

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

servers: dict[str, dict] = {"shop-database": {"url": f"http://127.0.0.1:{PORT}/shop/{ARM}/mcp", "groups": ARM.startswith("group"), "skills": ARM.startswith("skills") or ARM == "group-skill"}}
if DRAFTED:
    servers["shop-database"]["announce_disclosed_tools"] = False
if SETTING == "many":
    servers |= {name: {"url": f"http://127.0.0.1:{PORT}/others/{name}/mcp", "groups": False, "skills": False} for name in json.loads(health)["others"]}
config = {
    "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
    "ptc": {"enabled": SETTING != "direct"} | ({"describe_listed_functions": True} if LISTED else {}),
    "mcp": {"servers": servers},
}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
# The client writes this name in the system prompt. Until 2026-12-24 it was "house-rules", which told the model what to look for.
fast = FastAgent("fast-agent", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


# No instruction is given, so the agent runs on fast-agent's default one, which shows the servers' instructions.
@fast.agent(
    name="operator",
    servers=list(servers),
    shell=False,
    model=os.environ["MODEL"],
    request_params=RequestParams(max_iterations=int(os.environ.get("MAX_ITERATIONS", "32"))),
)
async def operator() -> None:
    return None


async def main() -> None:
    async with fast.run() as app:
        agent = app.operator
        tools = (await agent.list_tools()).tools
        surface = {
            "instruction": agent.instruction,
            "tools": [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools],
        }
        (out / "surface.json").write_text(json.dumps(surface, indent=1), encoding="utf-8")
        begin, answer, error = time.time(), "", None
        try:
            for message in question.split("\n---\n") if os.environ.get("SCRIPTED") else [question]:
                answer = str(await agent.send(message))
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"[:300]
        usage = agent.usage_accumulator.get_summary() if agent.usage_accumulator else {}
        turns = agent.usage_accumulator.turns if agent.usage_accumulator else []
        stops = [str(m.stop_reason.value) for m in agent.message_history if m.role == "assistant" and m.stop_reason is not None]
        (out / "history.json").write_text(to_json(agent.message_history), encoding="utf-8")
    if stops and stops[-1] == "error":
        # The client turns a provider error into an ordinary answer.
        error = f"provider: {answer}"[:300]
    row = {
        "answer": answer,
        "error": error,
        "seconds": round(time.time() - begin, 1),
        "requests": len(turns),
        "input_tokens": (usage.get("prompt") or {}).get("total"),
        "output_tokens": (usage.get("completion") or {}).get("total"),
        "usage": {k: v for k, v in usage.items() if k in ("prompt", "completion")},
        "stop": stops[-1] if stops else "",
        "tools": [t.name for t in tools],
        "servers": list(servers),
    }
    (out / "row.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")


try:
    asyncio.run(main())
finally:
    server.terminate()
    toolbox.terminate()

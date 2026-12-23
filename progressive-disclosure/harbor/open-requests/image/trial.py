"""One trial, inside the container. Reads VERSION, MODEL, MAX_ITERATIONS and /logs/agent/question.txt.

VERSION is an arm and a scope, such as ptc-search-cf or ptc-groups-many, or no-tools.
Writes row.json, history.json and surface.json (the instruction and tool list the model was given) to /logs/agent.
The servers write calls.jsonl (requests sent to Cloudflare) and others.jsonl (calls to the other servers) there.
With SCRIPTED set, the question holds several messages split by a line of three dashes.
"""

import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

VERSION = os.environ["VERSION"]
ARM, _, SCOPE = ("no-tools", "", "") if VERSION == "no-tools" else VERSION.rpartition("-")
VARIANT = {"ptc-search": "flat", "ptc-groups": "opt2-rec", "ptc-search-listed": "flat-listed"}
PORT = int(os.environ.get("PORT", "3020"))
out = Path(os.environ.get("LOG_DIR", "/logs/agent"))
question = (out / "question.txt").read_text(encoding="utf-8")
account = os.environ.get("CLOUDFLARE_EVAL_ACCOUNT_ID", "")
# The token goes to the server process only. This process and the sandbox it starts do not keep it.
token = os.environ.pop("CLOUDFLARE_EVAL_API_TOKEN", "")
if ARM != "no-tools" and not token and not os.environ.get("DRY"):
    sys.exit("CLOUDFLARE_EVAL_API_TOKEN is not set")

others: list[str] = []
server = None
if ARM != "no-tools":
    server_env = {"PATH": os.environ["PATH"], "PORT": str(PORT), "LOG_DIR": str(out)}
    server_env |= {k: os.environ[k] for k in ("OTHERS_DIR", "ALLOW_SUBSET") if k in os.environ}
    if token:
        server_env |= {"CLOUDFLARE_EVAL_API_TOKEN": token, "CLOUDFLARE_EVAL_ACCOUNT_ID": account}
    server = subprocess.Popen(
        ["node", os.environ.get("SERVER", "/opt/experiment/server.mjs")], env=server_env, stdout=(out / "server.log").open("w"), stderr=subprocess.STDOUT
    )
    for _attempt in range(120):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as response:
                others = json.loads(response.read())["others"]
            break
        except OSError:
            if server.poll() is not None:
                sys.exit(f"the server exited with {server.returncode}, see server.log")
            time.sleep(0.5)
    else:
        sys.exit("the server did not start")
del token

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

servers: dict[str, dict] = {}
if ARM != "no-tools":
    # Skills over MCP are off for every server: the flat server lists five skills and the groups build two, and no arm
    # should differ in that. The other servers never get the Groups extension.
    servers["cloudflare"] = {"url": f"http://127.0.0.1:{PORT}/cloudflare/{VARIANT[ARM]}/mcp", "groups": ARM == "ptc-groups", "skills": False}
    if SCOPE == "many":
        servers |= {name: {"url": f"http://127.0.0.1:{PORT}/others/{name}/mcp", "groups": False, "skills": False} for name in others}
config = {
    "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
    # Programmatic tool calling in every arm, with search_tools as fast-agent ships it: stubs past 32 KiB are deferred.
    "ptc": {"enabled": ARM != "no-tools"},
    "mcp": {"servers": servers},
}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
fast = FastAgent("open-requests", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


# No instruction is given, so the agent runs on fast-agent's default one, which shows the servers' instructions.
@fast.agent(
    name="operator",
    servers=list(servers),
    shell=False,
    model=os.environ["MODEL"],
    request_params=RequestParams(max_iterations=int(os.environ.get("MAX_ITERATIONS", "16"))),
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
        start, answer, error = time.time(), "", None
        scripted = bool(os.environ.get("SCRIPTED"))
        try:
            for index, message in enumerate(question.split("\n---\n") if scripted else [question]):
                # The user gives the account first, as in the earlier run on this account.
                first = f"My Cloudflare account ID is {account}. " if index == 0 and account and not scripted else ""
                answer = str(await agent.send(first + message))
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"[:300]
        usage = agent.usage_accumulator.get_summary() if agent.usage_accumulator else {}
        turns = agent.usage_accumulator.turns if agent.usage_accumulator else []
        stops = [str(m.stop_reason.value) for m in agent.message_history if m.role == "assistant" and m.stop_reason is not None]
        (out / "history.json").write_text(to_json(agent.message_history), encoding="utf-8")
    row = {
        "answer": answer,
        "error": error,
        "seconds": round(time.time() - start, 1),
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
    if server is not None:
        server.terminate()

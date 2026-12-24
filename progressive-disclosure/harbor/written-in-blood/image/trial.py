"""One trial, inside the container. Reads VERSION, MODEL, MAX_ITERATIONS, ROUNDS, INPUT_LIMIT and /logs/agent/question.txt.

VERSION is an arm (skills, groups, search or compiler) and a setup (many or alone), or no-manuals or given.
In every arm but compiler, an answer the compiler refuses is followed by its errors, at most ROUNDS times.
Writes row.json, history.json and surface.json (the instruction and tool list the model was given) to /logs/agent.
The servers write pages.jsonl, searches.jsonl and others.jsonl there, and row.json has a copy of all three.
With SCRIPTED set, the question holds several messages split by a line of three dashes.
"""

import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from program import compile_errors, extract  # noqa: E402

VERSION = os.environ["VERSION"]
ARM, _, SETUP = VERSION.rpartition("-") if VERSION.endswith(("-many", "-alone")) else (VERSION, "", "")
PORT = int(os.environ.get("PORT", "3020"))
ROUNDS = int(os.environ.get("ROUNDS", "3"))
# No further round after this many input tokens in all.
INPUT_LIMIT = int(os.environ.get("INPUT_LIMIT", "3000000"))
out = Path(os.environ.get("LOG_DIR", "/logs/agent"))
question = (out / "question.txt").read_text(encoding="utf-8")
scripted = bool(os.environ.get("SCRIPTED"))
docs = ARM in ("skills", "groups", "search")
given = json.loads((HERE / "given.json").read_text(encoding="utf-8")).get(hashlib.sha256(question.encode()).hexdigest()) if ARM == "given" else None
if ARM == "given" and given is None and not scripted:
    sys.exit("no pages for this request")

health: dict = {"products": [], "others": []}
server = None
if docs or SETUP == "many":
    env = {"PATH": os.environ["PATH"], "PORT": str(PORT), "LOG_DIR": str(out), "DATA_DIR": str(HERE), "DOCS": "1" if docs else ""}
    server = subprocess.Popen(["node", str(HERE / "server.mjs")], env=env, stdout=(out / "server.log").open("w"), stderr=subprocess.STDOUT)
    for _attempt in range(120):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as response:
                health = json.loads(response.read())
            break
        except OSError:
            if server.poll() is not None:
                sys.exit(f"the server exited with {server.returncode}, see server.log")
            time.sleep(0.5)
    else:
        sys.exit("the server did not start")
if ARM == "compiler":
    # This arm has a shell. The other arms' pages, and which pages a request needs, are not for it to find.
    for name in ("manuals.json", "groups.json", "given.json", "server.mjs", "runner.py"):
        (HERE / name).unlink()
    subprocess.run(["blood", "new", "app", "--lib"], check=True, stdout=subprocess.DEVNULL)

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

servers: dict[str, dict] = {}
if docs:
    for name in health["products"] if SETUP == "many" else ["blood"]:
        servers[name] = {"url": f"http://127.0.0.1:{PORT}/docs/{name}/{ARM}/mcp", "groups": ARM == "groups", "skills": ARM == "skills"}
if SETUP == "many":
    servers |= {name: {"url": f"http://127.0.0.1:{PORT}/others/{name}/mcp", "groups": False, "skills": False} for name in health["others"]}
tools_on = ARM not in ("no-manuals", "given")
config = {
    "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
    # Programmatic tool calling in every arm, with search_tools as fast-agent ships it: stubs past 32 KiB are deferred.
    "ptc": {"enabled": tools_on},
    # Whole pages. The default cuts a resource at 4,000 characters, and a skill or a tool result is not cut there.
    "harness_tools": {"resource_max_chars": 0},
    "mcp": {"servers": servers},
}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
shutil.copytree(HERE / "model-overlays", ".fast-agent/model-overlays", dirs_exist_ok=True)
fast = FastAgent("written-in-blood", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


# No instruction is given, so the agent runs on fast-agent's default one.
@fast.agent(
    name="programmer",
    servers=list(servers),
    shell=ARM == "compiler",
    harness_tools=tools_on,
    model=os.environ["MODEL"],
    request_params=RequestParams(max_iterations=int(os.environ.get("MAX_ITERATIONS", "48"))),
)
async def programmer() -> None:
    return None


REPLY = "Reply with the complete file in one code block."
INSTALLED = (
    "Blood 0.0.20 is installed here as `blood`, and `app/` is a new package. There is no network, so add Blood's own packages "
    "with `blood pkg add NAME --offline`. Their source is in `/src/pkg`."
)


def lines(name: str) -> list[dict]:
    path = out / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


async def main() -> None:
    async with fast.run() as app:
        agent = app.programmer
        tools = (await agent.list_tools()).tools
        surface = {
            "instruction": agent.instruction,
            "tools": [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools],
        }
        (out / "surface.json").write_text(json.dumps(surface, indent=1), encoding="utf-8")
        start, answer, error, rounds = time.time(), "", None, []
        try:
            if scripted:
                for message in question.split("\n---\n"):
                    answer = str(await agent.send(message))
            else:
                message = "\n\n".join(filter(None, [given, question.strip(), INSTALLED if ARM == "compiler" else None, REPLY]))
                for attempt in range(ROUNDS + 1):
                    answer = str(await agent.send(message))
                    errors = None if ARM == "compiler" else await asyncio.to_thread(compile_errors, extract(answer))
                    rounds.append({"answer": answer, "errors": errors})
                    if errors is None or attempt == ROUNDS:
                        break
                    if ((agent.usage_accumulator.get_summary().get("prompt") or {}).get("total") or 0) > INPUT_LIMIT:
                        error = "over the input token limit"
                        break
                    message = f"The compiler refuses it:\n\n```\n{errors}\n```\n\nReply with the complete corrected file."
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
        "rounds": rounds,
        "pages": lines("pages.jsonl"),
        "searches": lines("searches.jsonl"),
        "others": lines("others.jsonl"),
    }
    (out / "row.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")


try:
    asyncio.run(main())
finally:
    if server is not None:
        server.terminate()

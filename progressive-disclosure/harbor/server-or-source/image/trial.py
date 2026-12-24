"""One trial, inside the container. Reads VERSION, MODEL, MAX_ITERATIONS and /logs/agent/question.txt.

VERSION is compiler-only, files, repo, skills, groups or both. Every version has a shell, the `blood` command and the package
/work/app, and gets one message. The program is taken from /work/app/app.blood, also when the trial reaches the cap of calls.
Writes row.json, history.json and surface.json (the instruction and tool list the model was given) to /logs/agent. The server
writes pages.jsonl there and the `blood` command blood.jsonl. With SCRIPTED set, the question holds several messages split by
a line of three dashes.
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE, WORK = Path(__file__).parent, Path("/work")
GIVEN, APP = HERE / "given", WORK / "app"
# Out of the environment, so the agent's shell does not name the version.
VERSION, MODEL, CAP = os.environ.pop("VERSION"), os.environ.pop("MODEL"), int(os.environ.pop("MAX_ITERATIONS", "100"))
SERVED = {"skills": "skills", "groups": "groups", "both": "skills"}.get(VERSION)
PORT = int(os.environ.get("PORT", "3020"))
REPO = "https://github.com/anomalyco/blood"
out = Path(os.environ.get("LOG_DIR", "/logs/agent"))
question = (out / "question.txt").read_text(encoding="utf-8")
scripted = bool(os.environ.get("SCRIPTED"))

SETUP = (
    "You can work on this machine. Blood 0.0.20 is installed as `blood`, with the commands `check`, `test`, `run`, `build`, `lint` and "
    "`pkg`. `/work/app` is a new package. Blood's own packages can be added to it with `blood pkg add NAME`. There is no other internet "
    "access. Write the program in `/work/app/app.blood`. When you are done, leave it there and say so. There is no need to repeat it in your answer."
)
FROM = {
    "files": "Blood's documentation is in the folder `/work/blood-docs`.",
    "repo": f"Blood's repository is {REPO}, and it can be cloned from here. The release is tagged v0.0.20.",
    "served": "Blood's documentation is on the connected MCP server `blood`.",
}
SOURCES = {"files": ["files"], "repo": ["repo"], "skills": ["served"], "groups": ["served"], "both": ["repo", "served"]}.get(VERSION, [])

subprocess.run(["blood-service"], check=True, timeout=30)
APP.mkdir()
(APP / "package.blood").write_text('Package {\n    name: "app"\n    version: "0.1.0"\n}\n', encoding="utf-8")
(APP / "app.blood").write_text("namespace app\n", encoding="utf-8")
empty = (APP / "app.blood").read_text(encoding="utf-8")

server = None
if SERVED:
    env = {"PATH": os.environ["PATH"], "PORT": str(PORT), "LOG_DIR": str(out), "DATA_DIR": str(GIVEN), "DOCS": "1"}
    server = subprocess.Popen(["node", str(HERE / "server.mjs")], env=env, stdout=(out / "server.log").open("w"), stderr=subprocess.STDOUT)
    for _attempt in range(120):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2):
                break
        except OSError:
            if server.poll() is not None:
                sys.exit(f"the server exited with {server.returncode}, see server.log")
            time.sleep(0.5)
    else:
        sys.exit("the server did not start")
if "files" in SOURCES:
    shutil.move(GIVEN / "docs", WORK / "blood-docs")
if "repo" in SOURCES:
    shutil.move(GIVEN / "blood.git", HERE / "blood.git")
    for address in (REPO, REPO + ".git"):
        subprocess.run(["git", "config", "--global", "--add", f"url.file://{HERE}/blood.git.insteadOf", address], check=True)
# The server has read its pages. Nothing that belongs to another version stays on disk, nor this program, which names them.
shutil.rmtree(GIVEN)
(HERE / "server.mjs").unlink()
Path(__file__).unlink()

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.prompt_serialization import to_json  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

servers = {"blood": {"url": f"http://127.0.0.1:{PORT}/docs/blood/{SERVED}/mcp", "groups": SERVED == "groups", "skills": SERVED == "skills"}} if SERVED else {}
config = {
    "logger": {"progress_display": False, "show_chat": False, "show_tools": False},
    "ptc": {"enabled": True},
    # Whole pages. The default cuts a resource at 4,000 characters, and a skill or a tool result is not cut there.
    "harness_tools": {"resource_max_chars": 0},
    "mcp": {"servers": servers},
}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
fast = FastAgent("server-or-source", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


# No instruction is given, so the agent runs on fast-agent's default one.
@fast.agent(
    name="programmer",
    servers=list(servers),
    shell=True,
    harness_tools=True,
    model=MODEL,
    request_params=RequestParams(max_iterations=CAP),
)
async def programmer() -> None:
    return None


async def main() -> None:
    async with fast.run() as app:
        agent = app.programmer
        tools = (await agent.list_tools()).tools
        surface = {"instruction": agent.instruction, "tools": [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools]}
        (out / "surface.json").write_text(json.dumps(surface, indent=1), encoding="utf-8")
        start, final, error = time.time(), "", None
        messages = question.split("\n---\n") if scripted else ["\n\n".join([question.strip(), SETUP, *(FROM[s] for s in SOURCES)])]
        try:
            for message in messages:
                final = str(await agent.send(message))
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"[:300]
        seconds = round(time.time() - start, 1)
        usage = agent.usage_accumulator.get_summary() if agent.usage_accumulator else {}
        turns = agent.usage_accumulator.turns if agent.usage_accumulator else []
        stops = [str(m.stop_reason.value) for m in agent.message_history if m.role == "assistant" and m.stop_reason is not None]
        (out / "history.json").write_text(to_json(agent.message_history), encoding="utf-8")
    file = APP / "app.blood"
    program = file.read_text(encoding="utf-8", errors="replace") if file.exists() else ""
    row = {
        "answer": program if program.strip() != empty.strip() else "",
        "final": final,
        "error": error,
        "seconds": seconds,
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

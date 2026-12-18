"""Long-call signals, first step: one run in WSL against its own test server.

Usage: run_lcs.py ARM TASK_ID MODEL LABEL   (run with /var/tmp/task-streams/fa-cg-stock/.venv, stock v0.10.83)

ARM   none          every function is async (stock), and no text says how long a call takes.
      description   as none, and the descriptions of the two long tools add LONG_NOTE (server_lcs.py).
TASK_ID  an id from tasks_lcs.TASKS. check lists the tools, checks the arm's text and exits, with no model call.
         probe runs PROBE_CODE in exec_sandbox through the passthrough model, with no model call: two reports
         together, then a status check and an audit of a closed store. check and probe need MODEL passthrough.

The run starts server_lcs.py on a free port, sends the task's prompt as one turn, and stops. Calls from code
block until their task ends, as in stock fast-agent. Outputs in runs/LABEL/: summary.json, history.json,
tools.json and calls.jsonl (the server's log). score_lcs.py scores them.
"""

import asyncio
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from fast_agent import FastAgent
from fast_agent.mcp.tasks_manager import use_interactive_task_detach
from fast_agent.types import RequestParams

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tasks_lcs as data  # noqa: E402

ARM, TASK_ID, MODEL, LABEL = (a.strip() for a in sys.argv[1:5])
BUILD = "/var/tmp/task-streams/fa-cg-stock"
assert str(Path(sys.executable)).startswith(BUILD), f"run with {BUILD}/.venv, not {sys.executable}"
assert ARM in {"none", "description"}, ARM
assert (TASK_ID in {"check", "probe"}) == (MODEL == "passthrough"), "check and probe need MODEL passthrough"
PROBE_CODE = """import asyncio
a, b = await asyncio.gather(company__region_sales_report(region="EU", quarter="2026-Q3"), company__region_sales_report(region="US", quarter="2026-Q3"))
print("reports", a, b)
print("status", await company__store_status(store_id="S-102"))
try:
    print("audit", await company__store_audit(store_id="S-102"))
except Exception as e:
    print("audit raised", type(e).__name__, str(e)[:200])
print("open audit", await company__store_audit(store_id="S-101"))
"""
PROBE = {"id": "probe", "kind": "probe", "prompt": "***CALL_TOOL exec_sandbox " + json.dumps({"code": PROBE_CODE})}
TASK = PROBE if TASK_ID == "probe" else data.BY_ID.get(TASK_ID)
DEADLINE = 20 * 60
MAX_ITERATIONS = 40
DELAY = float(os.environ.get("LCS_DELAY", "60"))
LONG_NOTE = "This call can take minutes and may run as a task."
INSTRUCTION = "You answer questions about the company's sales and stores with the attached MCP server's tools. Keep replies short."
OUT = HERE / "runs" / LABEL


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def git_head(path: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


PORT = free_port()
TOKEN = secrets.token_hex(8)
OUT.mkdir(parents=True, exist_ok=True)
CONFIG = OUT / "fastagent.config.yaml"
CONFIG.write_text(
    f"""default_model: passthrough
session_history_window: 0
logger:
  level: error
  type: console
ptc:
  enabled: true
mcp:
  client:
    task_foreground_timeout_seconds: 30
  servers:
    company:
      url: http://127.0.0.1:{PORT}/{TOKEN}/mcp
      transport: http
      protocol_mode: modern
""",
    encoding="utf-8",
)
fast = FastAgent(f"lcs-{ARM}", config_path=str(CONFIG), parse_cli_args=False, quiet=True)


def write_summary(summary: dict) -> None:
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SUMMARY " + json.dumps(summary)[:2000], flush=True)


@fast.agent(name="runner", instruction=INSTRUCTION, servers=["company"], model=MODEL)
async def main() -> None:
    log_path = OUT / "calls.jsonl"
    env = {**os.environ, "LCS_DESCRIPTION": "1" if ARM == "description" else "0", "LCS_DELAY": str(DELAY), "LCS_TOKEN": TOKEN}
    server = subprocess.Popen([sys.executable, str(HERE / "server_lcs.py"), str(PORT), str(log_path)], env=env)
    try:
        # Wait for this run's own server to log that it is listening. If it could not bind the port, it exits.
        for _ in range(150):
            if server.poll() is not None:
                break
            if log_path.exists() and '"ev": "listening"' in log_path.read_text(encoding="utf-8"):
                break
            await asyncio.sleep(0.2)
        if server.poll() is not None or '"ev": "listening"' not in log_path.read_text(encoding="utf-8"):
            write_summary({"label": LABEL, "arm": ARM, "task": TASK_ID, "model": MODEL, "outcome": "setup_error",
                           "setup_error": "test server did not start", "rerun_eligible": True})
            sys.exit(3)
        base = {
            "experiment": "long-call-signals",
            "step": "first",
            "arm": ARM,
            "task": TASK_ID,
            "kind": TASK["kind"] if TASK else None,
            "model": MODEL,
            "label": LABEL,
            "delay_s": DELAY,
            "client_commit": git_head(BUILD),
            "client_build": BUILD,
            "deadline_s": DEADLINE,
            "max_iterations": MAX_ITERATIONS,
        }
        async with fast.run() as app:
            agent = app.runner
            tools = await agent.list_tools()
            dumped = [t.model_dump(mode="json", exclude_none=True) for t in tools.tools]
            (OUT / "tools.json").write_text(json.dumps(dumped, indent=2), encoding="utf-8")
            text = json.dumps(dumped)
            # Code mode lists one code tool whose description carries the server's tools. The note must be there
            # exactly in the description arm.
            ok = "region_sales_report" in text and "store_audit" in text and ((LONG_NOTE in text) == (ARM == "description"))
            if not ok:
                write_summary({**base, "outcome": "setup_error", "setup_error": "tool text does not match the arm"})
                sys.exit(3)
            if TASK_ID == "check":
                write_summary({**base, "outcome": "check_ok", "instruction": INSTRUCTION, "tools": [t["name"] for t in dumped]})
                return
            began = time.time()
            run_error = None
            cut = False
            try:
                with use_interactive_task_detach(agent.aggregator):
                    reply = await asyncio.wait_for(
                        agent.send(TASK["prompt"], RequestParams(max_iterations=MAX_ITERATIONS)), timeout=DEADLINE
                    )
            except TimeoutError:
                reply, cut = "", True
            except Exception as exc:
                reply, run_error = "", {"class": type(exc).__name__, "message": str(exc)[:400]}
            ended = time.time()
            calls: Counter[str] = Counter()
            code_runs = code_errors = model_calls = 0
            for message in agent.message_history:
                if message.role == "assistant":
                    model_calls += 1
                for call in (message.tool_calls or {}).values():
                    calls[call.params.name.split("__")[-1]] += 1
                    if call.params.name.endswith("exec_sandbox"):
                        code_runs += 1
                for result in (message.tool_results or {}).values():
                    if getattr(result, "is_error", False) or any("Traceback" in getattr(c, "text", "") for c in result.content):
                        code_errors += 1
            usage = agent.usage_accumulator
            from fast_agent.mcp.prompt_serialization import save_messages

            save_messages(list(agent.message_history), str(OUT / "history.json"))
            # After retries fast-agent returns a provider failure as an assistant reply with a fast-agent-error
            # channel, so it is not an exception here. Such a run is redone.
            provider_errors = sum(
                1 for m in agent.message_history if m.role == "assistant" and "fast-agent-error" in (m.channels or {})
            )
            write_summary({
                **base,
                "instruction": agent.instruction,
                "outcome": "cut_by_deadline" if cut else "run_error" if run_error else "provider_error" if provider_errors else "replied",
                "run_error": run_error,
                "provider_errors": provider_errors,
                "rerun_eligible": bool(run_error or provider_errors),
                "began_unix": round(began, 3),
                "ended_unix": round(ended, 3),
                "seconds": round(ended - began, 1),
                "model_calls": model_calls,
                "hit_max_iterations": model_calls >= MAX_ITERATIONS,
                "tool_calls": dict(calls),
                "code_runs": code_runs,
                "error_results": code_errors,
                "usage": usage.summary.model_dump(mode="json") if usage is not None else None,
                "final_reply": (reply or "").strip(),
            })
    finally:
        server.terminate()
        try:
            server.wait(10)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    asyncio.run(main())

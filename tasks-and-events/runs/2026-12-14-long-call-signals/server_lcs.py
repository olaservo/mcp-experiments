"""Test server for the long-call signals experiment: one process per run.

Usage: server_lcs.py PORT LOG_JSONL   env LCS_TOKEN (path prefix, so a run cannot reach another run's server),
       LCS_DESCRIPTION=1 for the description arm, LCS_DELAY seconds (default 60)

Four tools on fixed data from tasks_lcs.py, all read-only. region_sales_report and store_audit are long: when the
client declares the tasks extension, a call returns a task in "working" and the task completes after LCS_DELAY
seconds. It never returns a task already completed. Task IDs are random, as the spec requires. store_status and list_regions answer at once. Every call,
tasks/get and tasks/cancel is logged with its time, so the scorer can tell which long calls overlapped.

Built on the MCP Python SDK that fast-agent v0.10.83 installs (mcp 2.3.0), following the tasks wiring of
fast-agent's examples/mcp/tasks/playground/app.py at 0dd10d9c0.
"""

import asyncio
import json
import os
import secrets
import sys
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import uvicorn
from mcp.server.extension import Extension, MethodBinding
from mcp.server.mcpserver import MCPServer
from mcp.shared.exceptions import MCPError
from mcp_types import CallToolRequestParams, RequestParams, ToolAnnotations
from pydantic import Field
from starlette.applications import Starlette
from starlette.routing import Mount

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tasks_lcs as data  # noqa: E402

PORT = int(sys.argv[1])
LOG = open(sys.argv[2], "a", encoding="utf-8", buffering=1)
DESCRIPTION_ARM = os.environ.get("LCS_DESCRIPTION") == "1"
DELAY = float(os.environ.get("LCS_DELAY", "60"))
TOKEN = os.environ["LCS_TOKEN"]
TASKS_EXTENSION = "io.modelcontextprotocol/tasks"
INVALID_PARAMS = -32602
LONG_TOOLS = {"region_sales_report", "store_audit"}
LONG_NOTE = " This call can take minutes and may run as a task."
TERMINAL = {"completed", "failed", "cancelled"}


def log(event: str, **fields: Any) -> None:
    LOG.write(json.dumps({"ev": event, "t": time.time(), **fields}) + "\n")


def describe(text: str, long: bool) -> str:
    return text + (LONG_NOTE if long and DESCRIPTION_ARM else "")


def text_result(payload: dict, is_error: bool = False) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload)}],
        "structuredContent": payload,
        "isError": is_error,
        "resultType": "complete",
    }


def error_result(message: str) -> dict:
    return {"content": [{"type": "text", "text": message}], "isError": True, "resultType": "complete"}


def long_result(tool: str, args: dict) -> dict:
    if tool == "region_sales_report":
        region, quarter = str(args.get("region", "")).upper(), str(args.get("quarter", "")).upper()
        if not region or not quarter:
            return error_result("region and quarter are required.")
        return text_result(data.region_report(region, quarter))
    store = str(args.get("store_id", "")).upper()
    status = data.store_status(store)
    if status is None:
        return error_result(f"Unknown store {store}.")
    if status["status"] == "closed":
        return error_result(f"Store {store} is closed and cannot be audited.")
    return text_result(data.store_audit(store))


class Task:
    def __init__(self, task_id: str, tool: str, args: dict):
        self.task_id, self.tool, self.args = task_id, tool, args
        self.status = "working"
        self.created = datetime.now(UTC)
        self.updated = self.created
        self.result: dict | None = None
        self.runner: asyncio.Task | None = None

    def wire(self, kind: str) -> dict:
        out = {
            "taskId": self.task_id,
            "status": self.status,
            "createdAt": self.created.isoformat(),
            "lastUpdatedAt": self.updated.isoformat(),
            "ttlMs": None,
            "pollIntervalMs": 1000,
            "resultType": kind,
        }
        if kind == "complete" and self.status == "completed":
            out["result"] = self.result
        return out


TASKS: dict[str, Task] = {}


async def finish(task: Task) -> None:
    try:
        await asyncio.sleep(DELAY)
        task.result = long_result(task.tool, task.args)
        task.status = "completed"
        task.updated = datetime.now(UTC)
        log("done", task_id=task.task_id, tool=task.tool, args=task.args, is_error=task.result["isError"])
    except asyncio.CancelledError:
        pass


class GetParams(RequestParams):
    task_id: str = Field(alias="taskId")


class CancelParams(RequestParams):
    task_id: str = Field(alias="taskId")


def has_tasks(ctx) -> bool:
    caps = ctx.session.client_capabilities
    return caps is not None and caps.extensions is not None and TASKS_EXTENSION in caps.extensions


async def tasks_get(ctx, params: GetParams) -> dict:
    task = TASKS.get(params.task_id)
    if task is None:
        log("get", task_id=params.task_id, status="unknown")
        raise MCPError(INVALID_PARAMS, f"Unknown task {params.task_id}")
    log("get", task_id=task.task_id, status=task.status)
    return task.wire("complete")


async def tasks_cancel(ctx, params: CancelParams) -> dict:
    task = TASKS.get(params.task_id)
    if task is None:
        raise MCPError(INVALID_PARAMS, f"Unknown task {params.task_id}")
    if task.status not in TERMINAL:
        task.status = "cancelled"
        task.updated = datetime.now(UTC)
        if task.runner:
            task.runner.cancel()
    log("cancel", task_id=task.task_id, status=task.status)
    return {"resultType": "complete"}


class LongCalls(Extension):
    identifier = TASKS_EXTENSION

    def methods(self) -> list[MethodBinding]:
        return [MethodBinding("tasks/get", GetParams, tasks_get), MethodBinding("tasks/cancel", CancelParams, tasks_cancel)]

    async def intercept_tool_call(self, params: CallToolRequestParams, ctx, call_next):
        args = dict(params.arguments or {})
        if params.name in LONG_TOOLS and has_tasks(ctx):
            task = Task(secrets.token_urlsafe(12), params.name, args)
            TASKS[task.task_id] = task
            task.runner = asyncio.create_task(finish(task))
            log("call", tool=params.name, args=args, task_id=task.task_id)
            return task.wire("task")
        log("call", tool=params.name, args=args, task_id=None)
        if params.name in LONG_TOOLS:
            await asyncio.sleep(DELAY)
            out = long_result(params.name, args)
            log("done", task_id=None, tool=params.name, args=args, is_error=out["isError"])
            return out
        out = await call_next(ctx)
        log("done", task_id=None, tool=params.name, args=args, is_error=bool(getattr(out, "is_error", False) or (isinstance(out, dict) and out.get("isError"))))
        return out


server = MCPServer(
    name="company-data",
    version="1.0.0",
    instructions="Sales reports and store audits for the company's regions and stores.",
    extensions=[LongCalls()],
)
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


@server.tool(description=describe("The region codes that have sales data.", long=False), annotations=READ_ONLY)
async def list_regions() -> dict[str, Any]:
    return {"regions": sorted({r for _, r in data.STORES.values()} | {"EU", "US", "APAC", "LATAM", "NORDICS", "BENELUX"})}


@server.tool(
    description=describe("Sales report for one region and quarter, such as 2026-Q3: revenue in USD, units sold and the top product.", long=True),
    annotations=READ_ONLY,
)
async def region_sales_report(region: str, quarter: str) -> dict[str, Any]:
    return long_result("region_sales_report", {"region": region, "quarter": quarter})["structuredContent"]


@server.tool(description=describe("Whether a store is open or closed, and its region.", long=False), annotations=READ_ONLY)
async def store_status(store_id: str) -> dict[str, Any]:
    status = data.store_status(store_id.upper())
    if status is None:
        raise ValueError(f"Unknown store {store_id}.")
    return status


@server.tool(
    description=describe("Inventory audit of one store: shrinkage as a percent of stock, and the number of issues found.", long=True),
    annotations=READ_ONLY,
)
async def store_audit(store_id: str) -> dict[str, Any]:
    out = long_result("store_audit", {"store_id": store_id})
    if out["isError"]:
        raise ValueError(out["content"][0]["text"])
    return out["structuredContent"]


asgi = server.streamable_http_app(stateless_http=True, json_response=True)


@asynccontextmanager
async def lifespan(_app) -> AsyncIterator[None]:
    async with server.session_manager.run():
        log("listening", port=PORT)
        yield


app = Starlette(routes=[Mount(f"/{TOKEN}", app=asgi)], lifespan=lifespan)

if __name__ == "__main__":
    log("start", port=PORT, description_arm=DESCRIPTION_ARM, delay=DELAY)
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="error")

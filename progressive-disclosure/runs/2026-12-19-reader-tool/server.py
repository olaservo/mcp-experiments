"""The experiment's MCP server, over stdio. Core Resources and Tools only, plain text results.

CALL_LOG, if set, is a file that gets one JSON line for each read or call.
"""

import json
import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.resources import FunctionResource

data = Path(__file__).parent / "data"
sections = json.loads((data / "handbook.json").read_text(encoding="utf-8"))
logs = json.loads((data / "logs.json").read_text(encoding="utf-8"))
deployments = (data / "deployments.txt").read_text(encoding="utf-8").strip()
contents = "\n".join(
    f"{'  ' * s['depth']}- {s['title']} (handbook://section/{s['id']}): {s['opening']}" for s in sections
)


def record(kind: str, **what: object) -> None:
    if path := os.environ.get("CALL_LOG"):
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": kind, **what}) + "\n")


server = MCPServer("workspace")


def serve(uri: str, name: str, description: str, text: str) -> None:
    def read() -> str:
        record("read", uri=uri, chars=len(text))
        return text

    server.add_resource(FunctionResource(uri=uri, name=name, description=description, mime_type="text/plain", fn=read))


serve("handbook://contents", "Handbook contents", "Every section of the handbook, with its URI and opening sentence.", contents)
for s in sections:
    serve(f"handbook://section/{s['id']}", s["title"], "One section of the handbook.", s["text"])


def get_logs(service: str, since: str = "00:00", until: str = "24:00") -> str:
    if service not in logs:
        raise ValueError(f"Unknown service {service!r}. Services: {', '.join(logs)}.")
    text = "\n".join(x for x in logs[service] if since <= x.split()[1] and x.split()[1][:5] <= until) or "No log lines."
    record("get_logs", service=service, since=since, until=until, chars=len(text))
    return text


def list_deployments() -> str:
    record("list_deployments", chars=len(deployments))
    return deployments


server.add_tool(
    get_logs,
    description="Log lines for one service (checkout, search or accounts) on 2026-12-12, oldest first. "
    "`since` and `until` are optional times as HH:MM. Without them it returns the whole day.",
    structured_output=False,
)
server.add_tool(
    list_deployments,
    description="Every deployment of every service in 2026, oldest first, one per line.",
    structured_output=False,
)

if __name__ == "__main__":
    server.run()

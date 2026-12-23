"""Runs fixed plain queries through fast-agent's search_tools on the flat server and writes what comes back. No model.

Each query runs in its own sandbox cell, as code a model could write, at the default limit of 5 and at the most, 20.
The server runs as dry runs, so no account is needed. POSIX only, since programmatic tool calling is.

  node harbor/open-requests/bundle.mjs        # after npm run vendor:full
  uv run --project <fast-agent checkout> python harbor/open-requests/search_probe.py [--many] > results/open/search-probe[-many].json
"""

import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "3921"))
MANY = "--many" in sys.argv

# The queries were fixed before any of them ran, except "list queues". `wants` are the tools that list or read the thing asked for.
PROBES = [
    ("workers", "list workers", ["workers_list", "workers_legacy_scripts_list", "workers_scripts_search"]),
    ("workers", "read a worker's code", ["workers_get", "workers_legacy_scripts_get", "workers_legacy_scripts_content_get"]),
    ("workers", "worker settings and bindings", ["workers_get", "workers_legacy_scripts_settings_get", "workers_legacy_scripts_scriptAndVersionSettings_get", "workers_versions_get"]),
    ("workers", "list worker secrets", ["workers_secrets_list"]),
    ("workers", "worker cron triggers", ["workers_scripts_schedules_get"]),
    ("workers", "list worker deployments", ["workers_deployments_list"]),
    ("workers", "list worker versions", ["workers_versions_list", "workers_legacy_scripts_versions_list"]),
    ("kv", "list kv namespaces", ["kv_namespaces_list"]),
    ("kv", "list keys in a kv namespace", ["kv_keys_list"]),
    ("kv", "read a kv value", ["kv_keys_get", "kv_bulk_get"]),
    ("queues", "list queues", ["queues_list"]),
    ("queues", "list queue consumers", ["queues_consumers_list"]),
    ("queues", "get queue settings", ["queues_get"]),
    ("d1", "list d1 databases", ["d1_list"]),
    ("d1", "run a sql query on a d1 database", ["d1_query", "d1_raw"]),
    # The same things in words that do not use the product's name.
    ("workers", "list deployed scripts", ["workers_list", "workers_legacy_scripts_list", "workers_scripts_search"]),
    ("workers", "scheduled jobs", ["workers_scripts_schedules_get"]),
    ("workers", "environment variables and secrets", ["workers_secrets_list", "workers_get", "workers_legacy_scripts_settings_get"]),
    ("kv", "list key value stores", ["kv_namespaces_list"]),
    ("kv", "read a config value", ["kv_keys_get", "kv_bulk_get"]),
    ("queues", "message queues", ["queues_list"]),
    ("queues", "dead letter queue", ["queues_consumers_list", "queues_consumers_get", "queues_get"]),
    ("d1", "list databases", ["d1_list"]),
    ("d1", "sql tables", ["d1_query", "d1_raw"]),
]

work = Path(tempfile.mkdtemp(prefix="search-probe-"))
os.chdir(work)
env = {"PATH": os.environ["PATH"], "PORT": str(PORT), "LOG_DIR": str(work), "OTHERS_DIR": os.environ.get("OTHERS_DIR", str(HERE / "others"))}
server = subprocess.Popen(["node", str(HERE / "build/server.mjs")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
others: list[str] = []
for _attempt in range(120):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as response:
            others = json.loads(response.read())["others"]
        break
    except OSError:
        time.sleep(0.5)
else:
    sys.exit("the server did not start")

from fast_agent import FastAgent  # noqa: E402

servers = {"cloudflare": {"url": f"http://127.0.0.1:{PORT}/cloudflare/flat/mcp", "groups": False, "skills": False}}
if MANY:
    servers |= {name: {"url": f"http://127.0.0.1:{PORT}/others/{name}/mcp", "groups": False, "skills": False} for name in others}
config = {"logger": {"progress_display": False, "show_chat": False, "show_tools": False}, "ptc": {"enabled": True}, "mcp": {"servers": servers}}
Path("fastagent.config.yaml").write_text(json.dumps(config), encoding="utf-8")
fast = FastAgent("search-probe", parse_cli_args=False, quiet=True, config_path="fastagent.config.yaml")


@fast.agent(name="operator", servers=list(servers), shell=False, model="passthrough")
async def operator() -> None:
    return None


async def search(agent, query: str, limit: int) -> dict:
    code = f"print(await search_tools(query={query!r}, limit={limit}))"
    await agent.send("***CALL_TOOL exec_sandbox " + json.dumps({"code": code}))
    result = next(r for m in reversed(agent.message_history) for r in (m.tool_results or {}).values())
    text = "\n".join(block.text for block in result.content if hasattr(block, "text"))
    total = re.search(r"showing \d+ of (\d+) matches", text)
    return {"returned": re.findall(r"^async def (\w+)\(", text, re.M), "matches": int(total.group(1)) if total else None, "bytes": len(text.encode())}


async def main() -> None:
    rows = []
    async with fast.run() as app:
        agent = app.operator
        await agent.send('***CALL_TOOL exec_sandbox {"code": "print(await search_tools())"}')
        sources = next(r for m in reversed(agent.message_history) for r in (m.tool_results or {}).values()).content[0].text
        for product, query, wants in PROBES:
            row = {"product": product, "query": query, "wants": wants}
            for limit in (5, 20):
                found = await search(agent, query, limit)
                names = [n.removeprefix("cloudflare__") if n.startswith("cloudflare__") else n for n in found["returned"]]
                row[f"limit{limit}"] = {"returned": names, "matches": found["matches"], "hit": [w for w in wants if w in names], "ofProduct": sum(n.split("_")[0] == product for n in names)}
            rows.append(row)
            agent.clear()
    print(json.dumps({"scope": "many" if MANY else "cf", "servers": list(servers), "sources": sources, "probes": rows}, indent=1))


try:
    asyncio.run(main())
finally:
    server.terminate()

"""The real-execution tasks (tasks/real-tasks.json) with fast-agent as the client and real Cloudflare API calls.

Arms:
  direct-groups  the server's draft Groups extension (opt2-rec). fast-agent's get_group tool lists the groups in its
                 description; a group's tools join the tool list on the next turn.
  ptc-search     programmatic tool calling on the flat listing: one code tool, and the tools as functions found
                 with fast-agent's client-side search_tools.
  ptc-all        programmatic tool calling with every function stub listed upfront.
  ptc-groups     programmatic tool calling on the Groups variant: get_group is a sandbox function, and a group's
                 tools become functions in the sandbox. search_tools is off, so groups are the only way to find them.

Trials run one at a time, since they share one account. Before each trial the server resets the account and creates
the task's seed (POST /prepare); after it, the server checks the end state together with its request log (POST /score).
The Cloudflare token stays with the server, so the runner can run on another machine through a tunnel. The user message starts with the account ID, as a user would give it.

Needs scripts/real-server.ts running on the full catalog (npm run vendor:full), and a fast-agent checkout with the
Groups client (olaservo/fast-agent, branch groups-extension). Run from this repo:
  PYTHONUTF8=1 uv run --project <fast-agent checkout> python scripts/real_fast_agent.py --arm direct-groups --limit 3
Trials go to results/real/<date>-<label>.jsonl. Replies and message histories go to files beside it that git ignores.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import tempfile
import time
import os
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from fast_agent import FastAgent
from fast_agent.types import RequestParams

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "results" / "real" / "spend.jsonl"
ACCOUNT_ID = "39b7bc8567d33c870d4de81c0fc66a04"
SYSTEM = (
    "You manage the user's Cloudflare account with the cloudflare tools, which call the Cloudflare API. "
    "The user's request is their approval for the changes it names, so make them without asking again. "
    "Do what the user asks, then reply with a short summary of what you did and anything they asked to know."
)
# Dollars per million tokens: input, output, cache read, cache write. Haiku 5.5 costs five times as much on
# requests past 100k prompt tokens.
PRICE = {"claude-haiku-5-5": (0.1, 0.5, 0.01, 0.125)}
# Other models: input and output only, cached input billed as input.
OTHER_PRICE = {"hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research": (0.05, 0.3)}
# The server variant each arm connects to, and its PTC setting: None for direct tool calls, else whether search_tools
# defers the function stubs (ptc-search) or every stub is listed upfront (ptc-all).
VARIANT = {"direct-groups": "opt2-rec", "ptc-groups": "opt2-rec", "ptc-search": "flat", "ptc-all": "flat"}
PTC_SEARCH = {"direct-groups": None, "ptc-groups": False, "ptc-search": True, "ptc-all": False}
GET_GROUP_IN_CODE = re.compile(r"get_group\(\s*(?:name\s*=\s*)?[\"']([^\"']+)")
SEARCH_IN_CODE = re.compile(r"search_tools\(")

parser = argparse.ArgumentParser()
parser.add_argument("--arm", choices=sorted(VARIANT), required=True)
parser.add_argument("--model", default="claude-haiku-5-5")
parser.add_argument("--reasoning", default="low")
parser.add_argument("--samples", type=int, default=1)
parser.add_argument("--tasks", nargs="*", help="task ids; default all")
parser.add_argument("--limit", type=int, default=0)
parser.add_argument("--max-iterations", type=int, default=16)
parser.add_argument("--server", default="http://127.0.0.1:3020")
parser.add_argument("--cap", type=float, default=20, help="stop when the ledger reaches this many dollars")
parser.add_argument("--label")
args = parser.parse_args()

# Model provider keys from the env file the other runs use. The Cloudflare token stays out of this process.
ENV_FILE = Path(os.environ.get("REAL_PROVIDER_ENV", "C:/Users/johnn/OneDrive/Documents/GitHub/_research/research-hub/mcp/tool-schemas/companion-space/.env"))
for line in ENV_FILE.read_text(encoding="utf8").splitlines() if ENV_FILE.exists() else []:
    name, _, value = line.partition("=")
    if name.strip() in ("ANTHROPIC_API_KEY", "HF_TOKEN") and not os.environ.get(name.strip()):
        os.environ[name.strip()] = value.strip()

tasks = json.loads((ROOT / "tasks" / "real-tasks.json").read_text(encoding="utf8"))
key = json.loads((ROOT / "tasks" / "real-key.json").read_text(encoding="utf8"))
chosen = [t for t in tasks if not args.tasks or t["id"] in args.tasks]
chosen = chosen[: args.limit] if args.limit else chosen
short_model = "haiku" if args.model == "claude-haiku-5-5" else args.model.split("/")[-1].split(":")[0].lower()
label = args.label or f"fast-agent-{short_model}-{args.arm}"
model_spec = f"anthropic.{args.model}?reasoning={args.reasoning}" if args.model.startswith("claude") else args.model
url = f"{args.server}/{VARIANT[args.arm]}/mcp"


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)["usd"] for line in LEDGER.read_text(encoding="utf8").splitlines() if line)


def cost(model: str, prompt_total: int, uncached: int, cache_read: int, cache_write: int, output: int) -> float:
    if model in OTHER_PRICE:
        price_in, price_out = OTHER_PRICE[model]
        price_read, price_write = price_in, price_in
    else:
        price_in, price_out, price_read, price_write = PRICE[model]
    scale = 5 if model == "claude-haiku-5-5" and prompt_total > 100_000 else 1
    return scale * (uncached * price_in + output * price_out + cache_read * price_read + cache_write * price_write) / 1e6


def server(path: str, body: dict | None = None):
    request = urllib.request.Request(args.server + path, data=json.dumps(body).encode() if body is not None else None, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def steps_done(task_id: str, calls: list[dict]) -> list[bool]:
    ok = {c["tool"] for c in calls if 200 <= c.get("status", 0) < 300}
    return [any(tool in ok for tool in step["tools"]) for step in key[task_id]]


config = Path(tempfile.mkdtemp()) / "fastagent.config.yaml"
config.write_text(
    "logger:\n  progress_display: false\n  show_chat: false\n  show_tools: false\n"
    f"mcp:\n  servers:\n    cloudflare:\n      url: {url}\n      groups: {'true' if 'groups' in args.arm else 'false'}\n"
    + ("ptc:\n  enabled: false\n" if PTC_SEARCH[args.arm] is None else f"ptc:\n  enabled: true\n  search: {'true' if PTC_SEARCH[args.arm] else 'false'}\n"),
    encoding="utf8",
)
fast = FastAgent("real", parse_cli_args=False, quiet=True, config_path=str(config))


@fast.agent(name="operator", servers=["cloudflare"], model=model_spec, instruction=SYSTEM, request_params=RequestParams(max_iterations=args.max_iterations))
async def _operator() -> None:
    return None


async def main() -> None:
    server("/trial", {"id": "probe"})  # fails early if the server is not up
    day = datetime.now(UTC).date().isoformat()
    out = ROOT / "results" / "real" / f"{day}-{label}.jsonl"
    local = out.with_name(out.stem + ".local")
    local.mkdir(parents=True, exist_ok=True)
    header = {"arm": args.arm, "url": url, "model": args.model, "reasoning": args.reasoning, "tasks": len(chosen), "samples": args.samples, "maxIterations": args.max_iterations, "harness": "fast-agent groups-extension", "system": SYSTEM}
    if not out.exists():
        out.write_text(json.dumps(header) + "\n", encoding="utf8")

    async with fast.run() as app:
        agent = app.operator
        for sample in range(args.samples):
            for task in chosen:
                if spent() >= args.cap:
                    print(f"spend cap of ${args.cap} reached")
                    return
                trial_id = f"{label}-{task['id']}-s{sample}-{int(time.time())}"
                server("/prepare", {"task": task["id"], "trial": trial_id})
                agent.clear()
                first = len(agent.usage_accumulator.turns) if agent.usage_accumulator else 0
                trial = {"arm": args.arm, "model": args.model, "sample": sample, "id": task["id"], "trial": trial_id, "pass": False, "steps": [], "groups": [], "searches": 0, "tools": [], "stop": "", "requests": 0, "inputTokens": 0, "cacheRead": 0, "outputTokens": 0, "usd": 0.0, "ms": 0}
                started = time.monotonic()
                # A multi-turn task sends its user messages in order. Each turn's reply is kept, and a turn with its own
                # checks is scored right after it, before a later turn can change the evidence.
                messages = [turn["user"] for turn in task["turns"]] if task.get("turns") else [task["task"]]
                replies: list[str] = []
                trial["perTurn"], trial["turnChecks"] = [], []
                try:
                    for index, text in enumerate(messages):
                        start = len(agent.message_history)
                        before = len(agent.usage_accumulator.turns) if agent.usage_accumulator else 0
                        await agent.send(f"My Cloudflare account ID is {ACCOUNT_ID}. {text}" if index == 0 else text)
                        said, groups, searches = "", [], 0
                        for message in agent.message_history[start:]:
                            for call in (message.tool_calls or {}).values():
                                arguments = call.params.arguments or {}
                                if call.params.name == "get_group":
                                    groups.append(str(arguments.get("name", "")))
                                elif call.params.name == "exec_sandbox":
                                    # In the PTC arms get_group and search_tools are called from code.
                                    code = str(arguments.get("code", ""))
                                    groups += GET_GROUP_IN_CODE.findall(code)
                                    searches += len(SEARCH_IN_CODE.findall(code))
                            if message.role == "assistant":
                                said = message.all_text() or said
                                if message.stop_reason is not None:
                                    trial["stop"] = str(message.stop_reason.value)
                        replies.append(said)
                        trial["groups"] += groups
                        trial["searches"] += searches
                        after = len(agent.usage_accumulator.turns) if agent.usage_accumulator else 0
                        trial["perTurn"].append({"groups": groups, "searches": searches, "requests": after - before})
                        if str(index) in task.get("turnChecks", {}):
                            checked = server("/score", {"trial": trial_id, "replies": replies, "turn": index})
                            trial["turnChecks"].append({"turn": index, "pass": checked["pass"], "checks": [{k: c[k] for k in ("name", "pass") if k in c} for c in checked["checks"]]})
                except Exception as error:  # noqa: BLE001 - recorded on the trial
                    trial["error"] = f"{type(error).__name__}: {error}"[:300]
                trial["ms"] = round((time.monotonic() - started) * 1000)
                for turn in agent.usage_accumulator.turns[first:] if agent.usage_accumulator else []:
                    prompt_total = turn.prompt.total or 0
                    trial["requests"] += 1
                    trial["inputTokens"] += prompt_total
                    trial["cacheRead"] += turn.prompt.cache_read or 0
                    trial["outputTokens"] += turn.completion.total or 0
                    trial["usd"] += cost(args.model, prompt_total, turn.prompt.uncached or 0, turn.prompt.cache_read or 0, turn.prompt.cache_write or 0, turn.completion.total or 0)
                with LEDGER.open("a", encoding="utf8") as ledger:
                    ledger.write(json.dumps({"at": datetime.now(UTC).isoformat(), "script": "real-fast-agent", "model": args.model, "usd": round(trial["usd"], 6)}) + "\n")

                calls = server(f"/calls?trial={trial_id}")
                result = server("/score", {"trial": trial_id, "replies": replies})
                trial["pass"] = result["pass"] and all(t["pass"] for t in trial["turnChecks"])
                trial["checks"] = [{k: c[k] for k in ("name", "pass") if k in c} | ({"soft": True} if c.get("soft") else {}) | ({"skipped": True} if c.get("skipped") else {}) for c in result["checks"]]
                trial["steps"] = steps_done(task["id"], calls)
                trial["tools"] = [{"tool": c["tool"], "status": c["status"]} for c in calls]
                trial["offKey"] = sorted({c["tool"] for c in calls} - {t for step in key[task["id"]] for t in step["tools"]})
                trial["errors4xx"] = sum(1 for c in calls if 400 <= c["status"] < 500)
                trial["retries429"] = sum(c.get("retries", 0) for c in calls)
                with out.open("a", encoding="utf8") as handle:
                    handle.write(json.dumps(trial) + "\n")
                (local / f"{trial_id}.json").write_text(json.dumps({"replies": replies, "calls": calls, "checks": result["checks"], "history": [m.model_dump(mode="json") for m in agent.message_history]}, default=str), encoding="utf8")
                print(f"{task['id']} s{sample} {'PASS' if trial['pass'] else 'fail'} steps={sum(trial['steps'])}/{len(trial['steps'])} groups={len(trial['groups'])} searches={trial['searches']} calls={len(calls)} requests={trial['requests']} ${trial['usd']:.4f}{' ERROR ' + trial['error'] if 'error' in trial else ''}", flush=True)
    print(f"wrote {out.relative_to(ROOT)}; ledger total ${spent():.2f}")


asyncio.run(main())

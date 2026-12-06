"""The bookshelf tasks with fast-agent as the client, on the four-book shelf.

Arms:
  fa-groups  the server's draft Groups extension. fast-agent's get_group tool lists the books in its description;
             a book's group lists its chapters, and a chapter's group lists its sections as resources.
  fa-chapters  the same, against a server started with GROUPS_TOP=chapters, so groups/list returns the 56 chapters.
  fa-flat    groups not negotiated. Every section's URI, title and description is in the instruction, as in
             bookshelf-run.ts --arm flat.
Both arms read sections with a read_resource function tool that returns the full text, as bookshelf-run.ts does.
The bookshelf's own tools are filtered out. The instruction text matches bookshelf-run.ts.

--stock gives the model only fast-agent's own tools: get_group (fa-groups, fa-chapters) and the harness tools
get_resource and slash_command, with get_resource at its default 4,000-character limit. Nothing is listed in the
instruction. It is the task text plus {{serverInstructions}}, which carries the server's instructions as fast-agent
shows them by default. Trials record the arm as <arm>-stock.
--resource-max-chars sets fast-agent's harness_tools.resource_max_chars (0 returns whole resources). --shell turns on
fast-agent's shell and file tools in an empty folder, so results past the model's tool output limit are kept in a
file the model can page through. Run the script from an empty folder too: fast-agent's file tools resolve paths
against the process folder, and this repo holds the answer key. Calls other than get_group and get_resource are kept
in each trial's "calls".
--skills (with --stock) installs each book's skill from the server's Skills extension with fast-agent's own
`/skills add <uri> --registry bookshelf`, as a user would, into the process folder, and adds {{agentSkills}} to the
instruction, as fast-agent's default instruction has it. Only the process folder may hold installed skills.

Needs a fast-agent checkout with the Groups client (olaservo/fast-agent, branch groups-extension) and a bookshelf
server with data/groups.ts (olaservo/personal-bookshelf, branch groups-extension). Run from this repo:
  PYTHONUTF8=1 uv run --project <fast-agent checkout> python scripts/bookshelf_fast_agent.py --arm fa-groups --samples 3
Trials go to results/bookshelf/<date>-<label>.jsonl in bookshelf-run.ts's format, so its --judge and --replay
work on them. Answers go to the .answers.local.jsonl file beside it, which git ignores.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from fast_agent import FastAgent
from fast_agent.types import RequestParams

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "results" / "bookshelf" / "spend.jsonl"
BOOKS = ["9781806025831", "9781098119065", "9798341639553", "9798341666931"]
SYSTEM = " ".join(
    [
        "You answer engineering questions from the books on this shelf. Each book section is an MCP resource with a book:// URI.",
        "Read the sections you need with read_resource and answer from what they say.",
        'Answer in at most 120 words. End with a line that starts with "Sources:" and lists the URIs of the sections you used.',
    ]
)
STOCK_SYSTEM = " ".join(
    [
        "You answer engineering questions from the books on this shelf. Each book section is an MCP resource with a book:// URI.",
        "Read the sections you need and answer from what they say.",
        'Answer in at most 120 words. End with a line that starts with "Sources:" and lists the URIs of the sections you used.',
    ]
)
ENTRY = re.compile(r"^- (?:\[[^\]]+\] )?(.+?): `(book://[^`]+)`(?:\. (.*))?$")
URI = re.compile(r"book://[^\s,;)\]`]+")
# Dollars per million tokens: input, output, cache read, cache write. Haiku 5.5 costs five times as much on
# requests past 100k prompt tokens.
PRICE = {"claude-haiku-5-5": (0.1, 0.5, 0.01, 0.125)}
# Other models: input and output only, cached input billed as input.
OTHER_PRICE = {"hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research": (0.05, 0.3)}

parser = argparse.ArgumentParser()
parser.add_argument("--arm", choices=["fa-groups", "fa-chapters", "fa-flat"], required=True)
parser.add_argument("--model", default="claude-haiku-5-5")
parser.add_argument("--reasoning", default="low", help="fast-agent's reasoning setting; off turns thinking off. Trials record the arm as <arm>-<reasoning> unless low.")
parser.add_argument("--samples", type=int, default=1)
parser.add_argument("--limit", type=int, default=0)
parser.add_argument("--parallel", type=int, default=4)
parser.add_argument("--max-iterations", type=int, default=10)
parser.add_argument("--url", default="http://127.0.0.1:3012/mcp")
parser.add_argument("--cap", type=float, default=60)
parser.add_argument("--label")
parser.add_argument("--tag", help="appended to the recorded arm name, to tell variants of one arm apart")
parser.add_argument("--tasks", default="tasks/bookshelf-tasks.json")
parser.add_argument("--stock", action="store_true", help="only fast-agent's own tools; see the docstring")
parser.add_argument("--resource-max-chars", type=int, help="fast-agent's harness_tools.resource_max_chars")
parser.add_argument("--shell", action="store_true", help="fast-agent's shell and file tools, in an empty folder")
parser.add_argument("--skills", action="store_true", help="install the books' skills with /skills add first; see the docstring")
args = parser.parse_args()
if args.shell and Path.cwd().resolve() == ROOT:
    parser.error("--shell: run from an empty folder, not the repo (fast-agent's file tools use the process folder)")

tasks = json.loads((ROOT / args.tasks).read_text(encoding="utf8"))
chosen = tasks[: args.limit] if args.limit else tasks
arm_name = args.arm if args.reasoning == "low" else f"{args.arm}-{args.reasoning}"
if args.stock:
    arm_name = f"{arm_name}-stock"
if args.tag:
    arm_name = f"{arm_name}-{args.tag}"
short_model = "haiku" if args.model == "claude-haiku-5-5" else args.model.split("/")[-1].split(":")[0].lower()
label = args.label or f"fast-agent-{short_model}-all-{arm_name.removeprefix('fa-')}"
# fast-agent model string: Anthropic models go through the anthropic provider with an effort setting.
model_spec = f"anthropic.{args.model}?reasoning={args.reasoning}" if args.model.startswith("claude") else args.model


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)["usd"] for line in LEDGER.read_text(encoding="utf8").splitlines() if line)


def record(model: str, prompt_total: int, uncached: int, cache_read: int, cache_write: int, output: int) -> float:
    if model in OTHER_PRICE:
        price_in, price_out = OTHER_PRICE[model]
        price_read, price_write = price_in, price_in
    else:
        price_in, price_out, price_read, price_write = PRICE[model]
    scale = 5 if model == "claude-haiku-5-5" and prompt_total > 100_000 else 1
    usd = scale * (uncached * price_in + output * price_out + cache_read * price_read + cache_write * price_write) / 1e6
    with LEDGER.open("a", encoding="utf8") as ledger:
        ledger.write(json.dumps({"at": datetime.now(UTC).isoformat(), "script": "bookshelf-fast-agent", "model": model, "usd": round(usd, 6)}) + "\n")
    return usd


config = Path(tempfile.mkdtemp()) / "fastagent.config.yaml"
config.write_text(
    "logger:\n  progress_display: false\n  show_chat: false\n  show_tools: false\n"
    f"mcp:\n  servers:\n    bookshelf:\n      url: {args.url}\n      groups: {'false' if args.arm == 'fa-flat' else 'true'}\n"
    + (f"harness_tools:\n  resource_max_chars: {args.resource_max_chars}\n" if args.resource_max_chars is not None else ""),
    encoding="utf8",
)
workdir = Path(tempfile.mkdtemp(prefix="bookshelf-work-")) if args.shell else None
fast = FastAgent("bookshelf", parse_cli_args=False, quiet=True, config_path=str(config))
reads: dict[int, list[str]] = {}
agents: dict[int, object] = {}


def reader_tool(slot: int):
    async def read_resource(uri: str) -> str:
        """Read a book section's text by its book:// URI."""
        try:
            result = await agents[slot].get_resource(uri.strip(), server_name="bookshelf")
        except Exception:
            return f"No section at {uri}."
        reads[slot].append(uri.strip())
        return "\n".join(getattr(item, "text", "") or "" for item in result.contents)

    return read_resource


async def _unused() -> None:
    return None


def define_agents(instruction: str) -> None:
    for slot in range(args.parallel):
        reads[slot] = []
        fast.agent(
            name=f"reader{slot}",
            servers=["bookshelf"],
            tools={"bookshelf": []},
            model=model_spec,
            function_tools=[] if args.stock else [reader_tool(slot)],
            harness_tools=args.stock,
            shell=args.shell,
            cwd=workdir,
            instruction=instruction,
            request_params=RequestParams(max_iterations=args.max_iterations),
        )(_unused)


async def flat_listing() -> tuple[str, int]:
    """The flat arm's listing, built from the contents resources as bookshelf-lib.ts parses them."""
    probe = FastAgent("probe", parse_cli_args=False, quiet=True, config_path=str(config))

    @probe.agent(name="probe", servers=["bookshelf"], tools={"bookshelf": []}, model="passthrough")
    async def _probe() -> None:
        return None

    blocks: list[str] = []
    units = 0
    async with probe.run() as app:
        for isbn in BOOKS:
            result = await app.probe.get_resource(f"book://{isbn}", server_name="bookshelf")
            contents = "\n".join(getattr(item, "text", "") or "" for item in result.contents)
            title = re.search(r"^# (.+)$", contents, re.M).group(1).strip()
            lines = []
            for line in contents.split("\n"):
                match = ENTRY.match(line)
                if match:
                    lines.append(f"- {match.group(2)} | {match.group(1).strip()}: {(match.group(3) or '').strip()}")
            units += len(lines)
            blocks.append(f"\n# {title}\n" + "\n".join(lines))
    return f"{SYSTEM}\n\nSections:\n" + "\n".join(blocks), units


SKILLS = {
    "9781806025831": "mcp-engineering-handbook",
    "9781098119065": "designing-data-intensive-applications",
    "9798341639553": "ai-agents-with-mcp",
    "9798341666931": "ai-agents-the-definitive-guide",
}


async def install_skills() -> None:
    """Install each book's skill with fast-agent's /skills add, before the trial agents start."""
    from fast_agent.commands.harness import execute_harness_command

    probe = FastAgent("probe", parse_cli_args=False, quiet=True, config_path=str(config))

    @probe.agent(name="probe", servers=["bookshelf"], tools={"bookshelf": []}, model="passthrough")
    async def _probe() -> None:
        return None

    async with probe.run() as app:
        for isbn, name in SKILLS.items():
            if (Path.cwd() / ".fast-agent" / "skills" / name / "SKILL.md").exists():
                print(f"{name}: already installed in this folder")
                continue
            out = await execute_harness_command(app.probe, f"/skills add skill://{isbn}/community/{name}/SKILL.md --registry bookshelf")
            print(out.strip().splitlines()[-1] if out.strip() else f"{name}: no output")


async def main() -> None:
    if args.skills:
        await install_skills()
    if args.stock:
        instruction, units = STOCK_SYSTEM + "\n\n{{serverInstructions}}" + ("\n{{agentSkills}}" if args.skills else ""), 344
    elif args.arm == "fa-flat":
        instruction, units = await flat_listing()
    else:
        instruction, units = SYSTEM, 344
    define_agents(instruction)
    out = ROOT / "results" / "bookshelf" / f"{datetime.now(UTC).date().isoformat()}-{label}.jsonl"
    answers_out = out.with_name(out.stem + ".answers.local.jsonl")
    header = {
        "arm": arm_name,
        "books": "all",
        "url": args.url,
        "units": units,
        "tasks": len(chosen),
        "samples": args.samples,
        "models": [args.model],
        "maxIterations": args.max_iterations,
        "reasoning": args.reasoning,
        "harness": "fast-agent groups-extension" + (" stock tools" if args.stock else "") + (" with shell" if args.shell else ""),
        "resourceMaxChars": args.resource_max_chars,
        "systemWords": len(instruction.split()),
    }
    out.write_text(json.dumps(header) + "\n", encoding="utf8")
    answers_out.write_text("", encoding="utf8")
    queue: asyncio.Queue[tuple[int, dict]] = asyncio.Queue()
    for sample in range(args.samples):
        for task in chosen:
            queue.put_nowait((sample, task))

    async with fast.run() as app:
        for slot in range(args.parallel):
            agents[slot] = getattr(app, f"reader{slot}")

        async def worker(slot: int) -> None:
            agent = agents[slot]
            while not queue.empty():
                sample, task = queue.get_nowait()
                if spent() >= args.cap:
                    print(f"spend cap of ${args.cap} reached")
                    return
                agent.clear()
                reads[slot] = []
                first = len(agent.usage_accumulator.turns) if agent.usage_accumulator else 0
                trial = {"arm": arm_name, "books": "all", "model": args.model, "sample": sample, "id": task["id"], "finds": [], "shown": [], "reads": [], "cited": [], "stop": "", "requests": 0, "inputTokens": 0, "cacheRead": 0, "outputTokens": 0, "usd": 0.0, "ms": 0}
                started = time.monotonic()
                said = ""
                try:
                    await agent.send(task["question"])
                    calls: dict[str, str] = {}
                    for message in agent.message_history:
                        for call_id, call in (message.tool_calls or {}).items():
                            calls[call_id] = call.params.name
                            if call.params.name == "get_group":
                                trial["finds"].append(str((call.params.arguments or {}).get("name", "")))
                            if args.stock:
                                trial.setdefault("tools", []).append(call.params.name)
                                if call.params.name == "get_resource":
                                    reads[slot].append(str((call.params.arguments or {}).get("uri", "")).strip())
                                elif call.params.name != "get_group":
                                    trial.setdefault("calls", []).append([call.params.name, json.dumps(call.params.arguments or {})[:300]])
                        for call_id, result in (message.tool_results or {}).items():
                            if calls.get(call_id) == "get_group" and not result.is_error:
                                text = "\n".join(getattr(item, "text", "") or "" for item in result.content)
                                trial["shown"].extend(URI.findall(text))
                        if message.role == "assistant":
                            said += message.all_text()
                            if message.stop_reason is not None:
                                trial["stop"] = str(message.stop_reason.value)
                except Exception as error:  # noqa: BLE001 - recorded on the trial, as bookshelf-run.ts does
                    trial["error"] = f"{type(error).__name__}: {error}"[:300]
                for turn in agent.usage_accumulator.turns[first:] if agent.usage_accumulator else []:
                    prompt_total = turn.prompt.total or 0
                    trial["requests"] += 1
                    trial["inputTokens"] += prompt_total
                    trial["cacheRead"] += turn.prompt.cache_read or 0
                    trial["outputTokens"] += turn.completion.total or 0
                    trial["usd"] += record(args.model, prompt_total, turn.prompt.uncached or 0, turn.prompt.cache_read or 0, turn.prompt.cache_write or 0, turn.completion.total or 0)
                trial["reads"] = list(reads[slot])
                sources = re.search(r"Sources:(.*)$", said, re.I | re.S)
                trial["cited"] = list(dict.fromkeys(URI.findall(sources.group(1)))) if sources else []
                trial["ms"] = round((time.monotonic() - started) * 1000)
                key = "\t".join([trial["arm"], trial["books"], trial["model"], str(sample), task["id"]])
                with out.open("a", encoding="utf8") as handle:
                    handle.write(json.dumps(trial) + "\n")
                with answers_out.open("a", encoding="utf8") as handle:
                    handle.write(json.dumps({"key": key, "said": said}) + "\n")
                print(f"{task['id']} s{sample} reads={len(trial['reads'])} finds={len(trial['finds'])} requests={trial['requests']} ${trial['usd']:.4f}{' ERROR ' + trial['error'] if 'error' in trial else ''}", flush=True)

        await asyncio.gather(*(worker(slot) for slot in range(args.parallel)))
    print(f"wrote {out.relative_to(ROOT)}; ledger total ${spent():.2f}")


asyncio.run(main())

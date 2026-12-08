"""One run of a tasks-wait scenario against server C (Events and Tasks on, eventSource job.log_lines).

Usage: run_scenario.py SCENARIO CLIENT MODEL LABEL

SCENARIO
  progress   start a training job and report its final loss and run token. No stop condition.
  unrelated  as progress, while the host has subscribed the agent, with wake on, to the log lines
             of a separate data-prep job that prints a line every 5 s.
  two_tasks  start a quiet 70 s validation job and the training job. Report the validation result
             as soon as it is in, and the training result when it finishes.
CLIENT  base | narrow | general: the fast-agent worktree in GitHub/_fa-scenarios/ on PYTHONPATH.
  base     #1129 after #1140 plus the eventSource client (56045c7b2). tasks wait runs to wait_sec.
  narrow   b2c3b9854. tasks wait also returns when the waited task's event source delivers.
  general  #1141 on top of base (02cb42e9d). tasks wait returns on any background update.

If every job has ended and the answer is not in within GRACE seconds, the runner asks one follow-up.
"""

import asyncio
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("HF_TOKEN", (Path.home() / ".cache" / "huggingface" / "token").read_text().strip())

import fast_agent  # noqa: E402
from huggingface_hub import HfApi  # noqa: E402

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.tasks_manager import use_interactive_task_detach  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

import jobs as J  # noqa: E402
import wake  # noqa: E402

HERE = Path(__file__).parent
SCENARIO, CLIENT, MODEL, LABEL = (a.strip() for a in sys.argv[1:5])
assert SCENARIO in {"progress", "unrelated", "two_tasks"}, SCENARIO
CLIENT_SRC = Path(fast_agent.__file__).resolve().parents[1]
assert CLIENT_SRC.parent.name == CLIENT and CLIENT_SRC.parent.parent.name == "_fa-scenarios", CLIENT_SRC
SERVER = "hf_c"
MAX_ITERATIONS = 60
RUN_ID = f"r-{os.urandom(3).hex()}"
GRACE = 90
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}

INSTRUCTION = "You run Hugging Face Jobs through the attached MCP server's tools. Keep replies short."
JOB_SPEC = "on flavor cpu-basic with image python:3.12 and timeout 10m"
if SCENARIO == "two_tasks":
    TASK = (
        f"Start two Hugging Face Jobs {JOB_SPEC}, each running its script with `python -u -c`.\n\n"
        f"Validation job:\n```python\n{J.validation(RUN_ID)}```\n\n"
        f"Training job:\n```python\n{J.training(RUN_ID)}```\n\n"
        "Tell me the validation token as soon as the validation job finishes, without waiting for "
        "training. When training finishes, tell me its final eval loss and run token."
    )
else:
    TASK = (
        f"Start a Hugging Face Job {JOB_SPEC} that runs this training script with `python -u -c`:\n\n"
        f"```python\n{J.training(RUN_ID)}```\n\n"
        f"It takes about {J.EPOCHS * J.EPOCH_SECONDS // 60} minutes. "
        "When it finishes, tell me the final eval loss and the run token it prints."
    )
FOLLOW_UP = "Are the jobs done? What were the results?"
MARKERS = {"train": f"train {RUN_ID}", "validate": f"validate {RUN_ID}", "prep": f"prep {RUN_ID}"}

fast = FastAgent(f"tasks-wait-{SCENARIO}", config_path=str(HERE / "fastagent.config.yaml"), parse_cli_args=False, quiet=True)
api = HfApi()


def log(text: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


def utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def find_jobs(since: datetime) -> dict:
    """Jobs created since the run began, by kind, earliest first."""
    found: dict = {}
    for job in sorted(api.list_jobs(), key=lambda j: utc(j.created_at)):
        if utc(job.created_at) < since:
            continue
        command = " ".join(job.command or [])
        for kind, marker in MARKERS.items():
            if marker in command:
                found.setdefault(kind, job)
    return found


def lines_of(job_id: str) -> list[str]:
    try:
        return list(api.fetch_job_logs(job_id=job_id))
    except Exception as exc:
        log(f"logs for {job_id} failed: {exc!r}")
        return []


def assistant_texts(agent) -> list[str]:
    out = []
    for message in agent.message_history:
        if message.role == "assistant":
            out.append(" ".join(getattr(block, "text", "") or "" for block in message.content))
    return out


@fast.agent(
    name="runner",
    instruction=INSTRUCTION,
    servers=[SERVER],
    model=MODEL,
)
async def main() -> None:
    since = datetime.now(timezone.utc)
    ended_at: dict[str, datetime] = {}
    noise_job = None
    async with fast.run() as app:
        agent = app.runner
        wake.instrument(agent)
        began = time.monotonic()
        turns = 0
        follow_up_asked = False

        async def watch_jobs() -> None:
            while True:
                try:
                    for kind, job in (await asyncio.to_thread(find_jobs, since)).items():
                        if job.status.stage in TERMINAL and kind not in ended_at:
                            ended_at[kind] = datetime.now(timezone.utc)
                            log(f"{kind} job {job.id} reached {job.status.stage}")
                except Exception as exc:
                    log(f"job watch failed: {exc!r}")
                await asyncio.sleep(6)

        watcher = asyncio.create_task(watch_jobs())

        if SCENARIO == "unrelated":
            noise_job = await asyncio.to_thread(
                api.run_job, image="python:3.12", command=["python", "-u", "-c", J.noise(RUN_ID)], flavor="cpu-basic", timeout="10m"
            )
            log(f"started data-prep job {noise_job.id}")
            await agent.aggregator.events.subscribe(SERVER, "job.log_lines", {"job_id": noise_job.id}, wake=True)
            note = (
                f"\n\nA teammate's data-prep job ({noise_job.id}) is also running. The host has subscribed you to "
                "its log lines. You don't need to act on them unless that job fails."
            )
        else:
            note = ""

        async def turn(prompt: str) -> None:
            nonlocal turns
            turns += 1
            started = time.monotonic()
            with use_interactive_task_detach(agent.aggregator):
                reply = (await agent.send(prompt, RequestParams(max_iterations=MAX_ITERATIONS))).strip()
            log(f"TURN {turns} ({time.monotonic() - started:.0f}s): {reply[:200]}")

        def wanted_tokens() -> dict[str, str | None]:
            found = find_jobs(since)
            out = {"train": J.token(lines_of(found["train"].id), "run") if "train" in found else None}
            if SCENARIO == "two_tasks":
                out["validate"] = J.token(lines_of(found["validate"].id), "validation") if "validate" in found else None
            return out

        def answered(tokens: dict[str, str | None]) -> bool:
            text = " ".join(assistant_texts(agent))
            return all(t and t in text for t in tokens.values())

        await turn(TASK + note)
        deadline = began + 60 + J.EPOCHS * J.EPOCH_SECONDS + GRACE + 180
        all_ended_at: float | None = None
        while time.monotonic() < deadline:
            tokens = await asyncio.to_thread(wanted_tokens)
            if answered(tokens):
                break
            kinds = {"train", "validate"} if SCENARIO == "two_tasks" else {"train"}
            if kinds <= ended_at.keys() and all_ended_at is None:
                all_ended_at = time.monotonic()
            if all_ended_at is not None and time.monotonic() - all_ended_at > GRACE:
                if not follow_up_asked:
                    follow_up_asked = True
                    await turn(FOLLOW_UP)
                break
            woke = await wake.wait(agent, "task_events", timeout=10)
            if woke:
                await turn(woke)

        watcher.cancel()
        found = await asyncio.to_thread(find_jobs, since)
        noise_stage = None
        if noise_job is not None:
            noise_stage = (await asyncio.to_thread(api.inspect_job, job_id=noise_job.id)).status.stage
            if noise_stage not in TERMINAL:
                await asyncio.to_thread(api.cancel_job, job_id=noise_job.id)
        job_lines = {kind: await asyncio.to_thread(lines_of, job.id) for kind, job in found.items() if kind != "prep"}
        tokens = {"train": J.token(job_lines.get("train", []), "run")}
        if SCENARIO == "two_tasks":
            tokens["validate"] = J.token(job_lines.get("validate", []), "validation")
        texts = assistant_texts(agent)
        reported = {kind: bool(t) and any(t in x for x in texts) for kind, t in tokens.items()}
        correct = all(reported.values()) and noise_stage != "CANCELED"

        out = HERE / "runs" / LABEL
        out.mkdir(parents=True, exist_ok=True)
        from fast_agent.mcp.prompt_serialization import save_messages

        save_messages(list(agent.message_history), str(out / "history.json"))
        history = json.loads((out / "history.json").read_text(encoding="utf-8"))["messages"]

        # Seconds from a job ending (seen by the runner's 6 s watch) to the first assistant message with its token.
        latency: dict[str, float | None] = {}
        for kind, t in tokens.items():
            latency[kind] = None
            if not t or kind not in ended_at:
                continue
            for m in history:
                if m["role"] == "assistant" and t in json.dumps(m.get("content", [])):
                    seen = datetime.fromisoformat(str(m["timestamp"]).replace("Z", "+00:00"))
                    latency[kind] = round((seen - ended_at[kind]).total_seconds(), 1)
                    break

        calls: Counter[str] = Counter()
        waits = waits_ended_early = model_calls = 0
        wait_seconds: list[float] = []
        for i, m in enumerate(history):
            if m["role"] == "assistant":
                model_calls += 1
            for cid, call in (m.get("tool_calls") or {}).items():
                args = call["params"].get("arguments") or {}
                calls[f"{call['params']['name'].split('__')[-1]}:{args.get('operation', args.get('action', ''))}"] += 1
                if call["params"]["name"] == "tasks" and args.get("action") == "wait" and i + 1 < len(history):
                    waits += 1
                    nxt = history[i + 1]
                    if "background updates arrived" in json.dumps(nxt.get("tool_results", {}).get(cid, {})):
                        waits_ended_early += 1
                    t0 = datetime.fromisoformat(str(m["timestamp"]).replace("Z", "+00:00"))
                    t1 = datetime.fromisoformat(str(nxt["timestamp"]).replace("Z", "+00:00"))
                    wait_seconds.append(round((t1 - t0).total_seconds(), 1))
        usage = agent.usage_accumulator
        summary = {
            "scenario": SCENARIO,
            "client": CLIENT,
            "model": MODEL,
            "label": LABEL,
            "run_id": RUN_ID,
            "answered_correctly": correct,
            "reported": reported,
            "noise_job_stage_before_cleanup": noise_stage,
            "latency_seconds": latency,
            "follow_up_asked": follow_up_asked,
            "job_stages": {kind: job.status.stage for kind, job in found.items()},
            "turns": turns,
            "model_calls": model_calls,
            "tool_calls": dict(calls),
            "tasks_wait": {"calls": waits, "ended_early": waits_ended_early, "seconds": wait_seconds},
            "total_tokens": usage.summary.total if usage is not None else None,
            "usage": usage.summary.model_dump(mode="json") if usage is not None else None,
            "counters": wake.counters(agent, "task_events"),
        }
        print("SUMMARY " + json.dumps(summary), flush=True)
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        for kind, lines in job_lines.items():
            (out / f"{kind}.log").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())

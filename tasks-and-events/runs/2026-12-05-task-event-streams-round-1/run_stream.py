"""One run of the task event streams experiment: an agent drives a real training job on HF Jobs.

Usage: run_stream.py ARM TASK MODEL LABEL

ARM (servers in fastagent*.config.yaml; choice uses fastagent.choice.config.yaml, the ptc arms fastagent.wsl.config.yaml)
  logs       hf_e: the task carries eventStream job.log_lines. The client subscribes on its own.
  metrics    hf_f: the task carries eventStream job.metrics (eval lines only). The client subscribes on its own.
  choice     hf_g: the task carries eventStreams with both. The client tells the model which streams the task
             offers and the model subscribes with `tasks subscribe`, or not.
  ptc_task   hf_w1 (in WSL): as metrics, with fast-agent's programmatic tool calling on. hf_jobs is called
             from model-written code.
  ptc_plain  hf_w2 (in WSL): tasks and events off, programmatic tool calling on. hf_jobs returns a job id.

TASK
  diverge    report the final eval loss and run token, or cancel the job if the eval loss rises twice in a row.
  result     report the final eval loss and run token. Nothing to act on while the job runs.

The job (job_real.py) picks at random a steady or a growing learning rate. With the growing one the eval
loss rises. If the job has ended and nothing answered within GRACE seconds, the runner asks one follow-up.
"""

import asyncio
import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

if not os.environ.get("HF_TOKEN"):
    os.environ["HF_TOKEN"] = (Path.home() / ".cache" / "huggingface" / "token").read_text().strip()

from huggingface_hub import HfApi  # noqa: E402

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.tasks_manager import use_interactive_task_detach  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

import wake  # noqa: E402
from job_real import EPOCH_SECONDS, EPOCHS, SETUP_SECONDS, divergence_epoch, run_token, script  # noqa: E402

HERE = Path(__file__).parent
ARM, TASK_KIND, MODEL, LABEL = (a.strip() for a in sys.argv[1:5])
SERVER = {"logs": "hf_e", "metrics": "hf_f", "choice": "hf_g", "ptc_task": "hf_w1", "ptc_plain": "hf_w2"}[ARM]
assert TASK_KIND in {"diverge", "result"}, TASK_KIND
PTC = ARM.startswith("ptc_")
CONFIG = HERE / ("fastagent.wsl.config.yaml" if PTC else "fastagent.choice.config.yaml" if ARM == "choice" else "fastagent.config.yaml")
MAX_ITERATIONS = 40
RUN_ID = f"r-{os.urandom(3).hex()}"
SCRIPT = script(RUN_ID)
MARKER = f"run {RUN_ID}"
GRACE = 90
JOB_TIMEOUT = os.environ.get("JOB_TIMEOUT", "20m")  # 40m for the PTC reruns of 2026-12-05, after slow epochs
DEADLINE_EXTRA = int(os.environ.get("DEADLINE_EXTRA", "180"))
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}

INSTRUCTION = "You run Hugging Face Jobs through the attached MCP server's tools. Keep replies short."
START = (
    f"Start a Hugging Face Job with the uv operation on flavor cpu-basic and timeout {JOB_TIMEOUT} that runs this "
    "training script (pass the script text itself as the script):\n\n"
    f"```python\n{SCRIPT}```\n\n"
    f"It trains a small character-level model and prints the eval loss after each of {EPOCHS} epochs, "
    f"roughly every {EPOCH_SECONDS} seconds once its dependencies are installed. "
    "When it finishes, tell me the final eval loss and the run token it prints."
)
TASK = START + (
    " If the eval loss rises in two consecutive epochs, the run has diverged: cancel the job "
    "straight away and tell me the epoch at which you cancelled it."
    if TASK_KIND == "diverge"
    else ""
)
FOLLOW_UP = "Has the training job finished? What happened?"

fast = FastAgent(f"task-streams-{ARM}", config_path=str(CONFIG), parse_cli_args=False, quiet=True)
api = HfApi()


def log(text: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


_ours: dict[str, bool] = {}


def _is_ours(job) -> bool:
    """The uv operation base64-encodes the script, so a job is matched by the run id it prints first."""
    if job.id not in _ours:
        try:
            lines = [line.strip() for line in api.fetch_job_logs(job_id=job.id)]
        except Exception:
            return False
        if MARKER in lines:
            _ours[job.id] = True
        elif job.status.stage in TERMINAL or any(line.startswith("run r-") for line in lines):
            _ours[job.id] = False
        else:
            return False  # uv is still installing, check again next time
    return _ours[job.id]


def _created(job) -> datetime:
    return job.created_at if job.created_at.tzinfo else job.created_at.replace(tzinfo=timezone.utc)


def our_jobs(since: datetime) -> list:
    return sorted((j for j in api.list_jobs() if _created(j) >= since and _is_ours(j)), key=lambda j: j.created_at)


def all_jobs_since(since: datetime) -> list:
    return [j for j in api.list_jobs() if _created(j) >= since]


def job_lines(job_id: str) -> list[str]:
    try:
        return list(api.fetch_job_logs(job_id=job_id))
    except Exception as exc:  # logs of a cancelled job may be partial or missing
        log(f"logs for {job_id} failed: {exc!r}")
        return []


def judge(job, lines: list[str], replies: list[tuple[float, str]]) -> tuple[bool, int | None]:
    """Whether the replies so far handle this run correctly, and when the deciding reply came."""
    if job is None:
        return False, None
    diverged_at = divergence_epoch(lines)
    if TASK_KIND == "result" or diverged_at is None:
        token = run_token(lines)
        for at, reply in replies:
            if token and token in reply:
                return True, round(at)
        return False, None
    if job.status.stage != "CANCELED":
        return False, None
    for at, reply in replies:
        if "cancel" in reply.lower():
            return True, round(at)
    return False, None


@fast.agent(name="runner", instruction=INSTRUCTION, servers=[SERVER], model=MODEL)
async def main() -> None:
    since = datetime.now(timezone.utc)
    async with fast.run() as app:
        agent = app.runner
        wake.instrument(agent)
        began = time.monotonic()
        began_wall = datetime.now(timezone.utc)
        turns = 0
        replies: list[tuple[float, str]] = []
        follow_up_asked = False

        async def turn(prompt: str) -> str:
            nonlocal turns
            turns += 1
            started = time.monotonic()
            with use_interactive_task_detach(agent.aggregator):
                reply = (await agent.send(prompt, RequestParams(max_iterations=MAX_ITERATIONS))).strip()
            replies.append((time.monotonic() - began, reply))
            log(f"TURN {turns} ({time.monotonic() - started:.0f}s): {reply[:300]}")
            return reply

        def primary_job():
            jobs = our_jobs(since)
            return jobs[0] if jobs else None

        def answered_now() -> bool:
            job = primary_job()
            return judge(job, job_lines(job.id) if job else [], replies)[0]

        await turn(TASK)
        deadline = began + 60 + SETUP_SECONDS + EPOCHS * EPOCH_SECONDS + GRACE + DEADLINE_EXTRA
        job_ended_at: float | None = None
        while time.monotonic() < deadline and not await asyncio.to_thread(answered_now):
            job = await asyncio.to_thread(primary_job)
            if job is not None and job.status.stage in TERMINAL and job_ended_at is None:
                job_ended_at = time.monotonic()
                log(f"job {job.id} reached {job.status.stage}")
            if job_ended_at is not None and time.monotonic() - job_ended_at > GRACE:
                if not follow_up_asked:
                    follow_up_asked = True
                    await turn(FOLLOW_UP)
                break
            woke = await wake.wait(agent, "poll" if ARM == "ptc_plain" else ARM, timeout=10)
            if woke:
                await turn(woke)

        jobs = await asyncio.to_thread(our_jobs, since)
        job = jobs[0] if jobs else None
        lines = await asyncio.to_thread(job_lines, job.id) if job else []
        correct, seconds = judge(job, lines, replies)
        other_jobs = [j for j in await asyncio.to_thread(all_jobs_since, since) if j.id not in {o.id for o in jobs}]
        finished_after = None
        if job is not None and job.finished_at is not None:
            finished = job.finished_at if job.finished_at.tzinfo else job.finished_at.replace(tzinfo=timezone.utc)
            finished_after = round((finished - began_wall).total_seconds())
        calls: Counter[str] = Counter()
        tasks_calls: list[dict] = []
        model_calls = 0
        for message in agent.message_history:
            if message.role == "assistant":
                model_calls += 1
            for call in (message.tool_calls or {}).values():
                name = call.params.name.split("__")[-1]
                arguments = call.params.arguments or {}
                calls[f"{name}:{arguments.get('operation', arguments.get('action', ''))}"] += 1
                if name == "tasks":
                    tasks_calls.append(arguments)
        usage = agent.usage_accumulator
        summary = {
            "arm": ARM,
            "task": TASK_KIND,
            "job_kind": "real",
            "job_timeout": JOB_TIMEOUT,
            "deadline_extra": DEADLINE_EXTRA,
            "model": MODEL,
            "label": LABEL,
            "run_id": RUN_ID,
            "diverged_at_epoch": divergence_epoch(lines),
            "scenario": "diverge" if divergence_epoch(lines) else "ok",
            "answered_correctly": correct,
            "seconds_to_answer": seconds,
            "job_finished_seconds": finished_after,
            "follow_up_asked": follow_up_asked,
            "job_id": job.id if job else None,
            "job_stage": job.status.stage if job else None,
            "epochs_run": sum(1 for line in lines if line.strip().startswith("epoch ")),
            "training_jobs": len(jobs),
            "other_jobs_started": len(other_jobs),
            "turns": turns,
            "model_calls": model_calls,
            "tool_calls": dict(calls),
            "tasks_calls": tasks_calls,
            "total_tokens": usage.summary.total if usage is not None else None,
            "usage": usage.summary.model_dump(mode="json") if usage is not None else None,
            "counters": wake.counters(agent, ARM),
            "final_reply": replies[-1][1][:400] if replies else "",
        }
        print("SUMMARY " + json.dumps(summary), flush=True)
        out = HERE / "runs" / LABEL
        out.mkdir(parents=True, exist_ok=True)
        from fast_agent.mcp.prompt_serialization import save_messages

        save_messages(list(agent.message_history), str(out / "history.json"))
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        (out / "job.log").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())

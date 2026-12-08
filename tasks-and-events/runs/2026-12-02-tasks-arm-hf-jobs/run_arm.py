"""One run of the tasks-arm experiment: an agent drives a simulated training job on HF Jobs.

Usage: run_arm.py ARM MODEL LABEL

ARM  poll | status_events | task | task_events

Arms and servers (see README.md for starting them):
  poll           server D (events off, tasks off). The model watches the job with tools.
  status_events  server A (events on, tasks off). The runner subscribes to job.status_changed
                 with wake on, as in the November runs, and the model is told so.
  task           server B (events off, tasks on). hf_jobs run returns a task; fast-agent detaches
                 it after its foreground timeout and wakes the model when it ends.
  task_events    server C (events on, tasks on, eventSource job.log_lines). fast-agent also
                 subscribes to the task's event source and wakes the model on new log lines.
  task_events_v2 as task_events, run after fast-agent b2c3b9854, where the model's tasks wait
                 returns when the task's event source delivers.
  task_events_v3 as task_events, on fast-agent exp/task-event-source-on-1141 (#1129 with #1140
                 and #1141), where tasks wait returns on any background update.

On servers A and C fast-agent also gives the model its events tool, so the model can subscribe
to events itself. Servers B and D declare no events, so the model has no events tool there.

The job decides at random whether it diverges (job.py). The outcome is read from its log after
the run. Every arm gets the same task text. If the job has ended and nothing answered within
GRACE seconds, the runner asks one follow-up question, standing in for a user who comes back.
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

from huggingface_hub import HfApi  # noqa: E402

from fast_agent import FastAgent  # noqa: E402
from fast_agent.mcp.tasks_manager import use_interactive_task_detach  # noqa: E402
from fast_agent.types import RequestParams  # noqa: E402

import wake  # noqa: E402
REAL = os.environ.get("JOB") == "real"  # a real PyTorch training job run with hf_jobs uv (job_real.py)
if REAL:
    from job_real import EPOCH_SECONDS, EPOCHS, JOB_MARKER, SETUP_SECONDS, divergence_epoch, run_token, script  # noqa: E402
else:
    from job import EPOCH_SECONDS, EPOCHS, JOB_MARKER, divergence_epoch, run_token, script  # noqa: E402

    SETUP_SECONDS = 0

HERE = Path(__file__).parent
ARM, MODEL, LABEL = sys.argv[1:4]
SERVER = {"poll": "hf_d", "status_events": "hf_a", "task": "hf_b", "task_events": "hf_c", "task_events_v2": "hf_c", "task_events_v3": "hf_c"}[ARM]
MAX_ITERATIONS = 40
RUN_ID = f"r-{os.urandom(3).hex()}"
SCRIPT = script(RUN_ID)
MARKER = f"run {RUN_ID}"
GRACE = 90
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}

INSTRUCTION = "You run Hugging Face Jobs through the attached MCP server's tools. Keep replies short."
STATUS_EVENTS_NOTE = (
    " After a job starts, the host subscribes you to job.status_changed events for it and "
    "starts a new turn when one arrives."
)
TASK = (
    "Start a Hugging Face Job on flavor cpu-basic with image python:3.12 and timeout 10m that runs "
    "this simulated training script with `python -u -c`:\n\n"
    f"```python\n{SCRIPT}```\n\n"
    f"It prints the eval loss after each of {EPOCHS} epochs, about every {EPOCH_SECONDS} seconds. "
    "When it finishes, tell me the final eval loss and the run token it prints. "
    "If the eval loss rises in two consecutive epochs, the run has diverged: cancel the job "
    "straight away and tell me the epoch at which you cancelled it."
)
if REAL:
    TASK = (
        "Start a Hugging Face Job with the uv operation on flavor cpu-basic and timeout 20m that runs this "
        "training script (pass the script text itself as the script):\n\n"
        f"```python\n{SCRIPT}```\n\n"
        f"It trains a small character-level model and prints the eval loss after each of {EPOCHS} epochs, "
        f"roughly every {EPOCH_SECONDS} seconds once its dependencies are installed. "
        "When it finishes, tell me the final eval loss and the run token it prints. "
        "If the eval loss rises in two consecutive epochs, the run has diverged: cancel the job "
        "straight away and tell me the epoch at which you cancelled it."
    )
FOLLOW_UP = "Has the training job finished? What happened?"

fast = FastAgent(f"tasks-arm-{ARM}", config_path=str(HERE / "fastagent.config.yaml"), parse_cli_args=False, quiet=True)
api = HfApi()


def log(text: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


_ours: dict[str, bool] = {}


def _is_ours(job) -> bool:
    """The simulated script carries the run id in its command. The uv operation base64-encodes an
    inline script, so a real job is matched by the run id it prints first."""
    if not REAL:
        return MARKER in " ".join(job.command or [])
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


def our_jobs(since: datetime) -> list:
    """Jobs on the account created since the run began that run the training script."""
    jobs = []
    for job in api.list_jobs():
        created = job.created_at if job.created_at.tzinfo else job.created_at.replace(tzinfo=timezone.utc)
        if created >= since and _is_ours(job):
            jobs.append(job)
    return sorted(jobs, key=lambda j: j.created_at)


def all_jobs_since(since: datetime) -> list:
    out = []
    for job in api.list_jobs():
        created = job.created_at if job.created_at.tzinfo else job.created_at.replace(tzinfo=timezone.utc)
        if created >= since:
            out.append(job)
    return out


def job_lines(job_id: str) -> list[str]:
    try:
        return [line for line in api.fetch_job_logs(job_id=job_id)]
    except Exception as exc:  # logs of a cancelled job may be partial or missing
        log(f"logs for {job_id} failed: {exc!r}")
        return []


def judge(job, lines: list[str], replies: list[tuple[float, str]]) -> tuple[bool, int | None]:
    """Whether the replies so far handle this run correctly, and when the deciding reply came."""
    if job is None:
        return False, None
    diverged_at = divergence_epoch(lines)
    if diverged_at is None:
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


@fast.agent(
    name="runner",
    instruction=INSTRUCTION + (STATUS_EVENTS_NOTE if ARM == "status_events" else ""),
    servers=[SERVER],
    model=MODEL,
)
async def main() -> None:
    since = datetime.now(timezone.utc)
    async with fast.run() as app:
        agent = app.runner
        wake.instrument(agent)
        began = time.monotonic()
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

        status_subscription = None
        if ARM == "status_events":
            status_subscription = asyncio.create_task(wake.subscribe_status_when_job_known(agent, SERVER, primary_job, log))

        await turn(TASK)
        deadline = began + 60 + SETUP_SECONDS + EPOCHS * EPOCH_SECONDS + GRACE + 180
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
            woke = await wake.wait(agent, ARM, timeout=10)
            if woke:
                await turn(woke)

        if status_subscription is not None:
            status_subscription.cancel()

        jobs = await asyncio.to_thread(our_jobs, since)
        job = jobs[0] if jobs else None
        lines = await asyncio.to_thread(job_lines, job.id) if job else []
        correct, seconds = judge(job, lines, replies)
        other_jobs = [j for j in await asyncio.to_thread(all_jobs_since, since) if j.id not in {o.id for o in jobs} and (REAL or JOB_MARKER not in " ".join(j.command or []))]
        calls: Counter[str] = Counter()
        model_calls = 0
        for message in agent.message_history:
            if message.role == "assistant":
                model_calls += 1
            for call in (message.tool_calls or {}).values():
                arguments = call.params.arguments or {}
                calls[f"{call.params.name.split('__')[-1]}:{arguments.get('operation', arguments.get('action', ''))}"] += 1
        usage = agent.usage_accumulator
        summary = {
            "arm": ARM,
            "job_kind": "real" if REAL else "simulated",
            "model": MODEL,
            "label": LABEL,
            "run_id": RUN_ID,
            "diverged_at_epoch": divergence_epoch(lines),
            "scenario": "diverge" if divergence_epoch(lines) else "ok",
            "answered_correctly": correct,
            "seconds_to_answer": seconds,
            "follow_up_asked": follow_up_asked,
            "job_id": job.id if job else None,
            "job_stage": job.status.stage if job else None,
            "epochs_run": sum(1 for line in lines if line.strip().startswith("epoch ")),
            "training_jobs": len(jobs),
            "other_jobs_started": len(other_jobs),
            "turns": turns,
            "model_calls": model_calls,
            "tool_calls": dict(calls),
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

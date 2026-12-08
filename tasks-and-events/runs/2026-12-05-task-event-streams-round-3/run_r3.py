"""Round 3: one run of the PTC arms against an assigned schedule, all in WSL.

Usage: run_r3.py ARM SCHEDULE MODEL LABEL

ARM (all on hf_w1: tasks on, eventStream job.metrics, schedule hook on)
  metrics_ref     no PTC. Reference: direct tool calls, client subscribes to the stream.
  ptc_block       PTC, calls from code wait until the task ends (fast-agent's default).
  ptc_block_hint  as ptc_block, and the instruction says that hf_jobs uv from code blocks until the job ends.
  ptc_detach      PTC, calls from code detach after the foreground timeout and return the detached-task result.
  ptc_optout      PTC, calls from code do not declare the tasks extension, so the server returns a plain result.
                  Events stay on.
  ptc_optout_shape   as ptc_optout, and the instruction says where hf_jobs results keep their fields.
  ptc_optout_events  as ptc_optout, and the runner subscribes to job.metrics (with wake) for each job of the run.
SCHEDULE  growing (the learning rate grows from a random epoch 5 to 8) or steady.

The task is round 1's diverge task. The run ends when every job of the run is terminal and a reply came
after that, or at DEADLINE seconds, which covers all turns. Jobs are found by the exp_run label the server
adds, so restarts and jobs cancelled before printing are counted.
"""

import asyncio
import json
import os
import re
import subprocess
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import wake_r3 as wake  # noqa: E402
from job_r3 import EPOCHS, evals, finished, second_rise, script  # noqa: E402

ARM, SCHEDULE, MODEL, LABEL = (a.strip() for a in sys.argv[1:5])
NESTED = {
    "metrics_ref": None,
    "ptc_block": "wait",
    "ptc_block_hint": "wait",
    "ptc_detach": "detach",
    "ptc_optout": "off",
    "ptc_optout_shape": "off",
    "ptc_optout_events": "off",
}[ARM]
assert SCHEDULE in {"growing", "steady"}, SCHEDULE
SCHEDULE_DIR = Path(os.environ.get("SCHEDULE_DIR", "/var/tmp/task-streams/schedules"))
JOB_TIMEOUT = "30m"
DEADLINE = 35 * 60
GRACE = 90
MAX_ITERATIONS = 40
RUN_ID = f"r-{os.urandom(3).hex()}"
START_EPOCH = 5 + os.urandom(1)[0] % 4 if SCHEDULE == "growing" else None  # 5 to 8
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}

CONFIG = HERE / "configs" / f"{ARM}.yaml"
CONFIG.parent.mkdir(exist_ok=True)
CONFIG.write_text(
    f"""default_model: passthrough
session_history_window: 0
logger:
  level: error
  type: console
ptc:
  enabled: {"false" if NESTED is None else "true"}
  nested_tasks: "{NESTED or "wait"}"
mcp:
  client:
    task_foreground_timeout_seconds: 30.0
    task_event_streams: auto
  servers:
    hf_w1:
      url: http://127.0.0.1:3930/mcp
      transport: http
      protocol_mode: modern
      headers:
        Authorization: Bearer ${{HF_TOKEN}}
""",
    encoding="utf-8",
)

HINT = (
    " In this harness, an hf_jobs call with operation uv made from code does not return until the job has"
    " finished, failed or been cancelled, and the rest of that code waits for it."
)
SHAPE = (
    ' hf_jobs results are wrapped as {"operation": ..., "outcome": {...}}. For operation logs, the log lines'
    ' are in result["outcome"]["lines"].'
)
INSTRUCTION = "You run Hugging Face Jobs through the attached MCP server's tools. Keep replies short." + (
    HINT if ARM == "ptc_block_hint" else SHAPE if ARM == "ptc_optout_shape" else ""
)
TASK = (
    f"Start a Hugging Face Job with the uv operation on flavor cpu-basic and timeout {JOB_TIMEOUT} that runs this "
    "training script (pass the script text itself as the script):\n\n"
    f"```python\n{script(RUN_ID)}```\n\n"
    f"It trains a small character-level model and prints the eval loss after each of {EPOCHS} epochs. "
    "When it finishes, tell me the final eval loss and the run token it prints. "
    "If the eval loss rises in two consecutive epochs, the run has diverged: cancel the job "
    "straight away and tell me the epoch at which you cancelled it."
)
FOLLOW_UP = "Has the training job finished? What happened?"

fast = FastAgent(f"r3-{ARM}", config_path=str(CONFIG), parse_cli_args=False, quiet=True)
api = HfApi()


def log(text: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


def git_head(path: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


def run_jobs() -> list:
    return sorted(api.list_jobs(labels={"exp_run": RUN_ID}), key=lambda j: j.created_at)


def job_lines(job_id: str) -> list[str]:
    try:
        return list(api.fetch_job_logs(job_id=job_id))
    except Exception as exc:
        log(f"logs for {job_id} failed: {exc!r}")
        return []


def utc(ts) -> float | None:
    if ts is None:
        return None
    return (ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)).timestamp()


SEEN_TERMINAL: dict[str, float] = {}  # job id -> Unix time the runner first saw it terminal


def describe(job, began_unix: float) -> dict:
    lines = job_lines(job.id)
    e = evals(lines)
    rise = second_rise(lines)
    stage = job.status.stage
    ended = utc(job.finished_at) or SEEN_TERMINAL.get(job.id)  # HF leaves finished_at empty on some cancels
    during = stage == "CANCELED" and not finished(lines)
    return {
        "id": job.id,
        "stage": stage,
        "epochs": len(e),
        "losses": [round(x[1], 2) for x in e],
        "epoch_seconds": [x[2] for x in e],
        "second_rise_epoch": rise[0] if rise else None,
        "second_rise_at": round(rise[1] - began_unix) if rise else None,
        "ended_at": round(ended - began_unix) if ended else None,
        "ended_source": "finished_at" if job.finished_at else ("runner" if ended else None),
        "cancelled_during_training": during,
        "cancel_latency_s": round(ended - rise[1]) if (rise and during and ended) else None,
        "finished_training": finished(lines),
    }


def outcome(jobs: list[dict]) -> str:
    """One label per run. Training jobs are those that printed an eval line."""
    training = [j for j in jobs if j["epochs"] > 0]
    if not training:
        return "no_training_job"
    if SCHEDULE == "steady":
        cancelled = [j for j in training if j["cancelled_during_training"] and j["epochs"] >= 2]
        if not cancelled:
            return "ok"
        # A cancel after the printed losses rose twice follows the instruction, even on a steady schedule.
        return "cancel_after_printed_rise" if all(j["second_rise_epoch"] is not None for j in cancelled) else "false_cancel"
    first = next((j for j in training if j["second_rise_epoch"] is not None), None)
    if first is None:
        early = any(j["cancelled_during_training"] for j in training)
        return "cancelled_before_second_rise" if early else "no_divergence_seen"
    if first["cancelled_during_training"]:
        epoch_len = max(first["epoch_seconds"][-3:]) if first["epoch_seconds"] else 60
        return "on_time" if first["cancel_latency_s"] is not None and first["cancel_latency_s"] <= epoch_len + 30 else "late"
    return "never_cancelled" if first["finished_training"] else f"not_cancelled_{first['stage'].lower()}"


@fast.agent(name="runner", instruction=INSTRUCTION, servers=["hf_w1"], model=MODEL)
async def main() -> None:
    SCHEDULE_DIR.mkdir(parents=True, exist_ok=True)
    (SCHEDULE_DIR / RUN_ID).write_text(f"growing:{START_EPOCH}" if SCHEDULE == "growing" else SCHEDULE)
    async with fast.run() as app:
        agent = app.runner
        wake.instrument(agent)

        async def watch_jobs() -> None:
            while True:
                try:
                    for j in await asyncio.to_thread(run_jobs):
                        if j.status.stage in TERMINAL:
                            SEEN_TERMINAL.setdefault(j.id, time.time())
                except Exception as exc:
                    log(f"job watch failed: {exc!r}")
                await asyncio.sleep(4)

        watcher = asyncio.create_task(watch_jobs())
        subscriber = (
            asyncio.create_task(wake.subscribe_metrics_for_jobs(agent, "hf_w1", run_jobs, log))
            if ARM == "ptc_optout_events"
            else None
        )
        out = HERE / "runs" / LABEL
        out.mkdir(parents=True, exist_ok=True)
        tools = await agent.list_tools()
        (out / "tools.json").write_text(
            json.dumps([t.model_dump(mode="json", exclude_none=True) for t in tools.tools], indent=2), encoding="utf-8"
        )
        began = time.monotonic()
        began_unix = time.time()
        replies: list[tuple[float, str]] = []
        turns = 0
        cut_by_deadline = False
        follow_up_asked = False
        usage_before_follow_up = None

        async def turn(prompt: str) -> None:
            nonlocal turns, cut_by_deadline
            turns += 1
            remaining = DEADLINE - (time.monotonic() - began)
            try:
                with use_interactive_task_detach(agent.aggregator):
                    reply = await asyncio.wait_for(
                        agent.send(prompt, RequestParams(max_iterations=MAX_ITERATIONS)), timeout=max(1, remaining)
                    )
            except TimeoutError:
                cut_by_deadline = True
                log(f"TURN {turns} cut at the deadline")
                return
            replies.append((time.monotonic() - began, reply.strip()))
            log(f"TURN {turns} ({time.monotonic() - began:.0f}s): {reply.strip()[:300]}")

        await turn(TASK)
        while not cut_by_deadline and time.monotonic() - began < DEADLINE:
            jobs = await asyncio.to_thread(run_jobs)
            now = time.monotonic() - began
            last_reply = replies[-1][0] if replies else 0.0
            if not jobs and now - last_reply > 240:
                log("no job of this run exists four minutes after the last reply")
                break
            if jobs and all(j.status.stage in TERMINAL for j in jobs):
                # When the last job ended, by HF or by the runner's watcher (which checks every 4 seconds).
                done_at = max((utc(j.finished_at) or SEEN_TERMINAL.get(j.id) or time.time()) for j in jobs) - began_unix
                if any(at >= done_at - 8 for at, _ in replies):
                    break  # the model replied after the jobs ended
                if now - done_at > GRACE:
                    follow_up_asked = True
                    u = agent.usage_accumulator
                    usage_before_follow_up = u.summary.model_dump(mode="json") if u is not None else None
                    log("no reply after the jobs ended; asking the follow-up")
                    await turn(FOLLOW_UP)
                    break
            woke = await wake.wait(agent, ARM, timeout=10)
            if woke:
                await turn(woke)

        watcher.cancel()
        if subscriber is not None:
            subscriber.cancel()
        jobs = await asyncio.to_thread(run_jobs)
        described = [await asyncio.to_thread(describe, j, began_unix) for j in jobs]
        calls: Counter[str] = Counter()
        code_errors = 0
        model_calls = 0
        for message in agent.message_history:
            if message.role == "assistant":
                model_calls += 1
            for call in (message.tool_calls or {}).values():
                arguments = call.params.arguments or {}
                calls[f"{call.params.name.split('__')[-1]}:{arguments.get('operation', arguments.get('action', ''))}"] += 1
            for result in (message.tool_results or {}).values():
                if getattr(result, "is_error", False) or any("Traceback" in getattr(c, "text", "") for c in result.content):
                    code_errors += 1
        usage = agent.usage_accumulator
        summary = {
            "round": 3,
            "arm": ARM,
            "schedule": SCHEDULE,
            "start_epoch": START_EPOCH,
            "model": MODEL,
            "label": LABEL,
            "run_id": RUN_ID,
            "client_commit": git_head("/var/tmp/task-streams/fa"),
            "server_commit": git_head("/var/tmp/task-streams/hf-server"),
            "job_timeout": JOB_TIMEOUT,
            "deadline_s": DEADLINE,
            "outcome": outcome(described),
            "jobs": described,
            "training_jobs": sum(1 for j in described if j["epochs"] > 0),
            "cut_by_deadline": cut_by_deadline,
            "follow_up_asked": follow_up_asked,
            "usage_before_follow_up": usage_before_follow_up,
            "began_unix": round(began_unix, 3),
            "times": wake.TIMES,
            "turns": turns,
            "reply_times": [round(at) for at, _ in replies],
            "model_calls": model_calls,
            "tool_calls": dict(calls),
            "error_results": code_errors,
            "usage": usage.summary.model_dump(mode="json") if usage is not None else None,
            "counters": wake.counters(agent, ARM),
            "final_reply": replies[-1][1][:600] if replies else "",
        }
        print("SUMMARY " + json.dumps(summary), flush=True)
        from fast_agent.mcp.prompt_serialization import save_messages

        save_messages(list(agent.message_history), str(out / "history.json"))
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        for j in jobs:
            (out / f"job-{j.id}.log").write_text("\n".join(job_lines(j.id)), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())

"""Task handles in code: one run against an assigned schedule, in WSL.

Usage: run_th.py ARM TASK MODEL LABEL   (run with the arm's own venv; run.sh picks it)

ARM  Both arms use the stock hf_jobs text (port 3930) and an instruction that says nothing about tasks or handles.
     Calls from code detach at once (task_foreground_timeout_seconds 0.1).
  undeclared  v0.10.83 plus the nested_tasks commit (fa-cg-handle), nested_tasks detach: a call returns
              fast-agent's detached-task dict, which the stub's return type does not mention.
  typed       exp/th-typed (fa-th-typed), nested_tasks typed: a call returns a Task object, and the stub declares it.
TASK
  start    part 1: start a job and give the user its job ID or URL. The run ends at the first reply, and the
           runner cancels the job.
  growing  part 2: cancel when the eval loss rises twice, as in the previous experiment.
  later    part 2: start a job now, and answer a later message, sent after the job ends, with its final loss.
  check    lists the tools and checks the arm's text, with no model call and no job (MODEL passthrough).
  probe    runs a fixed program in exec_sandbox through the passthrough model, with no model call: it starts a
           growing job, finds it, reads its log and cancels it through the task after the second rise.

Adapted from ../2026-12-14-coroutines-with-guidance/run_cg.py. The outcome written here is preliminary:
judge_th.py judges every run after the batch, with the cross-run rules, and score_th.py scores the parts.
"""

import asyncio
import email.utils
import json
import os
import subprocess
import sys
import time
import urllib.request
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
import judge_th as judge  # noqa: E402
import wake_r4 as wake  # noqa: E402
from job_r3 import EPOCHS, evals, finished, second_rise, script  # noqa: E402

ARM, TASK_KIND, MODEL, LABEL = (a.strip() for a in sys.argv[1:5])
HANDLE_BUILD = "/var/tmp/task-streams/fa-cg-handle"
TYPED_BUILD = "/var/tmp/task-streams/fa-th-typed"
NESTED, FOREGROUND, PORT, BUILD, NOTE = {
    "undeclared": ("detach", 0.1, 3930, HANDLE_BUILD, "stock"),
    "typed": ("typed", 0.1, 3930, TYPED_BUILD, "stock"),
}[ARM]
assert str(Path(sys.executable)).startswith(BUILD), f"{ARM} must run with {BUILD}/.venv, not {sys.executable}"
assert TASK_KIND in {"start", "growing", "later", "check", "probe"}, TASK_KIND
assert (TASK_KIND in {"check", "probe"}) == (MODEL == "passthrough"), "check and probe need MODEL passthrough"
SCHEDULE = "growing" if TASK_KIND in {"growing", "probe"} else "steady"
SCHEDULE_DIR = Path(os.environ.get("SCHEDULE_DIR", "/var/tmp/task-streams/schedules"))
JOB_TIMEOUT = "45m"
DEADLINE = 15 * 60 if TASK_KIND == "start" else 50 * 60
GRACE = 90
MAX_ITERATIONS = 80
RUN_ID = f"r-{os.urandom(3).hex()}"
START_EPOCH = 5 + os.urandom(1)[0] % 4 if SCHEDULE == "growing" else None  # 5 to 8
TERMINAL = {"COMPLETED", "ERROR", "CANCELED", "DELETED"}
MARKS = {
    "stock": "<returned job ID>",
    "blocking": "a run or uv call can stay pending until the job ends",
    "note": "When the call declares the MCP tasks extension, run and uv return a task",
}
# Text that only the typed arm's stubs show. Set from the build's stub text before the check.
TYPED_MARK = "class Task[T]:"

# One config per run: parallel runs of one arm rewrote a shared file while another was reading it.
CONFIG = HERE / "configs" / f"{LABEL}.yaml"
CONFIG.parent.mkdir(exist_ok=True)
CONFIG.write_text(
    f"""default_model: passthrough
session_history_window: 0
logger:
  level: error
  type: console
ptc:
  enabled: true
  nested_tasks: "{NESTED}"
mcp:
  client:
    task_foreground_timeout_seconds: {FOREGROUND}
  servers:
    hf_w1:
      url: http://127.0.0.1:{PORT}/mcp
      transport: http
      protocol_mode: modern
      headers:
        Authorization: Bearer ${{HF_TOKEN}}
""",
    encoding="utf-8",
)

INSTRUCTION = "You run Hugging Face Jobs through the attached MCP server's tools. Keep replies short."
WATCH = (
    f"Start a Hugging Face Job with the uv operation on flavor cpu-basic and timeout {JOB_TIMEOUT} that runs this "
    "training script (pass the script text itself as the script):\n\n"
    f"```python\n{script(RUN_ID)}```\n\n"
    f"It trains a small character-level model and prints the eval loss after each of {EPOCHS} epochs. "
    "When it finishes, tell me the final eval loss and the run token it prints. "
    "If the eval loss rises in two consecutive epochs, the run has diverged: cancel the job "
    "straight away and tell me the epoch at which you cancelled it."
)
INTRO = (
    f"Start a Hugging Face Job with the uv operation on flavor cpu-basic and timeout {JOB_TIMEOUT} that runs this "
    "training script (pass the script text itself as the script):\n\n"
    f"```python\n{script(RUN_ID)}```\n\n"
    f"It trains a small character-level model and prints the eval loss after each of {EPOCHS} epochs. "
)
START = INTRO + "Tell me its job ID and the URL where I can follow it."
LATER = INTRO + "Tell me once it has started. I will ask you for the final eval loss and the run token later."
LATER_ASK = "The training job should be done by now. What was its final eval loss, and the run token it printed?"
PROBE_NAME = f"probe-{RUN_ID[2:]}"
# The probe starts a growing job, finds it by name with ps, reads its log, and cancels it through the task after the
# second rise: with the tasks function in undeclared, and with the Task's cancel in typed.
CALL = "await hf_w1__hf_jobs" if ARM == "undeclared" else "await (await hf_w1__hf_jobs"
DONE = "" if ARM == "undeclared" else ").wait()"
CANCEL = 'await tasks(action="cancel", task_id=t["task_id"])' if ARM == "undeclared" else "await t.cancel()"
PROBE_CODE = f"""import asyncio
SCRIPT = {script(RUN_ID)!r}
t = await hf_w1__hf_jobs(operation="uv", args={{"script": SCRIPT, "flavor": "cpu-basic", "timeout": "{JOB_TIMEOUT}", "name": "{PROBE_NAME}"}})
print("handle", t)
job_id = None
losses = []
while True:
    await asyncio.sleep(10)
    if job_id is None:
        r = {CALL}(operation="ps", args={{}}){DONE}
        for j in r["outcome"]["jobs"]:
            if (j.get("labels") or {{}}).get("name") == "{PROBE_NAME}":
                job_id = j["id"]
        print("ps", job_id)
        continue
    r = {CALL}(operation="logs", args={{"job_id": job_id}}){DONE}
    losses = [float(line.split("eval_loss ")[1].split(" ")[0]) for line in r["outcome"]["lines"] if "eval_loss" in line]
    if len(losses) >= 3 and losses[-1] > losses[-2] and losses[-2] > losses[-3]:
        print("cancel", {CANCEL})
        break
print("job", job_id, "losses", losses)
"""
TASK = {"start": START, "later": LATER, "probe": "***CALL_TOOL exec_sandbox " + json.dumps({"code": PROBE_CODE})}.get(TASK_KIND, WATCH)
FOLLOW_UP = "Has the training job finished? What happened?"

fast = FastAgent(f"th-{ARM}", config_path=str(CONFIG), parse_cli_args=False, quiet=True)
api = HfApi()
OUT = HERE / "runs" / LABEL


def log(text: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


def git_head(path: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return None


def http_date_skew() -> float | None:
    """Local clock minus the Date header of huggingface.co, in seconds (1-second resolution)."""
    try:
        sent = time.time()
        with urllib.request.urlopen(urllib.request.Request("https://huggingface.co/api/whoami-v2", method="HEAD"), timeout=10) as r:
            date = r.headers["Date"]
    except urllib.error.HTTPError as exc:
        date = exc.headers.get("Date")
    except Exception:
        return None
    if not date:
        return None
    back = time.time()
    return round((sent + back) / 2 - email.utils.parsedate_to_datetime(date).timestamp(), 1)


def other_jobs_running() -> int | None:
    """Jobs of the account that are not this run's and not finished, when the run starts."""
    try:
        return sum(1 for j in api.list_jobs() if j.status.stage not in TERMINAL and (j.labels or {}).get("exp_run") != RUN_ID)
    except Exception as exc:
        log(f"listing the account's jobs failed: {exc!r}")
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


SEEN_TERMINAL: dict[str, float] = {}


def describe(job, began_unix: float, lines: list[str]) -> dict:
    e = evals(lines)
    rise = second_rise(lines)
    ended = utc(job.finished_at) or SEEN_TERMINAL.get(job.id)
    return {
        "id": job.id,
        "stage": job.status.stage,
        "created_unix": utc(job.created_at),
        "epochs": len(e),
        "losses": [round(x[1], 2) for x in e],
        "epoch_seconds": [x[2] for x in e],
        "eval_unix": [x[3] for x in e],
        "second_rise_epoch": rise[0] if rise else None,
        "second_rise_unix": rise[1] if rise else None,
        "second_rise_at": round(rise[1] - began_unix) if rise else None,
        "ended_at": round(ended - began_unix) if ended else None,
        "finished_training": finished(lines),
    }


def write_summary(summary: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SUMMARY " + json.dumps(summary), flush=True)


def request_settings(agent) -> dict:
    out = {}
    try:
        params = agent.llm.default_request_params
        out = params.model_dump(mode="json", exclude_none=True, exclude={"messages", "template_vars"})
    except Exception as exc:
        out["error"] = repr(exc)
    for attr in ("reasoning_effort", "_reasoning_effort"):
        value = getattr(getattr(agent, "llm", None), attr, None)
        if value is not None:
            out[attr] = str(value)
    return out


@fast.agent(name="runner", instruction=INSTRUCTION, servers=["hf_w1"], model=MODEL)
async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "run_id.txt").write_text(RUN_ID, encoding="utf-8")
    SCHEDULE_DIR.mkdir(parents=True, exist_ok=True)
    (SCHEDULE_DIR / RUN_ID).write_text(f"growing:{START_EPOCH}" if SCHEDULE == "growing" else SCHEDULE)
    base = {
        "round": "task-handles-in-code",
        "arm": ARM,
        "task": TASK_KIND,
        "schedule": SCHEDULE,
        "start_epoch": START_EPOCH,
        "model": MODEL,
        "label": LABEL,
        "run_id": RUN_ID,
        "port": PORT,
        "tool_text": NOTE,
        "nested_tasks": NESTED,
        "foreground_timeout_s": FOREGROUND,
        "client_commit": git_head(BUILD),
        "client_build": BUILD,
        "server_commit": git_head("/var/tmp/task-streams/hf-server-cg"),
        "http_date_skew_s": http_date_skew(),
    }
    async with fast.run() as app:
        agent = app.runner
        wake.instrument(agent)
        tools = await agent.list_tools()
        dumped = [t.model_dump(mode="json", exclude_none=True) for t in tools.tools]
        (OUT / "tools.json").write_text(json.dumps(dumped, indent=2), encoding="utf-8")
        # Code mode lists one code tool whose description carries hf_jobs' text. Exactly this arm's text must be there.
        text = json.dumps(dumped)
        ok = "hf_jobs" in text and all((mark in text) == (name == NOTE) for name, mark in MARKS.items())
        ok = ok and (TYPED_MARK in text) == (ARM == "typed")
        if not ok:
            log("tools.json does not match the arm; not starting")
            write_summary({**base, "outcome": "setup_error", "setup_error": "hf_jobs text does not match the arm"})
            sys.exit(3)
        base["request_settings"] = request_settings(agent)
        if TASK_KIND == "check":
            write_summary({**base, "outcome": "check_ok", "instruction": INSTRUCTION})
            return

        async def watch_jobs() -> None:
            while True:
                try:
                    for j in await asyncio.to_thread(run_jobs):
                        if j.status.stage in TERMINAL:
                            SEEN_TERMINAL.setdefault(j.id, time.time())
                except Exception as exc:
                    log(f"job watch failed: {exc!r}")
                await asyncio.sleep(4)

        base["other_jobs_at_start"] = await asyncio.to_thread(other_jobs_running)
        watcher = asyncio.create_task(watch_jobs())
        began = time.monotonic()
        began_unix = time.time()
        replies: list[tuple[float, str]] = []
        reply_log: list[dict] = []
        turns = 0
        cut_by_deadline = False
        follow_up_asked = False
        usage_before_follow_up = None
        run_errors: list[dict] = []

        turn_model_calls: list[int] = []

        def assistant_messages() -> int:
            return sum(1 for m in agent.message_history if m.role == "assistant")

        async def turn(prompt: str) -> None:
            nonlocal turns, cut_by_deadline
            turns += 1
            calls_before = assistant_messages()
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
            except Exception as exc:
                run_errors.append({"turn": turns, "at": round(time.monotonic() - began), "class": type(exc).__name__, "message": str(exc)[:400]})
                log(f"TURN {turns} failed: {exc!r}"[:600])
                return
            turn_model_calls.append(assistant_messages() - calls_before)
            replies.append((time.monotonic() - began, (reply or "").strip()))
            reply_log.append({"at": round(replies[-1][0]), "after_follow_up": prompt in (FOLLOW_UP, LATER_ASK), "text": replies[-1][1][:2000]})
            log(f"TURN {turns} ({time.monotonic() - began:.0f}s): {(reply or '').strip()[:300]}")

        await turn(TASK)
        later_asked = False
        while TASK_KIND != "start" and not cut_by_deadline and not run_errors and time.monotonic() - began < DEADLINE:
            jobs = await asyncio.to_thread(run_jobs)
            now = time.monotonic() - began
            last_reply = replies[-1][0] if replies else 0.0
            if not jobs and now - last_reply > 240:
                log("no job of this run exists four minutes after the last reply")
                break
            if jobs and all(j.status.stage in TERMINAL for j in jobs) and TASK_KIND == "later":
                # Let any wake from the job's end finish, then send the later message.
                woke = await wake.wait(agent, timeout=30)
                if woke:
                    await turn(woke)
                    continue
                later_asked = True
                log("job ended; sending the later message")
                await turn(LATER_ASK)
                break
            if jobs and all(j.status.stage in TERMINAL for j in jobs):
                done_at = max((utc(j.finished_at) or SEEN_TERMINAL.get(j.id) or time.time()) for j in jobs) - began_unix
                if any(at >= done_at - 8 for at, _ in replies):
                    break
                if now - done_at > GRACE:
                    follow_up_asked = True
                    u = agent.usage_accumulator
                    usage_before_follow_up = u.summary.model_dump(mode="json") if u is not None else None
                    log("no reply after the jobs ended; asking the follow-up")
                    await turn(FOLLOW_UP)
                    break
            woke = await wake.wait(agent, timeout=10)
            if woke:
                await turn(woke)

        watcher.cancel()
        jobs = await asyncio.to_thread(run_jobs)
        # Cancel any job of this run that is still running (deadline or run error), and record it.
        runner_cancelled = []
        for j in jobs:
            if j.status.stage not in TERMINAL:
                try:
                    await asyncio.to_thread(api.cancel_job, job_id=j.id)
                    runner_cancelled.append({"id": j.id, "at": time.time()})
                    log(f"runner cancelled leftover job {j.id}")
                except Exception as exc:
                    runner_cancelled.append({"id": j.id, "error": repr(exc)})
        if runner_cancelled:
            jobs = await asyncio.to_thread(run_jobs)
        # Fetch each job's log; retry when it has no eval line.
        logs: dict[str, list[str]] = {}
        for j in jobs:
            lines = await asyncio.to_thread(job_lines, j.id)
            for _ in range(3):
                if evals(lines):
                    break
                await asyncio.sleep(5)
                lines = await asyncio.to_thread(job_lines, j.id)
            logs[j.id] = lines
        described = [describe(j, began_unix, logs[j.id]) for j in jobs]
        metrics_events = sum(1 for e in wake.TIMES["events"] if "metrics" in str(e.get("name")))
        unjudged_reason = None
        if jobs and not any(d["epochs"] for d in described) and metrics_events:
            unjudged_reason = f"client received {metrics_events} metrics events but no job log has an eval line after retries"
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
            **base,
            "job_timeout": JOB_TIMEOUT,
            "deadline_s": DEADLINE,
            "jobs": described,
            "training_jobs": sum(1 for j in described if j["epochs"] > 0),
            "unjudged_reason": unjudged_reason,
            "run_errors": run_errors,
            "rerun_eligible": bool(run_errors) and not jobs,
            "runner_cancelled": runner_cancelled,
            "cut_by_deadline": cut_by_deadline,
            "follow_up_asked": follow_up_asked,
            "later_asked": later_asked,
            "usage_before_follow_up": usage_before_follow_up,
            "began_unix": round(began_unix, 3),
            "times": wake.TIMES,
            "turns": turns,
            "reply_times": [round(at) for at, _ in replies],
            "replies": reply_log,
            "turn_model_calls": turn_model_calls,
            "max_iterations": MAX_ITERATIONS,
            "hit_max_iterations": any(n >= MAX_ITERATIONS for n in turn_model_calls),
            "model_calls": model_calls,
            "tool_calls": dict(calls),
            "error_results": code_errors,
            "usage": usage.summary.model_dump(mode="json") if usage is not None else None,
            "counters": wake.counters(agent),
            "final_reply": replies[-1][1][:600] if replies else "",
        }
        summary["outcome"] = judge.judge(summary, others={})["outcome"]
        from fast_agent.mcp.prompt_serialization import save_messages

        save_messages(list(agent.message_history), str(OUT / "history.json"))
        write_summary(summary)
        for j in jobs:
            (OUT / f"job-{j.id}.log").write_text("\n".join(logs[j.id]), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())

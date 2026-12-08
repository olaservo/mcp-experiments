"""Round 3: waking the agent, counting protocol traffic, and timing cancels and event deliveries.

Adapted from ../wake.py. Client: exp/task-event-streams-r3 (fast-agent 0.10.79 plus task event streams).

API facts (fast-agent-tasks-exp at 8651e96e5):
- agent.background_wake.wait_for_wake() returns when an event from a wake subscription, a task's
  terminal update or an input_required update is queued (background_wake.py:182).
- agent.send() drains queued wake messages and appends them as user messages (tool_runner.py:228).
- A task detaches only inside use_interactive_task_detach(aggregator) (tasks_manager.py:99).
- Polls go through aggregator.poll_events and aggregator.get_task, patched here to count them.
"""

import asyncio
import time
from collections import Counter

WAKE_PROMPT = "Background updates arrived."

_counts: Counter[str] = Counter()
_patched: set[int] = set()
# Unix times of client-side actions: cancel calls (hf_jobs cancel or tasks cancel) and event items.
TIMES: dict[str, list] = {"hf_jobs_cancel": [], "tasks_cancel": [], "events": []}


def instrument(agent) -> None:
    """Count events/poll and background tasks/get calls on this agent's aggregator."""
    aggregator = agent.aggregator
    if id(aggregator) in _patched:
        return
    _patched.add(id(aggregator))
    original_poll = aggregator.poll_events
    original_get = aggregator.get_task

    async def counting_poll(*args, **kwargs):
        _counts["events/poll"] += 1
        return await original_poll(*args, **kwargs)

    async def counting_get(*args, **kwargs):
        _counts["tasks/get (background)"] += 1
        return await original_get(*args, **kwargs)

    original_call = aggregator.call_tool

    async def timing_call(name, arguments=None, *args, **kwargs):
        if "hf_jobs" in str(name) and (arguments or {}).get("operation") == "cancel":
            TIMES["hf_jobs_cancel"].append({"at": time.time(), "args": (arguments or {}).get("args")})
        return await original_call(name, arguments, *args, **kwargs)

    aggregator.poll_events = counting_poll
    aggregator.get_task = counting_get
    aggregator.call_tool = timing_call
    try:
        manager = aggregator.tasks
        original_cancel = manager.cancel_task

        async def timing_cancel(handle, *args, **kwargs):
            TIMES["tasks_cancel"].append({"at": time.time(), "handle": handle})
            return await original_cancel(handle, *args, **kwargs)

        manager.cancel_task = timing_cancel
    except Exception as exc:
        _counts[f"tasks cancel not timed: {exc!r}"] += 1

    def note(item) -> None:
        _counts[f"event items: {item.kind}"] += 1
        TIMES["events"].append({"at": time.time(), "kind": item.kind, "name": getattr(item, "name", None)})

    aggregator.events.add_listener(note)


async def subscribe_metrics_for_jobs(agent, server, run_jobs, log) -> None:
    """ptc_optout_events arm: subscribe to job.metrics with wake for each job of the run once it exists."""
    done: set[str] = set()
    while True:
        try:
            for job in await asyncio.to_thread(run_jobs):
                if job.id not in done:
                    done.add(job.id)
                    await agent.aggregator.events.subscribe(server, "job.metrics", {"job_id": job.id}, wake=True)
                    TIMES.setdefault("runner_subscribed", []).append({"at": time.time(), "job": job.id})
                    log(f"runner subscribed job.metrics for {job.id}")
        except Exception as exc:
            log(f"runner subscribe failed: {exc!r}")
        await asyncio.sleep(3)


async def wait(agent, arm: str, timeout: float) -> str | None:
    """Wait up to timeout seconds for a background wake. Returns the turn prompt, or None."""
    if arm == "poll":
        await asyncio.sleep(timeout)
        return None
    try:
        await asyncio.wait_for(agent.background_wake.wait_for_wake(), timeout=timeout)
    except TimeoutError:
        return None
    _counts["wakes"] += 1
    return WAKE_PROMPT


def counters(agent, arm: str) -> dict:
    out = dict(_counts)
    try:
        out["task_entries"] = [
            {"handle": e.handle, "status": e.status, "expired": e.expired} for e in agent.aggregator.tasks.entries()
        ]
    except Exception as exc:  # the poll and status_events arms have no task manager entries
        out["task_entries_error"] = repr(exc)
    return out

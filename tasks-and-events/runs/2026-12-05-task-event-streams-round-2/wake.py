"""Waking the agent and counting protocol traffic, against fast-agent PR 1129 plus exp/task-event-source.

API facts (fast-agent-tasks-exp at 8651e96e5):
- agent.background_wake.wait_for_wake() returns when an event from a wake subscription, a task's
  terminal update or an input_required update is queued (background_wake.py:182).
- agent.send() drains queued wake messages and appends them as user messages (tool_runner.py:228).
- A task detaches only inside use_interactive_task_detach(aggregator) (tasks_manager.py:99).
- Polls go through aggregator.poll_events and aggregator.get_task, patched here to count them.
"""

import asyncio
from collections import Counter

WAKE_PROMPT = "Background updates arrived."

_counts: Counter[str] = Counter()
_patched: set[int] = set()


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

    aggregator.poll_events = counting_poll
    aggregator.get_task = counting_get

    def note(item) -> None:
        _counts[f"event items: {item.kind}"] += 1

    aggregator.events.add_listener(note)


async def subscribe_status_when_job_known(agent, server, primary_job, log) -> None:
    """status_events arm: subscribe to job.status_changed once the job exists, as in November."""
    while (job := await asyncio.to_thread(primary_job)) is None:
        await asyncio.sleep(2)
    log(f"found job {job.id}, subscribing to job.status_changed")
    await agent.aggregator.events.subscribe(server, "job.status_changed", {"job_id": job.id}, wake=True)
    log("subscribed")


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

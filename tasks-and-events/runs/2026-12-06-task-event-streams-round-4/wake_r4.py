"""Round 4: waking the agent, counting protocol traffic, and timing every hf_jobs call and task cancel.

Adapted from ../round3/wake_r3.py. Changes: every hf_jobs call is recorded (operation, arguments without the
script text, start and end time, error flag), and each tasks cancel records the job id its handle maps to and
whether it succeeded. Nested calls from code and direct calls both go through aggregator.call_tool
(mcp_agent.py _call_tool_route).
"""

import asyncio
import time
from collections import Counter

WAKE_PROMPT = "Background updates arrived."

_counts: Counter[str] = Counter()
_patched: set[int] = set()
TIMES: dict[str, list] = {"hf_jobs_calls": [], "hf_jobs_cancel": [], "tasks_cancel": [], "events": []}


def _clean_args(args) -> dict:
    if not isinstance(args, dict):
        return {"_raw_type": type(args).__name__}
    out = {}
    for k, v in args.items():
        if k == "script":
            out[k] = f"<{len(str(v))} chars>"
        elif isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v if not isinstance(v, str) or len(v) <= 200 else v[:200]
        else:
            out[k] = f"<{type(v).__name__}>"
    return out


def _job_of_task(remote_task_id: str) -> str | None:
    """Server task ids are `<namespace>/<jobId>.<signature>`. Keep only the job id."""
    try:
        return remote_task_id.split("/", 1)[1].split(".", 1)[0]
    except Exception:
        return None


def instrument(agent) -> None:
    aggregator = agent.aggregator
    if id(aggregator) in _patched:
        return
    _patched.add(id(aggregator))
    original_poll = aggregator.poll_events
    original_get = aggregator.get_task
    original_call = aggregator.call_tool

    async def counting_poll(*args, **kwargs):
        _counts["events/poll"] += 1
        return await original_poll(*args, **kwargs)

    async def counting_get(*args, **kwargs):
        _counts["tasks/get (background)"] += 1
        return await original_get(*args, **kwargs)

    async def timing_call(name, arguments=None, *args, **kwargs):
        if "hf_jobs" not in str(name):
            return await original_call(name, arguments, *args, **kwargs)
        arguments = arguments or {}
        record = {
            "at": time.time(),
            "op": arguments.get("operation"),
            "args": _clean_args(arguments.get("args")),
        }
        TIMES["hf_jobs_calls"].append(record)
        try:
            result = await original_call(name, arguments, *args, **kwargs)
        except Exception as exc:
            record.update(end=time.time(), is_error=True, exception=type(exc).__name__)
            raise
        record.update(end=time.time(), is_error=bool(getattr(result, "is_error", None) if hasattr(result, "is_error") else getattr(result, "isError", False)))
        if record["op"] == "cancel":
            TIMES["hf_jobs_cancel"].append(
                {"at": record["at"], "end": record["end"], "args": record["args"], "is_error": record["is_error"]}
            )
        return result

    aggregator.poll_events = counting_poll
    aggregator.get_task = counting_get
    aggregator.call_tool = timing_call
    try:
        manager = aggregator.tasks
        original_cancel = manager.cancel_task

        async def timing_cancel(handle, *args, **kwargs):
            entry = next((e for e in manager.entries() if e.handle == handle), None)
            record = {
                "at": time.time(),
                "handle": handle,
                "job_id": _job_of_task(entry.remote_task_id) if entry is not None else None,
            }
            TIMES["tasks_cancel"].append(record)
            try:
                out = await original_cancel(handle, *args, **kwargs)
            except Exception as exc:
                record.update(ok=False, exception=type(exc).__name__)
                raise
            record["ok"] = True
            return out

        manager.cancel_task = timing_cancel
    except Exception as exc:
        _counts[f"tasks cancel not timed: {exc!r}"] += 1

    def note(item) -> None:
        _counts[f"event items: {item.kind}"] += 1
        TIMES["events"].append({"at": time.time(), "kind": item.kind, "name": getattr(item, "name", None)})

    aggregator.events.add_listener(note)


async def wait(agent, timeout: float) -> str | None:
    """Wait up to timeout seconds for a background wake. Returns the turn prompt, or None."""
    try:
        await asyncio.wait_for(agent.background_wake.wait_for_wake(), timeout=timeout)
    except TimeoutError:
        return None
    _counts["wakes"] += 1
    return WAKE_PROMPT


def counters(agent) -> dict:
    out = dict(_counts)
    try:
        out["task_entries"] = [
            {"handle": e.handle, "status": e.status, "expired": e.expired, "job_id": _job_of_task(e.remote_task_id)}
            for e in agent.aggregator.tasks.entries()
        ]
    except Exception as exc:
        out["task_entries_error"] = repr(exc)
    return out

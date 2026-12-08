"""Count tasks/get while a foreground tasks wait and the background watcher run on one task.

Usage: python tasks_get_loop.py <fast-agent src folder>

The fake server always answers `working` and asks for a 10 s poll interval, so a 3 s wait
should cost about one tasks/get. The watcher starts first, as it does after a detach.
"""

import asyncio
import sys
from datetime import datetime, timezone

sys.path.insert(0, sys.argv[1])

from fast_agent.mcp.tasks_extension import ModernCreateTaskResult, WorkingTaskResult  # noqa: E402
from fast_agent.mcp.tasks_manager import McpTaskManager  # noqa: E402


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Requests:
    def __init__(self) -> None:
        self.gets = 0

    def server_display_name(self, server_name: str) -> str:
        return server_name

    def resolve_server_key(self, server_name: str) -> str:
        return server_name

    def server_identity(self, server_name: str) -> None:
        return None

    async def get_task(self, server_name, task_id, *, interactive=True):
        self.gets += 1
        await asyncio.sleep(0.005)
        return WorkingTaskResult(taskId="t1", status="working", statusMessage="RUNNING", createdAt=now(),
                                 lastUpdatedAt=now(), ttlMs=600_000, pollIntervalMs=10_000)


async def main() -> None:
    requests = Requests()
    manager = McpTaskManager(requests, jitter=lambda: 0.0)
    created = ModernCreateTaskResult(resultType="task", taskId="t1", status="working", statusMessage="RUNNING",
                                     createdAt=now(), lastUpdatedAt=now(), ttlMs=600_000, pollIntervalMs=10_000)
    entry = manager.register_created(server_name="hf", tool_name="hf_jobs", created=created)
    manager.start_background_watcher(entry.handle)
    await asyncio.sleep(0.1)  # the watcher has polled once and is sleeping, as after a detach
    requests.gets = 0
    await manager.wait_for_task(entry.handle, wait_sec=3)
    print(f"tasks/get in a 3 s wait with a 10 s poll interval: {requests.gets}")
    await manager.aclose()


asyncio.run(main())

"""The 16 silent tasks of the house-rules experiment, with its checks and scorer."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("house_rules_tasks", Path(__file__).resolve().parents[1] / "house-rules/tasks.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)
JOBS = {name: job for name, job in _shared.JOBS.items() if job["kind"] == "silent"}
TASKS = {name: task for name, task in _shared.TASKS.items() if name in JOBS}
before, after, verdict, correct = _shared.before, _shared.after, _shared.verdict, _shared.correct

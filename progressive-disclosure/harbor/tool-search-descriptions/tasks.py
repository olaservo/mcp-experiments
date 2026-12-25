"""The 16 silent tasks of the house-rules experiment, as in ../one-mechanism."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("one_mechanism_tasks", Path(__file__).resolve().parents[1] / "one-mechanism/tasks.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)
JOBS, TASKS = _shared.JOBS, _shared.TASKS
before, after, verdict, correct = _shared.before, _shared.after, _shared.verdict, _shared.correct

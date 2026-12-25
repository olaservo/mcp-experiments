"""The tasks whose rule has a downside, for the kit. The code is tasks.py's."""

import importlib.util
import os
from pathlib import Path

os.environ["HOUSE_RULES_SET"] = "downside"
_spec = importlib.util.spec_from_file_location("downside_shared", Path(__file__).resolve().parent / "tasks.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)
TASKS, JOBS, before, after, verdict, correct = _shared.TASKS, _shared.JOBS, _shared.before, _shared.after, _shared.verdict, _shared.correct

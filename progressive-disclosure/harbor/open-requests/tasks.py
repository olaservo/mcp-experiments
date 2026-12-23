"""The requests the kit gives the model. The seeds, planted problems and checks stay in the JSON files beside the repo's
other tasks, which never go in the image. Scoring is done by scripts/open/host.ts on the account's end state."""

import json
import os
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parents[2] / "tasks"
_all = json.loads((TASKS_DIR / "open-requests.json").read_text(encoding="utf-8"))
# The pilot runs the tasks drawn into open-pilot.json. ROUND=full runs all of them.
_pilot = json.loads((TASKS_DIR / "open-pilot.json").read_text(encoding="utf-8"))
_chosen = [t["id"] for t in _all] if os.environ.get("ROUND") == "full" else [*_pilot["open"], *_pilot["named"]]
TASKS = {t["id"]: (t["request"],) for t in _all if t["id"] in _chosen}


def correct(task: str, answer: str) -> bool:
    raise RuntimeError("open-request trials are scored by the host score command, not from the answer")

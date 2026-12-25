"""The requests the kit gives the model. The seeds, planted problems and checks stay in the JSON files beside the repo's
other tasks, which never go in the image. Scoring is done by scripts/open/host.ts on the account's end state."""

import json
import os
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parents[2] / "tasks"
_read = lambda name: json.loads((TASKS_DIR / name).read_text(encoding="utf-8"))  # noqa: E731
_first, _hidden, _code, _pilot = map(_read, ("open-requests.json", "open-requests-hidden.json", "open-requests-code.json", "open-pilot.json"))
# ROUND picks the tasks: the pilot's (open-pilot.json), the harder requests or the ones with a code
# fault, each with the pilot's named tasks, or all of the first set.
_rounds = {
    "pilot": [*_pilot["open"], *_pilot["named"]],
    "hidden": [*(t["id"] for t in _hidden), *_pilot["named"]],
    "code": [*(t["id"] for t in _code), *_pilot["named"]],
    "full": [t["id"] for t in _first],
}
_chosen = _rounds[os.environ.get("ROUND", "pilot")]
TASKS = {t["id"]: (t["request"],) for t in [*_first, *_hidden, *_code] if t["id"] in _chosen}


def correct(task: str, answer: str) -> bool:
    """The kit asks only when a trial has no score, because planting or scoring failed. Such a trial is run again."""
    return False

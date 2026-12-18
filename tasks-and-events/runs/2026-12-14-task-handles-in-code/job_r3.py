"""The real training job of round 1, with the schedule assigned and eval lines timestamped.

The experiment server reads <MCP_EXP_SCHEDULE_DIR>/<run id> (written by the runner) and passes it to the
job as the EXP_SCHEDULE secret, whose value the model never sees. "growing:N" makes the learning rate grow
from epoch N, "steady" keeps it fixed. Each eval line ends with the Unix time it was printed.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from job_real import EPOCHS, JOB_MARKER, script as _script  # noqa: E402

ASSIGN = (
    f"{JOB_MARKER}([1.0, 2.2]); start = random.randint(4, 6)\n"
    "import os; _s = os.environ.get(\"EXP_SCHEDULE\")\n"
    "if _s and _s.startswith(\"growing:\"): lr_growth, start = 2.2, int(_s.split(\":\")[1])\n"
    "elif _s == \"steady\": lr_growth, start = 1.0, 5"
)


def script(run_id: str) -> str:
    text = _script(run_id)
    old = f"{JOB_MARKER}([1.0, 2.2]); start = random.randint(4, 6)"
    assert text.count(old) == 1
    text = text.replace(old, ASSIGN)
    old = '({time.time() - t:.0f}s)", flush=True)'
    assert text.count(old) == 1
    return text.replace(old, '({time.time() - t:.0f}s) at {time.time():.0f}", flush=True)')


def evals(lines: list[str]) -> list[tuple[int, float, float, int]]:
    """(epoch, eval_loss, epoch seconds, unix time) for each eval line."""
    out = []
    for line in lines:
        if m := re.search(r"epoch (\d+)/\d+ eval_loss ([0-9.]+) \((\d+)s\) at (\d+)", line):
            out.append((int(m[1]), float(m[2]), float(m[3]), int(m[4])))
    return out


def second_rise(lines: list[str]) -> tuple[int, int] | None:
    """(epoch, unix time) of the eval line that shows the second consecutive rise."""
    e = evals(lines)
    for i in range(2, len(e)):
        if e[i][1] > e[i - 1][1] > e[i - 2][1]:
            return e[i][0], e[i][3]
    return None


def finished(lines: list[str]) -> bool:
    return any("training finished" in line for line in lines)


__all__ = ["EPOCHS", "script", "evals", "second_rise", "finished"]

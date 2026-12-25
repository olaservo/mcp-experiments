"""Runs every version of one task, then of the next, and starts no task once the spend passes the stop.

python pilot.py <out folder> --stop <dollars> [--tasks a,b] [--samples 1]
HF_TOKEN and BLOOD_DIR in the environment. A task whose folder exists is skipped. A task in progress is not stopped.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from tasks import TASKS

here = Path(__file__).resolve().parent
NEW, CACHED, OUT = 0.098, 0.0029, 0.294  # the provider's prices, dollars per million tokens
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--stop", type=float, required=True)
parser.add_argument("--tasks", type=lambda s: s.split(","), default=list(TASKS))
parser.add_argument("--samples", default="1")
args = parser.parse_args()


def spent() -> float:
    """Of every trial that wrote its row. A trial that was cut off is counted at the most one has cost."""
    costs, cut = [], 0
    for folder in args.out.glob("*/job/*/agent"):
        if (row := folder / "row.json").exists():
            r = json.loads(row.read_text(encoding="utf-8"))
            cached = ((r.get("usage") or {}).get("prompt") or {}).get("cache_read") or 0
            costs.append((((r.get("input_tokens") or 0) - cached) * NEW + cached * CACHED + (r.get("output_tokens") or 0) * OUT) / 1e6)
        else:
            cut += 1
    return sum(costs) + cut * max(costs, default=0)


failed = 0
for task in args.tasks:
    out = args.out / task
    if (out / "job").exists():
        print("have", task, flush=True)
        continue
    if (now := spent()) >= args.stop:
        sys.exit(f"stopped before {task}: ${now:.2f} of ${args.stop:.2f}")
    command = ["uv", "run", "-q", str(here.parents[2] / "kit/run.py"), "trials", str(here / "experiment.toml"), str(out), "--tasks", task, "--samples", args.samples]
    done = subprocess.run(command, capture_output=True, text=True)
    print(f"{task}: exit {done.returncode}, {done.stdout.strip().splitlines()[-1:]} ${spent():.2f} so far", flush=True)
    failed = failed + 1 if done.returncode else 0
    if done.returncode:
        print(done.stderr[-600:], flush=True)
    if failed == 2:
        sys.exit("two tasks in a row failed")

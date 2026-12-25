"""Runs a round, one task at a time with every version. It starts no task once the spend passes the stop.

  python harbor/house-rules/round.py <out folder> --stop <dollars> [--samples 1] [--experiment experiment.toml] [--versions <versions>] [--tasks <ids>]

HF_TOKEN in the environment. Each task is a folder, and one that exists is skipped. Move the folder of a task that failed away to
repeat it. A task in progress is not stopped, so the last one can pass the stop. The rows are copied to <out>/rows.
"""
import argparse, json, shutil, subprocess, sys, tomllib
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))

PRICE = (0.098, 0.0029, 0.294)  # dollars per million uncached input, cached input and output tokens of the model in experiment.toml
# Four that need one procedure, two that need two, one enforced and one with no rule.
PILOT = ["buyer-history", "restore-audit", "order-number", "catalog-correction", "customer-directory", "item-search", "remove-failed-build-enforced", "shipment"]
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--stop", type=float, required=True)
parser.add_argument("--samples", default="1")
parser.add_argument("--tasks", type=lambda s: s.split(","), default=PILOT)
parser.add_argument("--experiment", default="experiment.toml")
parser.add_argument("--versions")
args = parser.parse_args()
conf = tomllib.loads((here / args.experiment).read_text(encoding="utf-8"))
args.versions = args.versions or ",".join(conf["versions"])
if args.tasks == ["all"]:
    sys.path.insert(0, str((here / args.experiment).resolve().parent))
    args.tasks = list(__import__(Path(conf["tasks"]).stem).TASKS)


def spent() -> float:
    """Of every trial that wrote its row, finished tasks or not. A trial that was cut off is counted at the most a trial had."""
    costs, cut = [], 0
    for folder in args.out.glob("*/job/*/agent"):
        if (row := folder / "row.json").exists():
            r = json.loads(row.read_text(encoding="utf-8"))
            cached = ((r.get("usage") or {}).get("prompt") or {}).get("cache_read") or 0
            costs.append((((r.get("input_tokens") or 0) - cached) * PRICE[0] + cached * PRICE[1] + (r.get("output_tokens") or 0) * PRICE[2]) / 1e6)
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
    done = subprocess.run(["uv", "run", "-q", str(here.parents[2] / "kit/run.py"), "trials", str(here / args.experiment), str(out),
                           "--tasks", task, "--versions", args.versions, "--samples", args.samples], capture_output=True, text=True)
    (args.out / "rows").mkdir(parents=True, exist_ok=True)
    for file in (out / "rows").glob("*"):
        shutil.copy(file, args.out / "rows" / file.name)
    print(f"{task}: exit {done.returncode}, {done.stdout.strip().splitlines()[-1:]} ${spent():.3f} so far", flush=True)
    failed = failed + 1 if done.returncode else 0
    if failed:
        print(done.stderr[-800:], flush=True)
    if failed == 2:
        sys.exit("two tasks in a row failed")

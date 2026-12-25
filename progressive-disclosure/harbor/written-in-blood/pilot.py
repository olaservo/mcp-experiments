"""Runs trials in batches of one model and one task, and starts no batch once the spend passes the stop.

python pilot.py <out folder> --stop <dollars> --models deepseek --tasks trie,... [--versions ...] [--samples 1]
HF_TOKEN and BLOOD_DIR in the environment. Each batch is a folder that analyze.py can read, and one that exists is skipped.
A batch in progress is not stopped, so the last one can pass the stop.
"""
import argparse, json, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
PRICE = {"deepseek": (0.05, 0.30), "glm": (1.2, 4.0)}  # dollars per million input and output tokens
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--stop", type=float, required=True)
parser.add_argument("--models", required=True)
parser.add_argument("--tasks", required=True)
parser.add_argument("--versions")
parser.add_argument("--samples", default="1")
args = parser.parse_args()

def spent():
    """Of every trial that wrote its row, finished batches or not. A trial that was cut off is counted at the most its model had."""
    total = 0.0
    for model, (i, o) in PRICE.items():
        costs, cut = [], 0
        for folder in args.out.glob(f"{model}-*/job/*/agent"):
            row = folder / "row.json"
            if row.exists():
                r = json.loads(row.read_text(encoding="utf-8")); costs.append(((r.get("input_tokens") or 0) * i + (r.get("output_tokens") or 0) * o) / 1e6)
            else: cut += 1
        total += sum(costs) + cut * max(costs, default=0)
    return total

for model in args.models.split(","):
    for task in args.tasks.split(","):
        out = args.out / f"{model}-{task}"
        if (out / "job").exists(): print("have", out.name); continue
        if (now := spent()) >= args.stop: sys.exit(f"stopped before {out.name}: ${now:.2f} of ${args.stop:.2f}")
        command = ["uv", "run", "-q", str(here.parents[2] / "kit/run.py"), "trials", str(here / "experiment.toml"), str(out), "--models", model, "--tasks", task, "--samples", args.samples]
        if args.versions: command += ["--versions", args.versions]
        done = subprocess.run(command, capture_output=True, text=True)
        print(f"{out.name}: exit {done.returncode}, {done.stdout.strip().splitlines()[-1:]} ${spent():.2f} so far", flush=True)
        if done.returncode: sys.exit(done.stderr[-800:])

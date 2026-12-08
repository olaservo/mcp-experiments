"""Per arm, task and model: outcomes, lateness, tokens and stream choices. python aggregate.py [RUNS_DIR ...]"""
import glob
import json
import sys
from collections import Counter, defaultdict
from statistics import mean

ORDER = {"logs": 0, "metrics": 1, "choice": 2, "ptc_task": 3, "ptc_plain": 4}
MODELS = {"deepseek": 0, "minimax": 1, "qwen": 2}


def load(dirs):
    return [json.load(open(f, encoding="utf-8")) for d in dirs for f in sorted(glob.glob(f"{d}/*/summary.json"))]


def subscribed(s):
    return ",".join(sorted({c.get("stream", "?") for c in s.get("tasks_calls", []) if c.get("action") == "subscribe"})) or "-"


dirs = sys.argv[1:] or ["runs"]
runs = load(dirs)
groups = defaultdict(list)
for s in runs:
    groups[(s["task"], s["arm"], s["label"].split("-", 1)[0])].append(s)
print("task     arm        model     n ok div late(epochs)     after_end(s)        tokens  calls  waits  polls  subscribed")
for (task, arm, model), ss in sorted(groups.items(), key=lambda kv: (kv[0][0], ORDER[kv[0][1]], MODELS[kv[0][2]])):
    div = [s for s in ss if s["scenario"] == "diverge"]
    late = [s["epochs_run"] - s["diverged_at_epoch"] for s in div] if task == "diverge" else []
    after = [s["seconds_to_answer"] - s["job_finished_seconds"] for s in ss
             if s["seconds_to_answer"] is not None and s["job_finished_seconds"] is not None and (task == "result" or s["scenario"] == "ok")]
    subs = Counter(subscribed(s) for s in ss)
    print(task.ljust(8), arm.ljust(10), model.ljust(9), len(ss), sum(s["answered_correctly"] for s in ss), len(div),
          str(late).ljust(17), str(after).ljust(19),
          str(round(mean(s["total_tokens"] or 0 for s in ss))).rjust(7), str(round(mean(s["model_calls"] for s in ss), 1)).rjust(5),
          str(round(mean(s["tool_calls"].get("tasks:wait", 0) for s in ss), 1)).rjust(6),
          str(round(mean(s["counters"].get("events/poll", 0) for s in ss))).rjust(6),
          " ".join(f"{k}x{v}" for k, v in subs.items()) if arm == "choice" else "")

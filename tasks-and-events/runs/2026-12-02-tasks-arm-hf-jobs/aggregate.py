"""Per-arm, per-model means over runs/*/summary.json: python aggregate.py"""
import glob, json
from collections import defaultdict
from statistics import mean


def load(pattern):
    return [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(pattern))]


runs = load("runs/*/summary.json")
groups = defaultdict(list)
for s in runs:
    groups[(s["arm"] + ("/real" if s.get("job_kind") == "real" else ""), s["label"].split("-", 1)[0])].append(s)
print("arm                  model     n ok div late(epochs, diverging runs)  tokens  calls  turns  hub_logs  tasks/get  events/poll")
ORDER = {"deepseek": 0, "glm": 1, "minimax": 2, "qwen": 3}
for (arm, model), ss in sorted(groups.items(), key=lambda kv: (kv[0][0], ORDER[kv[0][1]])):
    div = [s for s in ss if s["scenario"] == "diverge"]
    late = [s["epochs_run"] - s["diverged_at_epoch"] for s in div]
    print(arm.ljust(20), model.ljust(9), len(ss), sum(s["answered_correctly"] for s in ss), len(div), str(late).ljust(28),
          str(round(mean(s["total_tokens"] for s in ss))).rjust(7), str(round(mean(s["model_calls"] for s in ss), 1)).rjust(5),
          str(round(mean(s["turns"] for s in ss), 1)).rjust(5),
          str(round(mean(s["tool_calls"].get("hf_jobs:logs", 0) for s in ss), 1)).rjust(8),
          str(round(mean(s["counters"].get("tasks/get (background)", 0) for s in ss))).rjust(9),
          str(round(mean(s["counters"].get("events/poll", 0) for s in ss))).rjust(11))

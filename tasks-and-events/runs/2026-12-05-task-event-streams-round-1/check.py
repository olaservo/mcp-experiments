"""Recompute the round 1 card figures from rescore.json and runs/*/summary.json. Calls no model or API.

Usage: python check.py
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).parent
ARMS = ["logs", "metrics", "choice", "ptc_task", "ptc_plain"]
scores = {r["label"]: r for r in json.loads((HERE / "rescore.json").read_text(encoding="utf-8"))}
runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "runs").glob("*/summary.json"))]
print("runs:", len(runs), "scored:", len(scores))


def outcome(s):
    return scores[s["label"]]["outcome"]


print("\nDiverge task, runs where a job diverged: n, on_time, never_cancelled, cut_by_runner, other")
for arm in ARMS:
    out = [outcome(s) for s in runs if s["arm"] == arm and s["task"] == "diverge" and outcome(s) not in {"ok", "false_cancel"}]
    print(f"  {arm:10} {len(out)} {out.count('on_time')} {out.count('never_cancelled')} {sum(o.startswith('cut_by_runner') for o in out)}",
          [o for o in out if o not in {"on_time", "never_cancelled"} and not o.startswith("cut_by_runner")])

print("\nDiverge task, runs where no job diverged:")
for arm in ARMS:
    print(f"  {arm:10}", dict(Counter(outcome(s) for s in runs if s["arm"] == arm and s["task"] == "diverge" and outcome(s) in {"ok", "false_cancel"})))

print("\nResult task outcomes:")
for arm in ARMS:
    print(f"  {arm:10}", dict(Counter(outcome(s) for s in runs if s["arm"] == arm and s["task"] == "result")))

print("\nMedian total tokens per run (k):")
for task in ["diverge", "result"]:
    print(f"  {task:8}", {arm: round(median(s["total_tokens"] or 0 for s in runs if s["arm"] == arm and s["task"] == task) / 1000) for arm in ARMS})

print("\nChoice arm, streams subscribed:")
for task in ["result", "diverge"]:
    subs = defaultdict(list)
    for s in runs:
        if s["arm"] == "choice" and s["task"] == task:
            got = ",".join(sorted({c.get("stream", "?") for c in s.get("tasks_calls", []) if c.get("action") == "subscribe"})) or "none"
            subs[s["label"].split("-")[0]].append(got)
    print(f"  {task:8}", dict(subs))

calls = [s["model_calls"] for s in runs if s["arm"] == "ptc_task"]
print("\nptc_task model calls per run: min", min(calls), "max", max(calls))
prompt = sum((s["usage"]["prompt"]["total"] or 0) for s in runs)
cached = sum((s["usage"]["prompt"]["cache_read"] or 0) for s in runs)
print(f"cache reads, share of prompt tokens over all runs: {cached / prompt:.0%}")
print("runs with more than one training job:", dict(Counter(s["arm"] for s in runs if s["training_jobs"] > 1)))
print("verdicts changed from answered_correctly:",
      [s["label"] for s in runs if (outcome(s) in {"correct", "on_time", "ok"}) != s["answered_correctly"]])

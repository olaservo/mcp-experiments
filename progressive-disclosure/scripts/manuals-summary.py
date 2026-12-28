"""Summarize counted pilot trials without access to the private histories."""
from collections import defaultdict
import json
from pathlib import Path


def report(name, score):
    rows = Path("results") / name / "pilot.jsonl"
    grouped = defaultdict(dict)
    for r in map(json.loads, rows.read_text(encoding="utf-8").splitlines()):
        if not r.get("counted", True):
            continue
        group = grouped[r.get("model", "DeepSeek V4.1 Flash"), r["version"]]
        if r["task"] in group or not isinstance(r[score], bool):
            raise ValueError("Expected one scored trial per task and version")
        group[r["task"]] = r[score]
    for (model, arm), trials in sorted(grouped.items()):
        print(name, model, arm, sum(trials.values()), "of", len(trials))


if __name__ == "__main__":
    report("written-in-blood", "passed")
    report("server-or-source", "correct")

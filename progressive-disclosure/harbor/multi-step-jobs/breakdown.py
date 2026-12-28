"""Descriptive breakdown of the December 25 round, added after seeing results."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
data = HERE.parents[1] / "results/multi-step-jobs/2026-12-25-round.jsonl"
rows = list(map(json.loads, data.read_text(encoding="utf-8").splitlines()))
kinds = {job["id"]: kind for kind in ("single", "cross")
         for job in json.loads((HERE / f"written-{kind}.json").read_text(encoding="utf-8"))["tasks"]}
# Load the published manual audit by job. notLoaded counts calls to unloaded tools.
# It cannot tell us if a needed tool was never found.
card = HERE.parents[1] / "docs/experiments/2026-12-25-multi-step-jobs.md"
review = card.read_text(encoding="utf-8").split("| A tool the job needed was never loaded |", 1)[1]
header, _, *lines = review.split("\n\n", 1)[0].splitlines()
arms = [a.strip(" `") for a in header.strip(" |").split("|")]
failures = {arm: Counter() for arm in arms}
for line in lines:
    label, *counts = line.strip("|").split("|")
    for arm, count in zip(arms, counts, strict=True):
        if label.strip() == "All":
            if sum(failures[arm].values()) != int(count):
                raise ValueError("Review counts do not add up")
        elif int(count):
            failures[arm][label.split(":")[0].strip()] += int(count)
jobs = {r["task"] for r in rows}
if len(jobs) != 22 or len({(r["task"], r["version"], r["sample"]) for r in rows}) != len(rows):
    raise ValueError("Unexpected task set or duplicate trial")
if Counter((r["task"], r["version"]) for r in rows) != Counter({(j, v): 5 for j in jobs for v in failures}):
    raise ValueError("Incomplete round")
for arm, missing in failures.items():
    failed = Counter(r["task"] for r in rows if not r["done"] and r["version"] == arm)
    if Counter(missing) - failed:
        raise ValueError("Review count exceeds failures")
    for kind in ("all", "single", "cross"):
        subset = [r for r in rows if r["version"] == arm and kind in ("all", kinds[r["task"]])]
        passed = sum(r["done"] for r in subset)
        misses = sum(n for j, n in missing.items() if kind in ("all", kinds[j]))
        print(arm, kind, f"{passed}/{len(subset)}", "missing", misses, "other failures", len(subset)-passed-misses,
              "mean discovery actions, tool calls, model requests, input tokens:",
              *(round(mean(fn(t) for t in subset), 2) for fn in
                (lambda t: len(t["finds"]), lambda t: len(t["called"]), lambda t: t["requests"], lambda t: t["inputTokens"])),
              "median seconds", round(median(t["ms"] for t in subset)/1000, 1))

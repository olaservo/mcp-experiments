"""Check aggregate records offline. Optional private inputs are read only."""
import argparse
import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parents[1]
real = here / "results/real"


def trials(file):
    return list(map(json.loads, file.read_text(encoding="utf-8").splitlines()[1:]))


def check(pilots, report):
    with (real / "2026-12-05-pilot-batches.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    counts = {r["batch"]: (int(r["attempts"]), int(r["passes"])) for r in rows}
    if len(rows) != len(counts) or any(n < p or p < 0 for n, p in counts.values()):
        raise ValueError("Invalid pilot batches")
    totals = tuple(map(sum, zip(*counts.values())))
    if totals != (56, 53) or len(rows) != 11:
        raise ValueError("Pilot card totals differ")
    print(len(rows), "batches,", totals[0], "attempts,", totals[1], "passes")
    if pilots:
        observed = {}
        for file in pilots.glob("2026-12-05-pilot*.jsonl"):
            batch = trials(file)
            observed[file.stem.removeprefix("2026-12-05-")] = len(batch), sum(t["pass"] for t in batch)
        if counts != observed:
            raise ValueError("Pilot batch counts differ from the source")
        print("Pilot aggregates match private records")
    for file in sorted(real.glob("2026-12-06-full-*.jsonl")):
        batch = trials(file)
        legacy = sum(any(t["tool"].startswith("workers_legacy_") for t in r["tools"]) for r in batch)
        print(file.stem, sum(t["pass"] for t in batch), "of", len(batch), "passed,", legacy, "used legacy tools")
    card = (here / "docs/experiments/2026-12-05-groups-as-files.md").read_text(encoding="utf-8")
    warm, zero = [[int(v) for v in line.split("|")[2:5]] for line in card.splitlines()
                  if line.startswith(("| Search Handbook,", "| Same search with"))]
    delta = [a-b for a, b in zip(zero, warm)]
    if delta != [141, 435, 0] or warm != [0, 0, 124]:
        raise ValueError("Unexpected change in method counts")
    print("Extra group lists, group fetches and reads:", delta)
    if report:
        lines = report.read_text(encoding="utf-8").splitlines()
        observations = [
            ("Generic mount", "ls /res/demo/", "['readme.md']"),
            ("Shared group:", "same text: True"),
            ("Cycles left out", "support/escalation/support"),
            ("Foreword.md", "same text as", "True"),
            ("over the whole shelf", "405 paths in 1.1 s", "groups/get 60"),
            ("warm cache", "22 files in 2.3 s", "resources/read 124"),
            ("Results with no", "60 s: 63"),
            ("always re-fetch", "11.7 s", "groups/get 435, groups/list 141, resources/read 124"),
        ]
        for pieces in observations:
            if sum(all(p in line for p in pieces) for line in lines) != 1:
                raise ValueError(f"Missing or ambiguous observation: {pieces}")
        print("Mount observations match private report")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilots", type=Path, help="Original results directory")
    parser.add_argument("--report", type=Path, help="Original Groups mount report")
    args = parser.parse_args()
    check(args.pilots, args.report)

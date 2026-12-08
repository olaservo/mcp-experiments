"""Round 2 figures that aggregate_r2.py does not print: follow-ups (smoke runs included), event items
received and steady outcomes. Reads runs/*/summary.json. Calls no model or API.

Usage: python check.py
"""

import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "runs").glob("*/summary.json"))]
main = [s for s in runs if not s["label"].startswith("smoke")]
print("runs:", len(main), "plus smoke runs:", len(runs) - len(main))
print("follow-up asked, smoke included:", sum(s["follow_up_asked"] for s in runs), "of", len(runs))
print("steady outcomes:", dict(Counter(s["outcome"] for s in main if s["schedule"] == "steady")))
print("growing outcomes:", dict(Counter(s["outcome"] for s in main if s["schedule"] == "growing")))
for arm in ["metrics_ref", "ptc_block", "ptc_block_hint", "ptc_detach", "ptc_optout"]:
    items = sorted(s["counters"].get("event items: event", 0) for s in main if s["arm"] == arm)
    print(f"event items per run, {arm:15}", items)
print("commits:", dict(Counter((s["client_commit"], s["server_commit"]) for s in runs)))
print("runs with more than one job:", [s["label"] for s in main if s["training_jobs"] > 1 or len(s["jobs"]) > s["training_jobs"]])

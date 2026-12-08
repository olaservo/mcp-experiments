"""Means per scenario, model and client over runs/*/summary.json."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

rows = defaultdict(list)
for p in sorted(Path(__file__).parent.glob("runs/*/summary.json")):
    s = json.loads(p.read_text(encoding="utf-8"))
    rows[(s["scenario"], s["model_key"], s["client"])].append(s)

ORDER = {"base": 0, "narrow": 1, "general": 2}
print(f"{'scenario':10} {'model':8} {'client':8} n ok  tokens   calls turns waits early  train_lat         validate_lat      cost")
for key in sorted(rows, key=lambda k: (k[0], k[1], ORDER[k[2]])):
    runs = rows[key]
    lat = lambda kind: [r["latency_seconds"].get(kind) for r in runs]
    print(
        f"{key[0]:10} {key[1]:8} {key[2]:8} {len(runs)} {sum(r['answered_correctly'] for r in runs)} "
        f"{round(mean(r['total_tokens'] for r in runs)):8,} {mean(r['model_calls'] for r in runs):5.1f} "
        f"{mean(r['turns'] for r in runs):5.1f} {mean(r['tasks_wait']['calls'] for r in runs):5.1f} "
        f"{mean(r['tasks_wait']['ended_early'] for r in runs):5.1f}  {str(lat('train')):17} "
        f"{str(lat('validate')) if key[0] == 'two_tasks' else '':17} ${sum(r.get('cost_usd') or 0 for r in runs):.3f}"
    )

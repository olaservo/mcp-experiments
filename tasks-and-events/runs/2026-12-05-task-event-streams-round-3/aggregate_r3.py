"""Round 3 table, after labels_r3.py has written labels.json for each run.

Usage: python aggregate_r3.py [RUNS_DIR]

Per arm and model: growing outcomes, client-side cancel latency, steady outcomes, strategy label counts on
growing runs, and median tokens over growing runs, counted before any follow-up turn.
"""

import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ARMS = ["metrics_ref", "ptc_block", "ptc_block_hint", "ptc_detach", "ptc_optout", "ptc_optout_shape", "ptc_optout_events"]
LABELS = ["concurrent_monitor", "shape_error", "subscribed", "woken", "used_run_label", "spanning_cell", "cancelled_in_cell"]
d = sys.argv[1] if len(sys.argv) > 1 else "runs"
runs = []
for f in sorted(glob.glob(f"{d}/*/summary.json")):
    s = json.load(open(f, encoding="utf-8"))
    if s["label"].startswith("smoke"):
        continue
    lab = Path(f).parent / "labels.json"
    s["labels"] = json.load(open(lab, encoding="utf-8")) if lab.exists() else {}
    rs = Path(f).parent / "rescore.json"
    if rs.exists():
        s["outcome"] = json.load(open(rs, encoding="utf-8"))["outcome"]
    runs.append(s)
groups = defaultdict(list)
for s in runs:
    groups[(s["arm"], s["model"].split("/")[1].split("-")[0])].append(s)


def tok(s, key):
    u = s.get("usage_before_follow_up") or s["usage"] or {}
    p = u.get("prompt") or {}
    total, cached = p.get("total") or 0, p.get("cache_read") or 0
    return {"uncached": max(0, total - cached), "cached": cached, "out": (u.get("completion") or {}).get("total") or 0}[key]


for arm in ARMS:
    for (a, model), ss in sorted(groups.items()):
        if a != arm:
            continue
        g = [s for s in ss if s["schedule"] == "growing"]
        st = [s for s in ss if s["schedule"] == "steady"]
        lat = sorted(x for s in g if (x := s["labels"].get("cancel_latency_client")) is not None)
        print(f"{arm} / {model}: {len(g)} growing, {len(st)} steady")
        print("  growing:", dict(Counter(s["outcome"] for s in g)), " client latency s:", lat)
        if st:
            print("  steady: ", dict(Counter(s["outcome"] for s in st)))
        print("  labels (growing):", {k: sum(1 for s in g if s["labels"].get(k)) for k in LABELS})
        if g:
            print("  median tokens (growing, before follow-up): uncached %dk, cached %dk, out %dk" % tuple(
                round(median(tok(s, k) for s in g) / 1000) for k in ("uncached", "cached", "out")))
print("cut by deadline:", [s["label"] for s in runs if s["cut_by_deadline"]])
print("follow-up asked:", [s["label"] for s in runs if s["follow_up_asked"]])
print("start epochs (growing):", dict(Counter(s.get("start_epoch") for s in runs if s["schedule"] == "growing")))

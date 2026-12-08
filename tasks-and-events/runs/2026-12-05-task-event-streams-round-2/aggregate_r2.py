"""Round 2 table: outcome counts, cancel latency, restarts, code errors and tokens per arm and model.

Usage: python aggregate_r2.py [RUNS_DIR]
"""

import glob
import json
import sys
from collections import Counter, defaultdict
from statistics import median

ARMS = ["metrics_ref", "ptc_block", "ptc_block_hint", "ptc_detach", "ptc_optout"]
d = sys.argv[1] if len(sys.argv) > 1 else "runs"
runs = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(f"{d}/*/summary.json"))]
runs = [s for s in runs if not s["label"].startswith("smoke")]
groups = defaultdict(list)
for s in runs:
    groups[(s["arm"], s["model"].split("/")[1].split("-")[0])].append(s)


def latency(s):
    first = next((j for j in s["jobs"] if j["second_rise_epoch"] is not None), None)
    return first["cancel_latency_s"] if first else None


def tok(s, key):
    u = s["usage"] or {}
    p = u.get("prompt") or {}
    return {"uncached": p.get("uncached") or max(0, (p.get("total") or 0) - (p.get("cache_read") or 0)), "cached": p.get("cache_read") or 0, "out": (u.get("completion") or {}).get("total") or 0}[key]


print("arm             model     n  growing outcomes                         latency_s          steady            restarts errs  med_uncached med_cached med_out")
for arm in ARMS:
    for (a, model), ss in sorted(groups.items()):
        if a != arm:
            continue
        g = [s for s in ss if s["schedule"] == "growing"]
        st = [s for s in ss if s["schedule"] == "steady"]
        lat = sorted(x for s in g if (x := latency(s)) is not None)
        print(arm.ljust(15), model.ljust(9), str(len(ss)).rjust(2), " ",
              str(dict(Counter(s["outcome"] for s in g))).ljust(42),
              str(lat).ljust(18),
              str(dict(Counter(s["outcome"] for s in st))).ljust(18),
              str(sum(1 for s in ss if s["training_jobs"] > 1 or len(s["jobs"]) > s["training_jobs"])).rjust(4),
              str(sum(s["error_results"] for s in ss)).rjust(5),
              str(round(median(tok(s, "uncached") for s in ss) / 1000)).rjust(10) + "k",
              str(round(median(tok(s, "cached") for s in ss) / 1000)).rjust(9) + "k",
              str(round(median(tok(s, "out") for s in ss) / 1000)).rjust(6) + "k")
print("cut by deadline:", [s["label"] for s in runs if s["cut_by_deadline"]])
print("follow-up asked:", [s["label"] for s in runs if s["follow_up_asked"]])

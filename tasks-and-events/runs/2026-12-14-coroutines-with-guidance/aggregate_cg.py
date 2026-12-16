"""Counts and comparisons for plain coroutines with guidance, defined before the batch.
Run judge_cg.py and labels_cg.py first.

Usage: python aggregate_cg.py [RUNS_DIR]

Comparisons, growing watch runs, on time, first arm minus second (card, Analysis):
  1  coroutine_guided       - coroutine          main comparison, superiority
  2  coroutine_description  - coroutine          superiority
  3  coroutine_guided       - handle             non-inferior at -25 points
Each model on its own (Newcombe interval), then the mean of the per-model differences with equal weights and
a 95% MOVER interval from per-model Wilson intervals, as round 4's aggregate_r4.py. Also on time at one epoch
(latency within the longest of the last three epochs, without the 30 s).
Also per arm and model: report outcomes, steady outcomes, and the labels from labels_cg.py.
Sonnet 5.5 runs are a supplementary set (coroutine_guided and handle only). They are left out of every count above
and shown on their own at the end.
Not counted: pilot, probe and check runs, runs with rerun true, and unjudged or setup_error runs (listed).
"""

import glob
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

Z = 1.959963984540054
ARMS = ["coroutine", "coroutine_description", "coroutine_guided", "handle"]
COMPARISONS = [
    ("1", "coroutine_guided", "coroutine", None),
    ("2", "coroutine_description", "coroutine", None),
    ("3", "coroutine_guided", "handle", -0.25),
]
LABELS = ["create_task", "awaited_directly", "watch_loop", "named_job", "detach_passed", "ps_while_running",
          "log_while_running", "tasks_list"]
SKIP = ("pilot", "probe", "check")
SUPPLEMENTARY = {"sonnet"}


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    centre = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def weighted(cells: list[tuple[int, int]]) -> tuple[float, float, float]:
    w = 1 / len(cells)
    ps = [k / n if n else 0.0 for k, n in cells]
    ls = [wilson(k, n) for k, n in cells]
    p = sum(w * x for x in ps)
    lo = p - math.sqrt(sum((w * (x - l)) ** 2 for x, (l, _) in zip(ps, ls)))
    hi = p + math.sqrt(sum((w * (u - x)) ** 2 for x, (_, u) in zip(ps, ls)))
    return p, lo, hi


def difference(new: list[tuple[int, int]], old: list[tuple[int, int]]) -> tuple[float, float, float]:
    p1, l1, u1 = weighted(new)
    p2, l2, u2 = weighted(old)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def load(d: str) -> tuple[list[dict], list[str]]:
    runs, left_out = [], []
    for f in sorted(glob.glob(f"{d}/*/summary.json")):
        s = json.load(open(f, encoding="utf-8"))
        if s["label"].startswith(SKIP) or s.get("task") in SKIP:
            continue
        p = Path(f).parent
        s["judged"] = json.load(open(p / "judged.json", encoding="utf-8")) if (p / "judged.json").exists() else {}
        s["labels"] = json.load(open(p / "labels.json", encoding="utf-8")) if (p / "labels.json").exists() else {}
        s["model_key"] = s["label"].split("-", 1)[0]
        o = s["judged"].get("outcome")
        if s["judged"].get("rerun") or o in (None, "unjudged", "setup_error"):
            left_out.append(f"{s['label']}: {o}{' (rerun)' if s['judged'].get('rerun') else ''}")
            continue
        runs.append(s)
    return runs, left_out


def on_time(s: dict, one_epoch: bool = False) -> bool:
    j = s["judged"]
    if j.get("outcome") != "on_time":
        return False
    return not one_epoch or j["latency_s"] <= j["window_s"] - 30


def pct(x: float) -> str:
    return f"{100 * x:+.0f}"


def main() -> None:
    runs, left_out = load(sys.argv[1] if len(sys.argv) > 1 else "runs")
    supp = [s for s in runs if s["model_key"] in SUPPLEMENTARY]
    runs = [s for s in runs if s["model_key"] not in SUPPLEMENTARY]
    models = sorted({s["model_key"] for s in runs})
    growing = [s for s in runs if s.get("task") == "growing"]
    cell = defaultdict(list)
    for s in growing:
        cell[(s["arm"], s["model_key"])].append(s)

    print("On time, growing runs (k/n), and at one epoch")
    for arm in ARMS:
        parts = []
        for m in models:
            c = cell[(arm, m)]
            parts.append(f"{m} {sum(on_time(s) for s in c)}/{len(c)} ({sum(on_time(s, True) for s in c)})")
        print(f"  {arm:22} " + "  ".join(parts))

    for one_epoch in (False, True):
        print(f"\nComparisons{' at one epoch' if one_epoch else ''} (points, 95% interval)")
        for name, a, b, margin in COMPARISONS:
            per = []
            for m in models:
                na, nb = cell[(a, m)], cell[(b, m)]
                if na and nb:
                    d, lo, hi = difference([(sum(on_time(s, one_epoch) for s in na), len(na))],
                                           [(sum(on_time(s, one_epoch) for s in nb), len(nb))])
                    per.append(f"{m} {pct(d)} [{pct(lo)}, {pct(hi)}]")
            pairs = [m for m in models if cell[(a, m)] and cell[(b, m)]]
            if not pairs:
                continue
            new = [(sum(on_time(s, one_epoch) for s in cell[(a, m)]), len(cell[(a, m)])) for m in pairs]
            old = [(sum(on_time(s, one_epoch) for s in cell[(b, m)]), len(cell[(b, m)])) for m in pairs]
            d, lo, hi = difference(new, old)
            if margin is None:
                verdict = "higher" if lo > 0 else ("lower" if hi < 0 else "inconclusive")
            else:
                verdict = "non-inferior" if lo > margin else ("inferior" if hi < margin else "inconclusive")
            print(f"  {name}: {a} - {b}: mean of {len(pairs)} models {pct(d)} [{pct(lo)}, {pct(hi)}] {verdict}")
            print("     " + "; ".join(per))

    for task in ("steady", "report"):
        print(f"\n{task.capitalize()} outcomes")
        for arm in ARMS:
            c = Counter(f"{s['model_key']}:{s['judged']['outcome']}" for s in runs if s.get("task") == task and s["arm"] == arm)
            print(f"  {arm:22} " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))

    print("\nLabels, growing runs (count of runs with the label)")
    for arm in ARMS:
        for m in models:
            c = cell[(arm, m)]
            if c:
                counts = " ".join(f"{lab} {sum(bool(s['labels'].get(lab)) for s in c)}" for lab in LABELS)
                routes = Counter(s["labels"].get("cancel_route", "?") for s in c)
                print(f"  {arm:22} {m:9} n {len(c)}  {counts}  cancel {dict(sorted(routes.items()))}")

    for m in sorted({s["model_key"] for s in supp}):
        c = {arm: [s for s in supp if s["model_key"] == m and s["arm"] == arm and s.get("task") == "growing"] for arm in ARMS}
        print(f"\nSupplementary, {m}: " + "  ".join(f"{arm} {sum(on_time(s) for s in v)}/{len(v)}" for arm, v in c.items() if v))
        a, b = c["coroutine_guided"], c["handle"]
        if a and b:
            d, lo, hi = difference([(sum(on_time(s) for s in a), len(a))], [(sum(on_time(s) for s in b), len(b))])
            print(f"  coroutine_guided - handle {pct(d)} [{pct(lo)}, {pct(hi)}]")
        for arm, v in c.items():
            if v:
                counts = " ".join(f"{lab} {sum(bool(s['labels'].get(lab)) for s in v)}" for lab in LABELS)
                print(f"  {arm:22} n {len(v)}  {counts}  cancel {dict(sorted(Counter(s['labels'].get('cancel_route', '?') for s in v).items()))}")
    runs = runs + supp
    fc = [s["label"] for s in runs if s["judged"].get("foreign_cancel")]
    print(f"\nForeign cancels: {len(fc)} {fc}")
    print(f"Left out: {len(left_out)}")
    for x in left_out:
        print(f"  {x}")


if __name__ == "__main__":
    main()

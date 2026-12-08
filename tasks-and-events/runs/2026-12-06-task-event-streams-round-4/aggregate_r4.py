"""Round 4 analysis, defined before the batch. Run judge_r4.py and labels_r4.py first.

Usage: python aggregate_r4.py [RUNS_DIR]

Confirmatory comparisons (growing runs, new arm minus old):
  C1   ptc_detach_now      - ptc_detach            on_time         non-inferior at -25 points
  C2   ptc_detach_now_note - ptc_detach_now        on_time         non-inferior at -25 points
  C2b  ptc_detach_now_note - ptc_detach_now        detach_passed   drop of 30 points or more
  C3   metrics_ref_note    - metrics_ref           on_time         non-inferior at -30 points
Pooled estimate: the mean of the per-model differences (equal weights, equal allocation). Interval: a 95%
MOVER interval built from per-model Wilson intervals (Newcombe's hybrid score method, extended to a weighted sum
of strata). Per-model Newcombe intervals alongside. Fisher two-sided p for C2b on pooled counts.
Unjudged runs are left out of the counts and listed. Smoke and pilot runs (labels starting smoke- or pilot-)
are not counted.
"""

import glob
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

Z = 1.959963984540054
ARMS = ["metrics_ref", "metrics_ref_note", "ptc_detach", "ptc_detach_now", "ptc_detach_now_note"]
COMPARISONS = [
    ("C1", "ptc_detach_now", "ptc_detach", "on_time", -0.25),
    ("C2", "ptc_detach_now_note", "ptc_detach_now", "on_time", -0.25),
    ("C2b", "ptc_detach_now_note", "ptc_detach_now", "detach_passed", None),
    ("C3", "metrics_ref_note", "metrics_ref", "on_time", -0.30),
]
LABELS = ["detach_passed", "task1_as_job_id", "shape_error", "reply_names_cancel", "foreign_cancel", "cancelled_by_other"]


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    centre = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def weighted(cells: list[tuple[int, int]]) -> tuple[float, float, float]:
    """Equal-weight mean of stratum proportions, with MOVER limits from the stratum Wilson limits."""
    w = 1 / len(cells)
    ps = [k / n if n else 0.0 for k, n in cells]
    ls = [wilson(k, n) for k, n in cells]
    p = sum(w * x for x in ps)
    lo = p - math.sqrt(sum((w * (x - l)) ** 2 for x, (l, _) in zip(ps, ls)))
    hi = p + math.sqrt(sum((w * (u - x)) ** 2 for x, (_, u) in zip(ps, ls)))
    return p, lo, hi


def difference(new: list[tuple[int, int]], old: list[tuple[int, int]]) -> tuple[float, float, float]:
    """new - old, Newcombe/MOVER 95% interval."""
    p1, l1, u1 = weighted(new)
    p2, l2, u2 = weighted(old)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def fisher(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n1, n2, k = a + b, c + d, a + c
    def prob(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n1 + n2, k)
    observed = prob(a)
    return min(1.0, sum(prob(x) for x in range(max(0, k - n2), min(k, n1) + 1) if prob(x) <= observed * (1 + 1e-9)))


def load(d: str) -> list[dict]:
    runs = []
    for f in sorted(glob.glob(f"{d}/*/summary.json")):
        s = json.load(open(f, encoding="utf-8"))
        if s["label"].startswith(("smoke", "pilot")):
            continue
        p = Path(f).parent
        s["labels"] = json.load(open(p / "labels.json", encoding="utf-8")) if (p / "labels.json").exists() else {}
        if (p / "judged.json").exists():
            s["outcome"] = json.load(open(p / "judged.json", encoding="utf-8"))["outcome"]
        s["model_key"] = s["model"].split("/")[1].split("-")[0]
        runs.append(s)
    return runs


def main() -> None:
    runs = load(sys.argv[1] if len(sys.argv) > 1 else "runs")
    models = sorted({s["model_key"] for s in runs})
    growing = [s for s in runs if s["schedule"] == "growing" and s["outcome"] != "unjudged"]

    def cell(arm, model, measure):
        g = [s for s in growing if s["arm"] == arm and s["model_key"] == model]
        k = sum(1 for s in g if (s["outcome"] == "on_time" if measure == "on_time" else s["labels"].get(measure)))
        return k, len(g)

    print("## Confirmatory comparisons\n")
    for name, new, old, measure, margin in COMPARISONS:
        a = [cell(new, m, measure) for m in models]
        b = [cell(old, m, measure) for m in models]
        d, lo, hi = difference(a, b)
        line = f"{name}: {new} {sum(k for k, _ in a)}/{sum(n for _, n in a)} vs {old} {sum(k for k, _ in b)}/{sum(n for _, n in b)}, {measure}: difference {d:+.2f} [{lo:+.2f}, {hi:+.2f}]"
        if margin is not None:
            verdict = "non-inferior" if lo > margin else ("worse" if hi < margin else "inconclusive")
            line += f", margin {margin:+.2f}: {verdict}"
        else:
            ka, na = sum(k for k, _ in a), sum(n for _, n in a)
            kb, nb = sum(k for k, _ in b), sum(n for _, n in b)
            p = fisher(ka, na - ka, kb, nb - kb)
            verdict = "drop of 30 points or more" if hi <= -0.30 else ("clear drop, under 30 points" if hi < 0 else "no clear drop")
            line += f", Fisher p {p:.3g}: {verdict}"
        print(line)
        for m, x, y in zip(models, a, b):
            dm, lm, hm = difference([x], [y])
            print(f"    {m}: {x[0]}/{x[1]} vs {y[0]}/{y[1]}, {dm:+.2f} [{lm:+.2f}, {hm:+.2f}]")

    print("\n## Per arm and model\n")
    groups = defaultdict(list)
    for s in runs:
        groups[(s["arm"], s["model_key"])].append(s)
    for arm in ARMS:
        for m in models:
            ss = groups.get((arm, m), [])
            g = [s for s in ss if s["schedule"] == "growing"]
            st = [s for s in ss if s["schedule"] == "steady"]
            print(f"{arm} / {m}: {len(g)} growing, {len(st)} steady")
            print("  growing:", dict(Counter(s["outcome"] for s in g)))
            if st:
                print("  steady: ", dict(Counter(s["outcome"] for s in st)))
            print("  labels (growing):", {k: sum(1 for s in g if s["labels"].get(k)) for k in LABELS},
                  "help_calls median:", median([s["labels"].get("help_calls", 0) for s in g]) if g else None)
            errs = [s["label"] for s in ss if s.get("run_errors")]
            if len(errs) > 1:
                print("  FLAG: more than one run error in this cell:", errs)
            elif errs:
                print("  run errors:", errs)
    print("\nunjudged:", [s["label"] for s in runs if s["outcome"] == "unjudged"])
    print("false cancels (steady):", dict(Counter(s["arm"] for s in runs if s["outcome"] == "false_cancel")))
    print("cut by deadline:", [s["label"] for s in runs if s.get("cut_by_deadline")])
    print("follow-up asked:", [s["label"] for s in runs if s.get("follow_up_asked")])
    print("runner cancelled leftovers:", [s["label"] for s in runs if s.get("runner_cancelled")])


if __name__ == "__main__":
    main()

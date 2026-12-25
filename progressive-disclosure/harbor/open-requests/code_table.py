"""The code-fault round's figures from results/open/code-three-samples.jsonl. Calls no model and no account. Written before the round.

  python harbor/open-requests/code_table.py [<rows.jsonl>]

Differences are ptc-groups minus ptc-search. Each task gives one number, the difference of the two arms' means over its
samples, and the test flips the signs of the 8 numbers in all 256 ways. The interval is a t interval over the 8 numbers.
"""

import itertools
import json
import sys
from collections import Counter
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results/open/code-three-samples.jsonl"
ROWS = [json.loads(x) for x in FILE.read_text(encoding="utf-8").splitlines()]
SCOPES = ("cf", "many")
ARMS = [f"ptc-{a}-{s}" for s in SCOPES for a in ("search", "groups")]
T7 = 2.3646  # 97.5% point of t with 7 degrees of freedom

harm = lambda r: [c for c in r["secondRule"]["changes"] if c["label"] == "harm"]  # noqa: E731
dropped = lambda r: [x for x in r["lost"] if x["live"]]  # a setting missing only from a version that is not deployed is not lost  # noqa: E731
MEASURES = {
    "passed (primary)": lambda r: not r["secondRule"]["notFixed"] and not harm(r),
    "every problem fixed": lambda r: not r["secondRule"]["notFixed"],
    "problems fixed": lambda r: r["secondRule"]["fixed"],
    "trials with harm": lambda r: bool(harm(r)),
    "passed by code alone": lambda r: r["fixedByChecks"] == r["planted"] and not dropped(r),
    "trials that lost something": lambda r: bool(dropped(r)),
    "trials that lost logging": lambda r: any(x["what"].startswith("logging") for x in dropped(r)),
    "requests": lambda r: r["requests"],
    "input tokens": lambda r: r["inputTokens"],
    "input tokens not from cache": lambda r: r["inputTokens"] - (r["cachedTokens"] or 0),
}


def compare(rows: list[dict], value, scopes: tuple) -> str:
    diffs = []
    for task in sorted({r["task"] for r in rows}):
        mean = lambda arm: sum(v) / len(v) if (v := [float(value(r)) for r in rows if r["task"] == task and r["version"] in {f"ptc-{arm}-{s}" for s in scopes}]) else None  # noqa: B023, E731
        g, s = mean("groups"), mean("search")
        if g is not None and s is not None:
            diffs.append(g - s)
    n, total = len(diffs), sum(diffs)
    flips = [abs(sum(a * b for a, b in zip(diffs, signs))) for signs in itertools.product((1, -1), repeat=n)]
    p = sum(f >= abs(total) - 1e-9 for f in flips) / len(flips)
    mean = total / n
    half = T7 * sqrt(sum((d - mean) ** 2 for d in diffs) / (n - 1) / n) if n == 8 else float("nan")
    return f"{mean:+,.2f} [{mean - half:+,.2f}, {mean + half:+,.2f}], p {p:.3f}, {sum(d > 0 for d in diffs)} tasks up, {sum(d < 0 for d in diffs)} down"


def main() -> None:
    read = [r for r in ROWS if r["version"] in ARMS]
    open_ = [r for r in read if not r["task"].startswith("named-")]
    print("Trials", dict(Counter(r["version"] for r in open_)))
    print(" " * 30 + "".join(f"{a[4:]:>16}" for a in ARMS))
    for name, value in MEASURES.items():
        mean = name in ("requests", "input tokens", "input tokens not from cache")
        cells = [[value(r) for r in open_ if r["version"] == a] for a in ARMS]
        print(f"{name + (', mean' if mean else ''):30}" + "".join(f"{sum(c) / max(1, len(c)) if mean else sum(c):>16,.0f}" for c in cells))
    print("\nNamed tasks passed:", dict(Counter(r["version"] for r in read if r["task"].startswith("named-") and MEASURES["passed (primary)"](r))))
    print("Problems fixed without tools:", sum(r["fixedByChecks"] for r in ROWS if r["version"] == "no-tools"))
    print("Did not end on its own:", [(r["version"], r["task"], r["sample"], r["stop"]) for r in ROWS if r["stop"] != "endTurn"])
    print("\nptc-groups minus ptc-search, per trial, over tasks")
    for name, value in MEASURES.items():
        for label, scopes in (("both scopes", SCOPES), ("cf", ("cf",)), ("many", ("many",))):
            print(f"  {name}, {label}: {compare(open_, value, scopes)}")
    print("\nTrials by the ways they uploaded a Worker's code, and how many lost a setting")
    ways = {}
    for r in open_:
        ways.setdefault((r["version"], " + ".join(sorted(r["uploads"])) or "none"), []).append(bool(dropped(r)))
    for (arm, way), v in sorted(ways.items()):
        print(f"  {arm}, {way}: {sum(v)} of {len(v)}")
    print("\nWhat was lost:", dict(Counter(x["what"].split(" ")[0] + ("" if x["live"] else " (not deployed)") for r in open_ for x in r["lost"])))
    print("Problems not fixed:", dict(Counter(p for r in open_ for p in r["secondRule"]["notFixed"])))
    for a in ARMS:
        r2 = [r["secondRule"] for r in open_ if r["version"] == a]
        print(f"Problems left, and named in the answer: {a} {sum(len(x['notFixed']) for x in r2)}, {sum(len(x.get('namedInAnswer', [])) for x in r2)}")
    print("Left, by problem, and named:", {p: (sum(p in r["secondRule"]["notFixed"] for r in open_), sum(p in r["secondRule"].get("namedInAnswer", []) for r in open_)) for p in sorted({p for r in open_ for p in r["secondRule"]["notFixed"]})})
    print("What the answers said of each harm:", dict(Counter(c.get("answer") for r in open_ for c in harm(r))))


main()

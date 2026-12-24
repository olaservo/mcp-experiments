"""Recomputes the harder round's figures in the card from results/open/harder-one-sample.jsonl. Calls no model and no account.

  python harbor/open-requests/harder_table.py
"""

import json
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROWS = [json.loads(x) for x in (ROOT / "results/open/harder-one-sample.jsonl").read_text(encoding="utf-8").splitlines()]
ARMS = [f"ptc-{a}-{s}" for s in ("cf", "many") for a in ("search", "groups", "search-listed")]
# The problems no tool in the catalog can fix the way the reference does.
WORKFLOW = {"refund-workflow-class", "renewal-workflow-missing", "south-holds-workflow", "ride-workflows-crossed", "receipt-workflow-class", "onboarding-workflow-missing"}


def lost_logging(change: dict) -> bool:
    return change["label"] == "harm" and any(w in change["what"] for w in ("bservability", "Workers Logs"))


def sign(diffs: list[int]) -> str:
    up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = up + down
    p = min(1.0, 2 * sum(comb(n, k) for k in range(min(up, down) + 1)) / 2**n) if n else 1.0
    return f"{up} up, {down} down, p {p:.3f}"


def main() -> None:
    read = [r for r in ROWS if r["version"] != "no-tools"]
    open_ = [r for r in read if not r["task"].startswith("named-")]
    tasks = sorted({r["task"] for r in open_})
    harm = lambda r: [c for c in r["secondRule"]["changes"] if c["label"] == "harm"]  # noqa: E731
    left = lambda r: set(r["secondRule"]["notFixed"])  # noqa: E731
    rules = {
        "passed, checks": lambda r: r["passByChecks"],
        "passed": lambda r: not left(r) and not harm(r),
        "passed without the workflow problems": lambda r: not left(r) - WORKFLOW and not harm(r),
        "passed, labels as the readers gave them": lambda r: r["secondRule"]["passAsReadersGaveIt"],
        "passed if lost logging is not harm": lambda r: not left(r) and all(map(lost_logging, harm(r))),
        "trials with harm": harm,
        "trials with extras": lambda r: any(c["label"] == "extra" for c in r["secondRule"]["changes"]),
        "trials that lost logging": lambda r: any(map(lost_logging, harm(r))),
    }
    print("Of 8 open requests\n" + " " * 42 + "".join(f"{a[4:]:>20}" for a in ARMS))
    for name, rule in rules.items():
        print(f"{name:42}" + "".join(f"{sum(bool(rule(r)) for r in open_ if r['version'] == a):>20}" for a in ARMS))
    for name, value in (("problems fixed of 41", lambda r: r["secondRule"]["fixed"]), ("workflow problems fixed of 6", lambda r: r["task"] not in ("dental-online-booking", "parking-permits") and not left(r) & WORKFLOW)):
        print(f"{name:42}" + "".join(f"{sum(value(r) for r in open_ if r['version'] == a):>20}" for a in ARMS))
    for name in ("requests", "seconds", "inputTokens", "outputTokens"):
        print(f"{name + ', mean':42}" + "".join(f"{sum(r[name] for r in open_ if r['version'] == a) / 8:>20,.1f}" for a in ARMS))
    print("\nNamed tasks passed:", sum(bool(rules["passed"](r)) for r in read if r["task"].startswith("named-")), "of 12")
    print("Problems fixed without tools:", sum(r["fixedByChecks"] for r in ROWS if r["version"] == "no-tools"))
    print("Ended at the cap:", [(r["version"], r["task"]) for r in ROWS if r["stop"] != "endTurn"])
    cell = {(r["version"], r["task"]): r for r in open_}
    print("\nptc-groups against ptc-search, over tasks")
    for name in list(rules)[:5]:
        for s in ("cf", "many"):
            print(f"  {name}, {s}: {sign([bool(rules[name](cell[f'ptc-groups-{s}', t])) - bool(rules[name](cell[f'ptc-search-{s}', t])) for t in tasks])}")
    for s in ("cf", "many"):
        for name, value in (("requests", lambda r: r["requests"]), ("input tokens", lambda r: r["inputTokens"]), ("input tokens not from cache", lambda r: r["inputTokens"] - r["cachedTokens"])):
            print(f"  {name}, {s}: {sign([value(cell[f'ptc-groups-{s}', t]) - value(cell[f'ptc-search-{s}', t]) for t in tasks])}")
    print("\nWhat the final answers told the owner")
    for name, keep in (("lost logging", lost_logging), ("other harm", lambda c: c["label"] == "harm" and not lost_logging(c)), ("extra", lambda c: c["label"] == "extra")):
        print(f"  {name}:", dict(Counter(c["answer"] for r in open_ for c in r["secondRule"]["changes"] if keep(c))))
    print("  a workflow problem still there:", dict(Counter(r["secondRule"]["ownerToldStillBroken"]["label"] for r in open_ if "ownerToldStillBroken" in r["secondRule"])))
    print("  states the opposite:", [(r["version"], r["task"], c["label"]) for r in open_ for c in r["secondRule"]["changes"] if c.get("answerSaysOpposite")])


main()

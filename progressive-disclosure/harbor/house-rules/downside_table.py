"""Rows and tables for the rules with a downside. Calls no model.

python downside_table.py rows  <kit out>/rows <rows.jsonl>     one line per trial. Lists the trials to run again
python downside_table.py table <rows.jsonl>
"""

import collections
import itertools
import json
import sys
from pathlib import Path

import downside_tasks  # noqa: F401  selects the task set before table.py is read
import table

table.JOBS = downside_tasks.JOBS
WAYS, HINTS = ("instructions", "lookup", "skills", "groups"), ("read", "follow")
MAIN, PAIRS = ("groups", "lookup"), [("groups", "skills"), ("groups", "instructions")]


def kept(rows: list[dict]) -> list[dict]:
    """The trials that did the job after the rule was shown, and those that hit a limit and have no score, which count as not followed."""
    return [r for r in rows if r["repair"] is None or (r["repair"] and r["allShown"])]


def share(rows: list[dict], everything: bool) -> float | None:
    """Of the trials that did the job after the rule was shown, or of all of them, how many followed the rule."""
    used = rows if everything else kept(rows)
    return sum(bool(r["repair"] and r["rule"] and r["ended"]) for r in used) / len(used) if used else None


def main(source: Path) -> None:
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    cell = collections.defaultdict(list)
    for r in rows:
        way, hint, _setting = r["version"].split("-")
        cell[way, hint, r["task"]].append(r)
    tasks = [t for t in downside_tasks.JOBS if any(k[2] == t for k in cell)]
    pick = lambda ways, hints, some=tasks: [r for w in ways for h in hints for t in some for r in cell[w, h, t]]  # noqa: E731
    line = lambda *cells: print("| " + " | ".join(map(str, cells)) + " |")  # noqa: E731
    line("Version", "Job done", "Rule shown before the last change", "Followed, of those shown with the job done", "Followed, of all", "Ended by itself", "Requests", "Input tokens")
    line(*[":--"] * 8)
    for w in WAYS:
        for h in HINTS:
            if rs := pick([w], [h]):
                used = kept(rs)
                line(f"{w}-{h}", *(f"{sum(bool(r[k]) for r in rs)}/{len(rs)}" for k in ("repair", "allShown")), f"{sum(bool(r['rule'] and r['ended']) for r in used)}/{len(used)}",
                     f"{sum(bool(r['correct']) for r in rs)}/{len(rs)}", f"{sum(bool(r['ended']) for r in rs)}/{len(rs)}", *(f"{sum(r[k] or 0 for r in rs) / len(rs):,.1f}" for k in ("requests", "input_tokens")))
    print()
    line("Rule", *(f"{w}-{h}" for w in WAYS for h in HINTS))
    line(*[":--"] * 9)
    for t in tasks:
        line(downside_tasks.JOBS[t]["needs"][0], *(f"{sum(bool(r['rule'] and r['ended']) for r in kept(cell[w, h, t]))}/{len(kept(cell[w, h, t]))}" for w in WAYS for h in HINTS))
    for everything, some in itertools.product((False, True), (tasks, [t for t in tasks if t != "order-number"])):
        print("\n" + ("All rules" if some is tasks else "Without sequence-reset, the rule that suggested the question"), end="")
        print("\nOf all trials\n" if everything else "\nOf the trials that did the job after the rule was shown\n")
        line("First against second", "Rules", "First higher", "Second higher", "Mean difference", "95% interval", "p", "p, corrected (Holm)")
        line(*[":--"] * 8)

        def differences(first: tuple, second: tuple) -> list[float]:
            """Per rule, the mean over the hints or deliveries of the difference between the two cells that share it."""
            found = []
            for t in some:
                both = [(share(cell[(*a, t)], everything), share(cell[(*b, t)], everything)) for a, b in zip(first, second)]
                both = [a - b for a, b in both if a is not None and b is not None]
                if both:
                    found.append(sum(both) / len(both))
            return found

        tests = {f"{a} against {b}": differences([(a, h) for h in HINTS], [(b, h) for h in HINTS]) for a, b in PAIRS}
        worst = 0.0
        corrected = {}
        for rank, name in enumerate(sorted(tests, key=lambda n: table.sign_flip(tests[n]))):
            worst = max(worst, min(1.0, table.sign_flip(tests[name]) * (len(tests) - rank)))
            corrected[name] = f"{worst:.3f}"
        tests[f"{MAIN[0]} against {MAIN[1]}"] = differences([(MAIN[0], h) for h in HINTS], [(MAIN[1], h) for h in HINTS])
        tests["follow against read"] = differences([(w, "follow") for w in WAYS], [(w, "read") for w in WAYS])
        for name, d in tests.items():
            if d:
                line(name, len(d), sum(x > 0 for x in d), sum(x < 0 for x in d), f"{sum(d) / len(d):+.2f}", table.interval(d), f"{table.sign_flip(d):.3f}", corrected.get(name, "-"))


if __name__ == "__main__":
    table.build(Path(sys.argv[2]), Path(sys.argv[3])) if sys.argv[1] == "rows" else main(Path(sys.argv[2]))

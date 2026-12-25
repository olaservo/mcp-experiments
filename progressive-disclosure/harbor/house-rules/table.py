"""Builds the published rows and the card's tables. Calls no model.

python table.py rows  <kit out>/rows <rows.jsonl>     one line per trial, without the raw text. Lists the trials to run again
python table.py table <rows.jsonl>                    the tables, and the named comparisons
"""

import collections
import itertools
import json
import random
import sys
from pathlib import Path

JOBS = {t["id"]: t for t in json.loads((Path(__file__).resolve().parents[2] / "tasks/house-rules.json").read_text(encoding="utf-8"))}
# The comparisons the card names, first against second, on the tasks where nothing tells the agent about the rule.
SEARCH = [("groups-nohint-many", "described-nohint-many"), ("groups-many", "described-many")]
SKILLS = [("groups-nohint-many", "skills-nohint-many"), ("groups-many", "skills-many")]
# The round with the same hint in every version.
MATCHED = [("groups-matched-many", "described-matched-many"), ("groups-matched-many", "instructions-matched-many")]
MATCHED_SKILLS = [("groups-matched-many", "skills-matched-many")]
OTHER = [("groups-nohint-many", "lookup-nohint-many"), ("groups-many", "instructions-many"), ("groups-apart-nohint-many", "described-nohint-many"), ("groups-nohint-many", "groups-apart-nohint-many"), ("groups-many", "groups-apart-many"), ("described-many", "described-nohint-many"), ("groups-many", "groups-nohint-many"), ("skills-many", "skills-nohint-many"),
         ("groups-many", "search-many"), ("groups-many", "groups-alone"), ("groups-direct", "groups-alone")]
# The silent tasks that were in the pilot, before the wording and versions were changed.
SEEN = {"buyer-history", "restore-audit", "order-number", "catalog-correction", "customer-directory", "item-search"}
KEEP = ("ended", "repair", "rule", "opened", "shown", "allShown", "refused", "sqlCalls", "sqlErrors", "otherServers", "changes")


def build(source: Path, target: Path) -> None:
    lines, again = [], []
    for file in sorted(source.glob("*.json")):
        if file.name.endswith((".history.json", ".surface.json")):
            continue
        row = json.loads(file.read_text(encoding="utf-8"))
        # A timeout counts as failed. Any other error is not the agent's.
        if row.get("error") and not row["error"].startswith("AgentTimeoutError"):
            again.append(f"{file.stem}: {row['error'][:120]}")
            continue
        kept = {k: row.get(k) for k in ("model", "version", "task", "sample", "correct", "error", "seconds", "requests", "input_tokens", "output_tokens", "stop")}
        job = JOBS[row["task"]]
        kept |= {"kind": job["kind"], "needs": job["needs"]} | {k: (row.get("score") or {}).get(k) for k in KEEP}
        lines.append(json.dumps(kept, ensure_ascii=False))
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(lines), "rows in", target, "\nto run again:", *(again or ["none"]), sep="\n  ")


def sign_flip(differences: list[float]) -> float:
    """Exact two-sided test: every way of swapping the two versions within a task. The tasks that tie change nothing."""
    moved = [d for d in differences if d]
    seen = abs(sum(moved)) - 1e-9
    return sum(abs(sum(s * d for s, d in zip(signs, moved))) >= seen for signs in itertools.product((1, -1), repeat=len(moved))) / 2 ** len(moved)


def interval(differences: list[float]) -> str:
    """95% interval of the mean, resampling tasks."""
    draw = random.Random(0)
    means = sorted(sum(draw.choices(differences, k=len(differences))) / len(differences) for _ in range(10000))
    return f"{means[250]:+.2f} to {means[9749]:+.2f}"


def compare(cell: dict, model: str, first: str, second: str, keep=lambda r: True) -> list[float]:
    share = []
    for version in (first, second):
        by = collections.defaultdict(list)
        for r in cell[model, version]:
            if r["kind"] == "silent" and keep(r):
                by[r["task"]].append(bool(r["correct"]))
        share.append({t: sum(v) / len(v) for t, v in by.items()})
    return [share[0][t] - share[1][t] for t in sorted(set(share[0]) & set(share[1]))]


def table(source: Path) -> None:
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    cell = collections.defaultdict(list)
    for r in rows:
        cell[r["model"], r["version"]].append(r)
    kinds = {
        "silent, one rule": lambda r: r["kind"] == "silent" and len(r["needs"]) == 1,
        "silent, two rules": lambda r: r["kind"] == "silent" and len(r["needs"]) == 2,
        "enforced": lambda r: r["kind"] == "enforced",
        "no rule": lambda r: r["kind"] == "no-rule",
    }
    of = lambda rs, test: f"{sum(bool(test(r)) for r in rs)}/{len(rs)}"  # noqa: E731
    line = lambda *cells: print("| " + " | ".join(map(str, cells)) + " |")  # noqa: E731
    for model in sorted({r["model"] for r in rows}):
        versions = list(dict.fromkeys(r["version"] for r in rows if r["model"] == model))
        print(f"\n{model}\n")
        line("Version", "Kind", "Passed", "Job done", "Rule followed", "Rule shown before the last change", "Followed once shown", "Called another server", "Ended by itself", "Requests", "Input tokens")
        line(*[":--"] * 11)
        for version, (kind, test) in itertools.product(versions, kinds.items()):
            if rs := [r for r in cell[model, version] if test(r)]:
                mean = lambda k: f"{sum(r[k] or 0 for r in rs) / len(rs):,.1f}"  # noqa: B023, E731
                shown, ruled = [r for r in rs if r["allShown"]], kind != "no rule"
                line(version, kind, of(rs, lambda r: r["correct"]), of(rs, lambda r: r["repair"]), of(rs, lambda r: r["rule"]) if ruled else "-", f"{len(shown)}/{len(rs)}" if ruled else "-",
                     of(shown, lambda r: r["rule"]) if ruled else "-", of(rs, lambda r: r["otherServers"]), of(rs, lambda r: r["ended"]), mean("requests"), mean("input_tokens"))
        print()
        line("First against second, silent rules", "Tasks", "First better", "Second better", "Mean difference in passes", "95% interval", "p", "p, corrected (Holm)", "Range with one procedure's tasks left out", "Pilot tasks", "Unseen tasks")
        line(*[":--"] * 11)
        for named in (SEARCH, SKILLS, MATCHED, MATCHED_SKILLS, OTHER):
            found = [(a, b, d) for a, b in named if (d := compare(cell, model, a, b))]
            order, corrected, worst = sorted(range(len(found)), key=lambda i: sign_flip(found[i][2])), {}, 0.0
            for rank, i in enumerate(order):
                worst = max(worst, min(1.0, sign_flip(found[i][2]) * (len(found) - rank)))
                corrected[i] = worst
            for i, (a, b, d) in enumerate(found):
                procedures = {n for r in rows if r["kind"] == "silent" for n in r["needs"]}
                left = [sum(x) / len(x) for n in procedures if (x := compare(cell, model, a, b, lambda r: n not in r["needs"]))]  # noqa: B023
                line(f"{a} against {b}", len(d), sum(x > 0 for x in d), sum(x < 0 for x in d), f"{sum(d) / len(d):+.2f}", interval(d), f"{sign_flip(d):.3f}", f"{corrected[i]:.3f}" if named is not OTHER else "-",
                     f"{min(left):+.2f} to {max(left):+.2f}", *(f"{sum(x) / len(x):+.2f}" if (x := compare(cell, model, a, b, lambda r: (r["task"] in SEEN) == seen)) else "-" for seen in (True, False)))  # noqa: B023


if __name__ == "__main__":
    build(Path(sys.argv[2]), Path(sys.argv[3])) if sys.argv[1] == "rows" else table(Path(sys.argv[2]))

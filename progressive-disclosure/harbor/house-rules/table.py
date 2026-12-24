"""Builds the published rows and the card's tables. Calls no model.

python table.py rows  <kit out>/rows <rows.jsonl>     one line per trial, without the raw text
python table.py table <rows.jsonl>                    the tables, and the named comparisons
"""

import collections
import itertools
import json
import sys
from pathlib import Path

# The comparisons the card names, first against second, over the tasks where nothing tells the agent about the rule.
MAIN = [("groups-many", "skills-many"), ("groups-many", "described-many"), ("groups-many", "instructions-many")]
OTHER = [("groups-many", "groups-alone"), ("skills-many", "skills-alone"), ("groups-direct", "groups-alone")]
KEEP = ("kind", "needs", "repair", "rule", "opened", "openedNeeded", "openedNeededFirst", "refused", "sqlCalls", "sqlErrors", "otherServers", "changes")


def build(source: Path, target: Path) -> None:
    lines = []
    for file in sorted(source.glob("*.json")):
        if file.name.endswith((".history.json", ".surface.json")):
            continue
        row = json.loads(file.read_text(encoding="utf-8"))
        kept = {k: row.get(k) for k in ("model", "version", "task", "sample", "correct", "error", "seconds", "requests", "input_tokens", "output_tokens", "stop")}
        lines.append(json.dumps(kept | {k: (row.get("score") or {}).get(k) for k in KEEP}, ensure_ascii=False))
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(lines), "rows in", target)


def sign_flip(differences: list[float]) -> float:
    """Exact two-sided test: every way of swapping the two versions within a task. The tasks that tie change nothing."""
    moved = [d for d in differences if d]
    seen = abs(sum(moved)) - 1e-9
    return sum(abs(sum(s * d for s, d in zip(signs, moved))) >= seen for signs in itertools.product((1, -1), repeat=len(moved))) / 2 ** len(moved)


def table(source: Path) -> None:
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    cell = collections.defaultdict(list)
    for r in rows:
        cell[r["model"], r["version"], r["kind"]].append(r)
    of = lambda rs, test: f"{sum(bool(test(r)) for r in rs)}/{len(rs)}"  # noqa: E731
    for model in sorted({r["model"] for r in rows}):
        versions = list(dict.fromkeys(r["version"] for r in rows if r["model"] == model))
        print(f"\n{model}\n| Version | Kind | Passed | Job done | Rule followed | Opened it before the change | Another server called | Requests | Input tokens | Errors |\n" + "| :-- " * 10 + "|")
        for version, kind in itertools.product(versions, ("silent", "enforced", "no-rule")):
            if rs := cell[model, version, kind]:
                mean = lambda k: f"{sum(r[k] or 0 for r in rs) / len(rs):,.1f}"  # noqa: B023, E731
                own = version.startswith(("skills", "groups")) and kind != "no-rule"
                print("|", " | ".join([version, kind, of(rs, lambda r: r["correct"]), of(rs, lambda r: r["repair"]), "-" if kind == "no-rule" else of(rs, lambda r: r["rule"]),
                                       of(rs, lambda r: r["openedNeededFirst"]) if own else "-", of(rs, lambda r: r["otherServers"]), mean("requests"), mean("input_tokens"), of(rs, lambda r: r["error"])]), "|")
        print("\n| First against second, silent rules | Tasks | First better | Second better | Mean difference in passes | p |\n" + "| :-- " * 6 + "|")
        for first, second in MAIN + OTHER:
            by = [collections.defaultdict(list), collections.defaultdict(list)]
            for side, version in zip(by, (first, second)):
                for r in cell[model, version, "silent"]:
                    side[r["task"]].append(bool(r["correct"]))
            tasks = sorted(set(by[0]) & set(by[1]))
            if tasks:
                d = [sum(by[0][t]) / len(by[0][t]) - sum(by[1][t]) / len(by[1][t]) for t in tasks]
                print(f"| {first} against {second} | {len(d)} | {sum(x > 0 for x in d)} | {sum(x < 0 for x in d)} | {sum(d) / len(d):+.2f} | {sign_flip(d):.3f} |")


if __name__ == "__main__":
    build(Path(sys.argv[2]), Path(sys.argv[3])) if sys.argv[1] == "rows" else table(Path(sys.argv[2]))

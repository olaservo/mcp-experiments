"""Builds the published rows and the card's tables. Calls no model.

python table.py rows  <kit out>/rows <rows.jsonl>     one line per trial, without the raw text. Needs the .history.json files beside the rows
python table.py table <rows.jsonl>
"""

import collections
import importlib.util
import json
import random
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("house_rules_table", Path(__file__).resolve().parents[1] / "house-rules/table.py")
shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shared)

G, S2, GS, S, L = "groups-nohint-many", "skills2-many", "group-skill-many", "skills-nohint-many", "lookup-nohint-many"
SAME_JOB = [(S2, G), (GS, G), (L, G)]  # the last one from the second round on
OTHER = [(S2, S), (G, "groups-nohint-drafted-many"), (S2, "skills2-drafted-many")]
# How far apart two versions may be and still do the same job, by outcome.
MARGIN = {"reached": 0.10, "passed": 0.15}
OUTCOME = {
    "reached": lambda r: bool(r["ended"] and r["repair"] and r["allShown"]),
    "passed": lambda r: bool(r["correct"]),
    "requests": lambda r: r["requests"] or 0,
    "input tokens": lambda r: r["input_tokens"] or 0,
    "failed checks": lambda r: r["failedChecks"],
}


def failed_checks(history: Path) -> int:
    """Scripts that the client's type check refused to run, such as one that calls a function by a wrong name."""
    data = json.loads(history.read_text(encoding="utf-8"))
    messages = data["messages"] if isinstance(data, dict) else data
    return sum(
        any((c.get("text") or "").startswith("Type check failed") for c in result.get("content") or [])
        for m in messages for result in (m.get("tool_results") or {}).values()
    )


def rows(source: Path, target: Path) -> None:
    shared.build(source, target)
    lines = []
    for line in target.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        found = [f for f in source.glob("*.history.json") if key(f.name.removesuffix(".history.json"), source) == (row["version"], row["task"], row["sample"])]
        lines.append(json.dumps(row | {"failedChecks": failed_checks(found[0]) if found else None}, ensure_ascii=False))
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


_keys: dict[str, tuple] = {}


def key(stem: str, source: Path) -> tuple:
    if stem not in _keys:
        file = source / f"{stem}.json"
        row = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        _keys[stem] = (row.get("version"), row.get("task"), row.get("sample"))
    return _keys[stem]


def interval(differences: list[float]) -> tuple[float, float]:
    """95% interval of the mean, resampling tasks."""
    draw = random.Random(0)
    means = sorted(sum(draw.choices(differences, k=len(differences))) / len(differences) for _ in range(10000))
    return means[250], means[9749]


def table(source: Path) -> None:
    data = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    cell = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in data:
        cell[r["version"]][r["task"]].append(r)
    line = lambda *cells: print("| " + " | ".join(map(str, cells)) + " |")  # noqa: E731
    line("Version", "Rule reached the model, job done", "Passed", "Followed, of those reached", "Requests", "Input tokens", "Scripts refused by the check", "Trials with one", "Opened something other than what was needed", "Seconds, median")
    line(*[":--"] + ["--:"] * 9)
    for version in cell:
        rs = [r for t in cell[version].values() for r in t]
        mean = lambda f: sum(f(r) for r in rs) / len(rs)  # noqa: B023, E731
        reached = [r for r in rs if OUTCOME["reached"](r)]
        line(version, f"{len(reached)}/{len(rs)}", f"{sum(map(OUTCOME['passed'], rs))}/{len(rs)}", f"{sum(bool(r['rule']) for r in reached)}/{len(reached)}", f"{mean(OUTCOME['requests']):.1f}", f"{mean(OUTCOME['input tokens']):,.0f}",
             sum(r["failedChecks"] for r in rs), f"{sum(bool(r['failedChecks']) for r in rs)}/{len(rs)}", f"{sum(bool(set(r['opened']) - set(r['needs'])) for r in rs)}/{len(rs)}", sorted(r["seconds"] for r in rs)[len(rs) // 2])
    for drop in (set(), {"sequence-reset"}):
        print("\nWithout the tasks that need sequence-reset\n" if drop else "\nAll tasks\n")
        line("First against second", "Outcome", "Tasks", "First higher", "Second higher", "Mean difference", "95% interval", "p", "p, corrected (Holm)", "Same job")
        line(*[":--"] * 10)
        for named in (SAME_JOB, OTHER):
            for name, value in OUTCOME.items():
                found = []
                for a, b in named:
                    tasks = [t for t in cell[a] if t in cell[b] and not drop & set(cell[a][t][0]["needs"])]
                    if tasks:
                        mean = lambda v, t: sum(map(value, cell[v][t])) / len(cell[v][t])  # noqa: B023, E731
                        found.append((a, b, [mean(a, t) - mean(b, t) for t in tasks]))
                order, corrected, worst = sorted(range(len(found)), key=lambda i: shared.sign_flip(found[i][2])), {}, 0.0
                for rank, i in enumerate(order):
                    worst = max(worst, min(1.0, shared.sign_flip(found[i][2]) * (len(found) - rank)))
                    corrected[i] = worst
                for i, (a, b, d) in enumerate(found):
                    low, high = interval(d)
                    style = "+.3f" if name in MARGIN else "+,.1f"
                    same = ("yes" if -MARGIN[name] < low and high < MARGIN[name] else "no") if name in MARGIN and named is SAME_JOB else "-"
                    line(f"{a} against {b}", name, len(d), sum(x > 0 for x in d), sum(x < 0 for x in d), format(sum(d) / len(d), style), f"{low:{style}} to {high:{style}}", f"{shared.sign_flip(d):.3f}", f"{corrected[i]:.3f}" if named is SAME_JOB else "-", same)


if __name__ == "__main__":
    rows(Path(sys.argv[2]), Path(sys.argv[3])) if sys.argv[1] == "rows" else table(Path(sys.argv[2]))

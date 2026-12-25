"""Tables from collected trials: passes, tokens, time, and where each fact was first seen.

python analyze.py <out folder> <Blood source> [--rows rows.jsonl]     the folder pilot.py wrote. --rows also writes one line per trial.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

import reading

here = Path(__file__).resolve().parent
VERSIONS = ["compiler-only", "files", "repo", "skills", "groups", "both"]
parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("source", type=Path)
parser.add_argument("--rows", type=Path)
args = parser.parse_args()


def used(program: str, packages: list[str]) -> list[str]:
    """The packages a program names, leaving out comments, strings and local variables of the same name."""
    code = re.sub(r'"(?:\\.|[^"\\\n])*"|//[^\n]*', "", program)
    return [p for p in packages if re.search(rf"(?<![\w.]){p}\.\w", code) and not re.search(rf"\blet (?:mut )?{p}\s*[:=]|[(,]\s*{p}\s*:", code)]


rows = []
for file in sorted(args.out.glob("*/rows/*.json")):
    if file.name.count(".") > 1 and file.name.endswith((".history.json", ".surface.json")):
        continue
    row, facts = json.loads(file.read_text(encoding="utf-8")), []
    meta = json.loads((here / "tasks" / row["task"] / "meta.json").read_text(encoding="utf-8"))
    kept = {k: row.get(k) for k in ("version", "task", "sample", "correct", "stop", "error", "seconds")}
    if program := row.get("answer"):
        kept |= {"packages": len(meta["packages"]), "packages_used": used(program, meta["packages"]), "lines": sum(bool(x.strip()) for x in program.splitlines())}
    if (history := file.with_name(file.stem + ".history.json")).exists():
        surface = file.with_name(file.stem + ".surface.json")
        kept |= reading.read(json.loads(history.read_text(encoding="utf-8")), json.loads(surface.read_text(encoding="utf-8")), meta["facts"], row["version"], args.source)
    if row.get("error") or row.get("stop") == "error":
        print("cut off, to be run again:", file.stem)
    rows.append(kept)
if args.rows:
    args.rows.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")


def middle(some: list[dict], key: str) -> str:
    values = [r[key] for r in some if r.get(key) is not None]
    return f"{median(values):,.0f}" if values else "-"


both = {t for t in {r["task"] for r in rows} if all(any(r["correct"] for r in rows if r["task"] == t and r["version"] == v) for v in VERSIONS if v != "compiler-only")}
keys = ["new", "cached", "output", "calls", "tools", "model_seconds", "tool_seconds", "blood_seconds"]
for name, some in (("all trials, medians", rows), (f"tasks every version with documentation passed ({len(both)}), medians", [r for r in rows if r["task"] in both])):
    print(f"\n{name}\n| version | passed | " + " | ".join(keys) + " |\n|" + " :-- |" * (len(keys) + 2))
    for v in VERSIONS:
        mine = [r for r in some if r["version"] == v]
        if mine:
            print(f"| `{v}` | {sum(bool(r['correct']) for r in mine)}/{len(mine)} | " + " | ".join(middle(mine, k) for k in keys) + " |")

print("\nwhere each fact was first seen")
for v in VERSIONS:
    found = [f for r in rows if r["version"] == v for f in r.get("facts", {}).values()]
    print(f"{v}: {len(found)} facts,", dict(Counter(f"{f['where']} {f['kind']}".strip() for f in found).most_common()))
    if had := [f for f in found if f.get("call")]:
        print(f"    medians before a fact was seen: {median(f['call'] for f in had):.0f} calls, {median(f['tokens'] for f in had):,.0f} tokens, {median(f['seconds'] for f in had):.0f} s")
print("\npackages the task was written for that the program uses, and lines of the program")
for t in sorted({r["task"] for r in rows}):
    print(f"{t}: " + ", ".join(f"{r['version']} {len(r['packages_used'])}/{r['packages']} {r['lines']}" for v in VERSIONS for r in rows if r["task"] == t and r["version"] == v and "lines" in r))
print("\ntask by version")
for t in sorted({r["task"] for r in rows}):
    print(f"{t}: " + ", ".join(f"{v} {''.join('P' if r['correct'] else 'E' if r['error'] or r['stop'] == 'error' else 'C' if r['stop'] == 'maxIterations' else 'f' for r in rows if r['task'] == t and r['version'] == v)}" for v in VERSIONS))

"""Score a folder of trials: score.py <runs folder> [<trials.jsonl to write>]

With a .jsonl file as the first argument it prints the tables from saved rows instead, with no traces needed.
"""

import json
import re
import statistics
import sys
from pathlib import Path

from tasks import TASKS, squash


def texts(result: dict) -> str:
    return "\n".join(c.get("text", "") for c in result.get("content", []))


def score(path: Path) -> dict:
    row = json.loads(path.read_text(encoding="utf-8"))
    history = json.loads(path.with_suffix(".history.json").read_text(encoding="utf-8"))
    messages = history["messages"] if isinstance(history, dict) else history
    tools, seen, handles, names, made, stray, rereads, shown = row.pop("tools"), set(), set(), {}, [], [], 0, ""
    file_signs, other_ways = [], 0
    results = {i: r for m in messages for i, r in (m.get("tool_results") or {}).items()}
    replies = {i: texts(r) for i, r in results.items()}
    for message in messages:
        for ident, call in (message.get("tool_calls") or {}).items():
            name, args = call["params"]["name"], call["params"].get("arguments") or {}
            why = None
            if name not in tools:
                # A tool the model connected during the trial is not in the starting list, but it works.
                why = "no such tool" if f"Tool '{name}' is not available" in replies.get(ident, "") else None
            elif extra := sorted(set(args) - set(tools[name])):
                why = f"no such argument: {', '.join(extra)}"
            elif "handle" in args and args["handle"] not in handles:
                why = "handle never given out"
            elif "path" in args and args["path"] not in handles:
                why = "path never given out"
            if why:
                stray.append({"why": why, "name": name, "arguments": args})
            # A file address or an absolute path, which nothing in these tasks gives out.
            if signs := [v for v in args.values() if isinstance(v, str) and name != "slash_command" and re.match(r"file:|/|~", v)]:
                file_signs.append({"name": name, "values": signs})
            reply = results.get(ident, {})
            failed = reply.get("isError") or reply.get("is_error")
            other_ways += name == "slash_command" or (name == "get_resource" and bool(failed))
            names[ident] = name
            made.append(name)
        for ident, result in (message.get("tool_results") or {}).items():
            # A reread shows the model a long result it has already been shown, whatever the arguments were.
            if len(texts(result)) > 1000:
                key = (names[ident], texts(result))
                rereads += key in seen
                seen.add(key)
            shown += squash(texts(result)) + "\n"
            handles |= set(re.findall(r'(?:handle|path)="(r\d+|results/r\d+\.txt)"', texts(result)))
    evidence = all(e in shown for e in TASKS[row["task"]][2])
    return row | {
        "calls": len(made),
        "calls_by_tool": {n: made.count(n) for n in sorted(set(made))},
        "stray": stray,
        "file_signs": file_signs,
        "other_ways": other_ways,
        "rereads": rereads,
        "saw_answer": evidence,
        "stopped_early": bool(row["answer"].strip()) and not evidence and row["version"] != "closed",
    }


source = Path(sys.argv[1])
if source.suffix == ".jsonl":
    rows = [json.loads(x) for x in source.read_text(encoding="utf-8").splitlines()]
else:
    rows = [score(p) for p in sorted(source.glob("*.json")) if not p.name.endswith(".history.json")]
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")


def line(name: str, part: list[dict]) -> None:
    def mid(key: str) -> str:
        return f"{statistics.median(r[key] or 0 for r in part):,.0f}"

    extra = ""
    if all("file_signs" in r for r in part):  # the pilot's saved rows do not have these
        extra = f" file signs {sum(len(r['file_signs']) for r in part):<3} other ways {sum(r['other_ways'] for r in part):<3}"
    print(
        f"{name:20} correct {sum(r['correct'] for r in part):>2}/{len(part):<3} stray {sum(len(r['stray']) for r in part):<3}"
        f"{extra}"
        f" rereads {sum(r['rereads'] for r in part):<3} stopped early {sum(r['stopped_early'] for r in part):<3}"
        f" errors {sum(bool(r['error']) for r in part):<3} median calls {mid('calls'):>3}, input {mid('input_tokens'):>8}, output {mid('output_tokens'):>6}"
    )


for model in sorted({r["model"] for r in rows}):
    print(model)
    for version in ("params", "less", "read_result", "slice_file", "closed"):
        part = [r for r in rows if r["version"] == version and r["model"] == model]
        if not part:
            continue
        for task in TASKS:
            if cell := [r for r in part if r["task"] == task]:
                line(f"{version} {task}", cell)
        if rest := [r for r in part if r["task"] != "t6"]:
            line(f"{version} t1-t5", rest)
print("\nStray calls and file signs:")
for r in rows:
    for s in r["stray"]:
        print(f"  {r['model']} {r['version']} {r['task']} {r['sample']}: {s['why']}: {s['name']} {json.dumps(s['arguments'])}")
    for s in r.get("file_signs", []):
        print(f"  {r['model']} {r['version']} {r['task']} {r['sample']}: file sign: {s['name']} {json.dumps(s['values'])}")

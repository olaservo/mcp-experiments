"""Summarizes real-execution runs (scripts/real_fast_agent.py) as markdown tables, one row per result file.

  python scripts/real-summary.py results/real/2026-12-06-full-*.jsonl

Lookups are executed get_group and search_tools calls: tool calls in direct-groups, and the calls fast-agent records
in each sandbox result's fast-agent-ptc-calls metadata under PTC. "Spread" is the population standard deviation across a
task's samples, averaged over tasks. Tool overlap is the mean Jaccard similarity of the sets of API tools that two
samples of the same task called. Read-back 404s are 404s from kv_keys_get and kv_metadata_get, which models get
when they read a key they just wrote before it is visible; they are counted apart from other 4xx responses. Calls outside the key are API calls whose tool no step of the task's
answer key credits.
"""
import collections
import itertools
import json
import statistics as st
import sys
from pathlib import Path

READ_BACK = {"kv_keys_get", "kv_metadata_get"}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def lookups_of(history: list[dict]) -> tuple[list[str], int]:
    """Groups opened and searches run, from executed calls."""
    groups, searches = [], 0
    for m in history:
        for c in (m.get("tool_calls") or {}).values():
            if c["params"]["name"] == "get_group":
                groups.append(str((c["params"].get("arguments") or {}).get("name", "")))
        for r in (m.get("tool_results") or {}).values():
            for c in ((r.get("meta") or {}).get("fast-agent-ptc-calls") or []):
                if c.get("tool") == "get_group":
                    groups.append(str((c.get("arguments") or {}).get("name", "")))
                elif c.get("tool") == "search_tools":
                    searches += 1
    return groups, searches


def load(path: Path):
    rows = [json.loads(l) for l in path.read_text(encoding="utf8").splitlines() if l.strip()]
    local = path.with_name(path.stem + ".local")
    calls = {}
    for r in rows[1:]:
        d = json.loads((local / f"{r['trial']}.json").read_text(encoding="utf8"))
        calls[r["trial"]] = d["calls"]
        r["groupsRun"], r["searchesRun"] = lookups_of(d["history"])
    return rows[0], rows[1:], calls


def name(path: Path) -> str:
    return path.stem.split("-", 4)[4]


key = json.loads((Path(__file__).resolve().parent.parent / "tasks" / "real-key.json").read_text(encoding="utf8"))
credited = {task: {tool for step in steps for tool in step["tools"]} for task, steps in key.items()}
multi = {t["id"] for t in json.loads((Path(__file__).resolve().parent.parent / "tasks" / "real-tasks.json").read_text(encoding="utf8")) if t["kind"] == "multi"}
runs = [(Path(p), *load(Path(p))) for p in sys.argv[1:]]

print("| Run | One-message tasks passed | Conversations passed | Key steps done | Requests per trial | Input tokens per trial | Cost per trial | Total cost | Stopped at the iteration cap |")
print("| :-- | --: | --: | --: | --: | --: | --: | --: | --: |")
for path, header, trials, calls in runs:
    single = [t for t in trials if t["id"] not in multi]
    conv = [t for t in trials if t["id"] in multi]
    steps = sum(sum(t["steps"]) for t in trials) / sum(len(t["steps"]) for t in trials)
    print(f"| {name(path)} | {sum(t['pass'] for t in single)}/{len(single)} | {sum(t['pass'] for t in conv)}/{len(conv)} | {steps:.0%} | {st.mean(t['requests'] for t in trials):.1f} | {st.mean(t['inputTokens'] for t in trials):,.0f} | ${st.mean(t['usd'] for t in trials):.4f} | ${sum(t['usd'] for t in trials):.2f} | {sum(t['stop'] == 'maxIterations' for t in trials)} |")

print()
print("| Run | Lookups per trial | Lookup spread | Same groups in every sample | Tool overlap | Request spread | Read-back 404s | Other 4xx | Calls outside the key |")
print("| :-- | --: | --: | --: | --: | --: | --: | --: | --: |")
for path, header, trials, calls in runs:
    by = collections.defaultdict(list)
    for t in trials:
        by[t["id"]].append(t)
    lookups = lambda t: len(t["groupsRun"]) + t["searchesRun"]
    spread = st.mean(st.pstdev([lookups(t) for t in ts]) for ts in by.values())
    req_spread = st.mean(st.pstdev([t["requests"] for t in ts]) for ts in by.values())
    overlap = st.mean(jaccard({c["tool"] for c in a["tools"]}, {c["tool"] for c in b["tools"]}) for ts in by.values() for a, b in itertools.combinations(ts, 2))
    groups_arm = any(t["groupsRun"] for t in trials)
    same = f"{sum(len({tuple(sorted(set(t['groupsRun']))) for t in ts}) == 1 for ts in by.values())}/{len(by)}" if groups_arm else "n/a"
    errors = [c for t in trials for c in calls[t["trial"]] if 400 <= c["status"] < 500]
    read_back = sum(1 for c in errors if c["tool"] in READ_BACK and c["status"] == 404)
    print(f"| {name(path)} | {st.mean(lookups(t) for t in trials):.1f} | {spread:.2f} | {same} | {overlap:.2f} | {req_spread:.2f} | {read_back} | {len(errors) - read_back} | {sum(1 for t in trials for c in calls[t['trial']] if c['tool'] not in credited[t['id']])} |")

# Arms compared task by task within a model: passes per task in one arm minus the other, summed over tasks, with a
# 95% interval from 5,000 resamples of the tasks. Same seeded generator as scripts/bookshelf-run.ts.
print()
print("| Model | Arms | Tasks better, worse, tied | Difference in passes | 95% interval |")
print("| :-- | :-- | :-- | --: | :-- |")
by_model = collections.defaultdict(list)
for path, header, trials, calls in runs:
    by_model[header["model"]].append((name(path), trials))
for model, arms in by_model.items():
    for (a, ta), (b, tb) in itertools.combinations(arms, 2):
        pa, pb = collections.Counter(t["id"] for t in ta if t["pass"]), collections.Counter(t["id"] for t in tb if t["pass"])
        diffs = [pa[i] - pb[i] for i in sorted({t["id"] for t in ta} & {t["id"] for t in tb})]
        state = 1

        def random() -> float:
            global state
            state = (state * 1103515245 + 12345) % 2147483648
            return state / 2147483648

        sums = sorted(sum(diffs[int(random() * len(diffs))] for _ in diffs) for _ in range(5000))
        print(f"| {model} | {a} minus {b} | {sum(d > 0 for d in diffs)}, {sum(d < 0 for d in diffs)}, {sum(d == 0 for d in diffs)} | {sum(diffs)} | {sums[125]} to {sums[4874]} |")

print()
print("Failed trials, with the first turn whose checks failed (\"final\" when only the end-of-conversation checks failed):")
print()
for path, header, trials, calls in runs:
    fails = []
    for t in trials:
        if t["pass"]:
            continue
        turn = next((f"turn {c['turn'] + 1}" for c in t["turnChecks"] if not c["pass"]), "final")
        failed = [c["name"] for c in t.get("checks", []) if not c["pass"] and not c.get("soft")]
        fails.append(f"{t['id']} s{t['sample']} ({turn if t['id'] in multi else 'single'}; failed: {', '.join(failed) or 'turn checks only'})")
    print(f"- {name(path)}: {'; '.join(fails) or 'none'}")

rescored = [f"{name(path)} {t['id']} s{t['sample']}: {t['rescored']['check']} {t['rescored']['from']} to {t['rescored']['to']}, {t['rescored']['reason']}" for path, _, trials, _ in runs for t in trials if t.get("rescored")]
if rescored:
    print()
    print("Rescored after the run:")
    print()
    for line in rescored:
        print(f"- {line}")

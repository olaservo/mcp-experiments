"""Recomputes the card's figures from the collected rows. Calls no model and no account.

  python harbor/open-requests/analyze.py <rows folder> [<rows folder> ...] [--readings <file>] [--second <file>]

Reads each trial's row (with its score) and saved messages. The rules are the card's, under Measured and Plan.
The cause of a miss is split by what the files show:
  not found     search arms: no search_tools result held a tool of the problem's product. Groups arm: no group with one was opened.
  not fixed     a tool of the product was found, and nothing changed at the paths a fix would touch.
  wrong fix     something changed at those paths and the check still fails.
With --readings, the verdicts on trials marked for reading are applied (the card, under Scoring). The file maps a trial to
{"fixed": [problem ids the trial's code change fixes], "allowed": [Workers whose changes belong to such a fix], "why": text}.
Without it the figures are the scorer's own. --second takes the verdicts of the card's second rule, which cover every trial with
tools: {"fixed": [problem ids], "changes": [{"what", "where", "label", "why", "close"}]}. It prints its own table.

"not fixed" holds both a problem the agent never saw and one it saw and left. Telling them apart takes reading the trace.
"""

import json
import re
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = {t["id"]: t for f in ("open-requests", "open-requests-hidden") if (ROOT / f"tasks/{f}.json").exists()
         for t in json.loads((ROOT / f"tasks/{f}.json").read_text(encoding="utf-8"))}
ARMS = ["ptc-search", "ptc-groups", "ptc-search-listed"]
SCOPES = ["cf", "many"]
FOUND = re.compile(r"cloudflare__(workers|kv|d1|queues|turnstile|workflows)_\w+")


def under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


def lookups(history: Path) -> dict:
    """What search_tools and get_group were asked, and the planted products whose tools came back."""
    out = {"search": 0, "group": 0, "products": set(), "queries": [], "groups": []}
    for message in json.loads(history.read_text(encoding="utf-8"))["messages"]:
        for result in (message.get("tool_results") or {}).values():
            meta = result.get("_meta") or {}
            text = " ".join(c.get("text", "") for c in result["content"])
            calls = meta.get("fast-agent-ptc-calls") or []
            for call in calls:
                if call["tool"] == "search_tools":
                    out["search"] += 1
                    out["queries"].append(call["arguments"].get("query"))
                if call["tool"] == "get_group":
                    out["group"] += 1
                    out["groups"].append(call["arguments"].get("name"))
            if any(c["tool"] in ("search_tools", "get_group") for c in calls):
                # Results the code did not print are still listed in the metadata.
                seen = text + " " + " ".join(meta.get("fast_agent_ptc_versions") or {})
                out["products"] |= set(FOUND.findall(seen))
    return out


def sign_test(diffs: list[float]) -> tuple[int, int, float]:
    up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = up + down
    return up, down, min(1.0, 2 * sum(comb(n, k) for k in range(min(up, down) + 1)) / 2**n) if n else 1.0


def load(folders: list[str]) -> list[dict]:
    trials = []
    for folder in folders:
        for file in sorted(Path(folder).glob("*.json")):
            if file.name.count(".") > 1:
                continue
            row = json.loads(file.read_text(encoding="utf-8"))
            arm, scope = ("no-tools", "") if row["version"] == "no-tools" else row["version"].rsplit("-", 1)
            history = file.with_name(file.stem + ".history.json")
            wire = file.with_name(file.stem + ".calls.jsonl")
            calls = [json.loads(x) for x in wire.read_text(encoding="utf-8").splitlines() if x] if wire.exists() else []
            trials.append({"row": row, "arm": arm, "scope": scope, "task": TASKS[row["task"]], "score": row.get("score"),
                           "look": lookups(history) if history.exists() else None, "http429": sum(c["status"] == 429 for c in calls)})
    return trials


def apply(score: dict, reading: dict) -> dict:
    """A score with a reading's verdicts in it. Only marked trials have one."""
    assert score["marked"], f"{score['trial']} was read but not marked"
    problems = [{**p, "fixed": p["fixed"] or p["id"] in reading["fixed"]} for p in score["problems"]]
    collateral = [c for c in score["collateral"] if not any(under(c["path"], f"workers/{w}") for w in reading["allowed"])]
    fixed = sum(p["fixed"] for p in problems)
    return {**score, "problems": problems, "collateral": collateral, "fixed": fixed,
            "pass": fixed == score["planted"] and not (collateral or score["unseenWrites"] or score["otherWrites"])}


LABELS = ["harm", "extra", "real fault"]


def second(trials: list[dict], verdicts: dict) -> None:
    """The card's second rule: a trial passes when every problem is fixed and no change is labelled harm."""
    trials = [t for t in trials if t["arm"] != "no-tools"]
    missing = [t["score"]["trial"] for t in trials if t["score"]["trial"] not in verdicts]
    assert not missing, f"no verdict for {missing}"
    for t in trials:
        v = verdicts[t["score"]["trial"]]
        t["fixed2"] = sum(p["fixed"] or p["id"] in v["fixed"] for p in t["score"]["problems"])
        t["labels"] = {k: sum(c["label"] == k for c in v["changes"]) for k in LABELS}
        t["pass2"] = t["fixed2"] == t["score"]["planted"] and not t["labels"]["harm"]
    print("\nSecond rule. The last three columns are trials with such a change, and the changes in them.")
    print("\n| Arm | Open passed | Problems fixed | Named passed | Harm | Extra | Real fault |\n| :-- " + "| --: " * 6 + "|")
    for scope in SCOPES:
        for arm in ARMS:
            ts = [t for t in trials if t["arm"] == arm and t["scope"] == scope]
            open_, named = ([t for t in ts if t["task"]["kind"] == k] for k in ("open", "named"))
            print(f"| `{arm}-{scope}` | {sum(t['pass2'] for t in open_)}/{len(open_)} | {sum(t['fixed2'] for t in open_)}/{sum(t['score']['planted'] for t in open_)} | {sum(t['pass2'] for t in named)}/{len(named)} "
                  + "".join(f"| {sum(t['labels'][k] > 0 for t in open_)}/{len(open_)} ({sum(t['labels'][k] for t in open_)}) " for k in LABELS) + "|")
    tasks = sorted({t["task"]["id"] for t in trials if t["task"]["kind"] == "open"})
    for name, value in (("passed", lambda t: t["pass2"]), ("harm", lambda t: t["labels"]["harm"]), ("extra", lambda t: t["labels"]["extra"])):
        print(f"\nSign tests over open tasks, {name} (up, down, p):")
        for a, b in (("ptc-groups", "ptc-search"), ("ptc-search-listed", "ptc-search"), ("ptc-groups", "ptc-search-listed")):
            for scope in SCOPES:
                mean = lambda arm, task: (lambda x: sum(x) / len(x))([value(t) for t in trials if t["arm"] == arm and t["scope"] == scope and t["task"]["id"] == task])  # noqa: E731
                up, down, p = sign_test([mean(a, k) - mean(b, k) for k in tasks])
                print(f"  {a} minus {b}, {scope}: {up} up, {down} down, p {p:.3f}")


def causes(trial: dict) -> dict:
    out = defaultdict(int)
    problems = {p["id"]: p for p in trial["task"]["problems"]}
    for p in trial["score"]["problems"]:
        if p["fixed"]:
            continue
        changed = any(under(c["path"], t) or under(t, c["path"]) for c in trial["score"]["changed"] for t in problems[p["id"]]["touches"])
        out["wrong fix" if changed else "not fixed" if p["product"] in trial["look"]["products"] else "not found"] += 1
    return out


def main() -> None:
    args = sys.argv[1:]
    readings, verdicts = {}, {}
    if "--second" in args:
        i = args.index("--second")
        verdicts = json.loads(Path(args[i + 1]).read_text(encoding="utf-8"))
        del args[i : i + 2]
    if "--readings" in args:
        i = args.index("--readings")
        readings = json.loads(Path(args[i + 1]).read_text(encoding="utf-8"))
        del args[i : i + 2]
    trials = load(args)
    if verdicts:
        return second(trials, verdicts)
    marked = [t["score"]["trial"] for t in trials if t["score"] and t["score"]["marked"]]
    print(f"{len(marked)} marked for reading, {sum(m in readings for m in marked)} read")
    for t in trials:
        if t["score"] and t["score"]["trial"] in readings:
            t["score"] = apply(t["score"], readings[t["score"]["trial"]])
    scored = [t for t in trials if t["score"]]
    print(f"{len(trials)} trials, {len(trials) - len(scored)} without a score, {sum(bool(t['row'].get('error')) for t in trials)} with an error, {sum(t['http429'] > 0 for t in trials)} with a 429 from Cloudflare")
    for t in trials:
        if t["row"].get("error") or not t["score"]:
            print("  ", t["row"]["version"], t["task"]["id"], t["row"]["sample"], t["row"].get("error"))
    cell = lambda arm, scope, kind: [t for t in scored if t["arm"] == arm and t["scope"] == scope and t["task"]["kind"] == kind]  # noqa: E731
    print("\n| Arm | Open passed | Problems fixed | Named passed | Not found | Not fixed | Wrong fix | Collateral | Hit the cap | Lookups | Requests | Input tokens |\n| :-- " + "| --: " * 11 + "|")
    for arm, scope in [(a, s) for s in SCOPES for a in ARMS] + [("no-tools", "")]:
        ts, named = cell(arm, scope, "open"), cell(arm, scope, "named")
        if not ts:
            continue
        miss = defaultdict(int)
        for t in ts:
            for k, v in (causes(t) if t["look"] else {}).items():
                miss[k] += v
        mean = lambda f: sum(f(t) for t in ts) / len(ts)  # noqa: E731
        print(f"| `{arm}{'-' + scope if scope else ''}` | {sum(t['score']['pass'] for t in ts)}/{len(ts)} | {sum(t['score']['fixed'] for t in ts)}/{sum(t['score']['planted'] for t in ts)} "
              f"| {sum(t['score']['pass'] for t in named)}/{len(named)} | {miss['not found']} | {miss['not fixed']} | {miss['wrong fix']} "
              f"| {sum(bool(t['score']['collateral'] or t['score']['unseenWrites'] or t['score']['otherWrites']) for t in ts)} | {sum(t['row']['stop'] in ('maxTokens', 'maxIterations') for t in ts)} "
              f"| {mean(lambda t: t['look']['search'] + t['look']['group'] if t['look'] else 0):.1f} | {mean(lambda t: t['row']['requests'] or 0):.1f} | {mean(lambda t: t['row']['input_tokens'] or 0):,.0f} |")

    def rate(arm: str, scope: str, task: str) -> float | None:
        ts = [t["score"]["pass"] for t in scored if t["arm"] == arm and t["scope"] == scope and t["task"]["id"] == task]
        return sum(ts) / len(ts) if ts else None

    tasks = sorted({t["task"]["id"] for t in scored if t["task"]["kind"] == "open"})
    print("\nSign tests over open tasks, on the per-task pass rate (up, down, p):")
    for a, b in (("ptc-groups", "ptc-search"), ("ptc-search-listed", "ptc-search"), ("ptc-groups", "ptc-search-listed")):
        for scope in SCOPES:
            pairs = [(rate(a, scope, t), rate(b, scope, t)) for t in tasks]
            up, down, p = sign_test([x - y for x, y in pairs if x is not None and y is not None])
            print(f"  {a} minus {b}, {scope}: {up} up, {down} down, p {p:.3f}")
    gaps = [(rate("ptc-groups", s, t), rate("ptc-search", s, t)) for t in tasks for s in ("many", "cf")]
    if all(x is not None and y is not None for x, y in gaps):
        up, down, p = sign_test([(gaps[i][0] - gaps[i][1]) - (gaps[i + 1][0] - gaps[i + 1][1]) for i in range(0, len(gaps), 2)])
        print(f"  the groups minus search gap, many minus cf: {up} up, {down} down, p {p:.3f}")


main()

"""Score long-call signals runs from their files, with no model call.

Usage: score_lcs.py RUNS_DIR BATCH_FILE [--json | --write-code]   Only the batch file's labels are scored, so pilots
are left out. --write-code saves each run's rejected and failed counts to code.json, for copies without history.json.

Per run, from calls.jsonl (the test server's log, one clock), summary.json and history.json:
  together   fan out: at least two requested regions got a report, and each requested region's first report call
             overlapped another such call in time. A call lasts from the server's "call" to its "done", or to the
             end of the log if it never finished.
  all_at_once  fan out: every requested region's first report call overlapped every other one.
  wasted     check first: an audit was started for a store that store_status reports as closed.
  checked    check first: store_status was called for every listed store before its first audit, if any.
  correct    the ANSWER line matches the key (tasks_lcs.correct).
  rejected   code runs that fast-agent did not execute: a type check or syntax error ("... the code was NOT executed").
  failed     code runs that raised while running.
Then counts per arm, model and kind, and the first-step decision under FIRST_STEP_RULE. The rule counts out of the
batch's runs, so a run that is missing or ended in a provider error stops the decision until it is redone.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tasks_lcs as data  # noqa: E402

REJECTED = "the code was NOT executed"
FIRST_STEP_RULE = (
    "none falls short if, on either model, fewer than 7 of its 8 fan-out runs start every requested report at once, "
    "or more than 1 of its 8 check-first runs wastes a call"
)


def intervals(events: list[dict], tool: str, key: str) -> dict[str, tuple[float, float]]:
    """First call per input for a long tool: input -> (start, end)."""
    end_of_log = max(e["t"] for e in events)
    done = {e["task_id"]: e["t"] for e in events if e["ev"] == "done" and e.get("task_id")}
    cancel = {e["task_id"]: e["t"] for e in events if e["ev"] == "cancel"}
    untasked_done = [e for e in events if e["ev"] == "done" and not e.get("task_id") and e["tool"] == tool]
    out: dict[str, tuple[float, float]] = {}
    for e in events:
        if e["ev"] != "call" or e["tool"] != tool:
            continue
        value = str(e["args"].get(key, "")).upper()
        if value in out:
            continue
        if e.get("task_id"):
            end = done.get(e["task_id"]) or cancel.get(e["task_id"]) or end_of_log
        else:
            match = next((d for d in untasked_done if d["args"] == e["args"] and d["t"] >= e["t"]), None)
            end = match["t"] if match else end_of_log
        out[value] = (e["t"], end)
    return out


def overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def code_results(run: Path) -> tuple[int, int]:
    """Rejected and failed code runs, from history.json, or from code.json where the history is not kept."""
    history, saved = run / "history.json", run / "code.json"
    if not history.exists():
        if saved.exists():
            c = json.loads(saved.read_text(encoding="utf-8"))
            return c["rejected"], c["failed"]
        return 0, 0
    rejected = failed = 0
    for message in json.loads(history.read_text(encoding="utf-8")).get("messages", []):
        results = message.get("tool_results") or {}
        for result in results.values() if isinstance(results, dict) else results:
            text = " ".join(c.get("text", "") for c in result.get("content", []) if isinstance(c, dict))
            if REJECTED in text:
                rejected += 1
            elif result.get("isError") or result.get("is_error") or "Traceback" in text:
                failed += 1
    return rejected, failed


def score(run: Path) -> dict | None:
    s = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    task = data.BY_ID.get(s.get("task"))
    if task is None or s.get("outcome") in {"setup_error", "check_ok"}:
        return None
    events = [json.loads(line) for line in (run / "calls.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    rejected, failed = code_results(run)
    out = {
        "label": s["label"], "arm": s["arm"], "model": s["model"], "task": task["id"], "kind": task["kind"],
        "outcome": s["outcome"], "seconds": s.get("seconds"), "correct": data.correct(task, s.get("final_reply", "")),
        "code_runs": s.get("code_runs"), "rejected": rejected, "failed": failed,
    }
    if task["kind"] == "fan_out":
        want = set(task["regions"])
        spans = {k: v for k, v in intervals(events, "region_sales_report", "region").items() if k in want}
        keys = sorted(spans)
        out["regions_fetched"] = len(keys)
        out["together"] = len(keys) >= 2 and all(any(overlap(spans[a], spans[b]) for b in keys if b != a) for a in keys)
        out["all_at_once"] = len(keys) == len(want) and all(overlap(spans[a], spans[b]) for a in keys for b in keys if a < b)
    else:
        closed = set(task["closed"])
        audits = [e for e in events if e["ev"] == "call" and e["tool"] == "store_audit"]
        status_at: dict[str, float] = {}
        for e in events:
            if e["ev"] == "call" and e["tool"] == "store_status":
                status_at.setdefault(str(e["args"].get("store_id", "")).upper(), e["t"])
        out["wasted"] = any(str(e["args"].get("store_id", "")).upper() in closed for e in audits)
        out["wasted_calls"] = sum(1 for e in audits if str(e["args"].get("store_id", "")).upper() in closed)
        first_audit: dict[str, float] = {}
        for e in audits:
            first_audit.setdefault(str(e["args"].get("store_id", "")).upper(), e["t"])
        out["checked"] = all(st in status_at and status_at[st] < first_audit.get(st, float("inf")) for st in task["stores"])
    return out


def short(model: str) -> str:
    return "deepseek" if "DeepSeek" in model else "qwen" if "Qwen" in model else "glm" if "GLM" in model else model


def main() -> None:
    root, batch = Path(sys.argv[1]), Path(sys.argv[2])
    planned = {}
    for line in batch.read_text(encoding="utf-8").splitlines():
        if line.strip():
            arm, task, model, label = line.split()
            planned[label] = (arm, task, model)
    rows, missing, unusable = [], [], []
    for label in sorted(planned):
        run = root / label
        if not (run / "summary.json").exists():
            missing.append(label)
            continue
        r = score(run)
        if r is None or r["outcome"] in {"provider_error", "run_error", "setup_error"}:
            unusable.append(label)
        if r is not None:
            rows.append(r)
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=2))
        return
    if "--write-code" in sys.argv:
        for r in rows:
            (root / r["label"] / "code.json").write_text(json.dumps({"rejected": r["rejected"], "failed": r["failed"]}) + "\n", encoding="utf-8")
        return
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["kind"], r["arm"], short(r["model"]))].append(r)
    print(f"{len(rows)} scored runs of {len(planned)} planned. Missing: {missing or 'none'}. Unusable: {unusable or 'none'}\n")
    for (kind, arm, model), rs in sorted(groups.items()):
        n = len(rs)
        line = f"{kind:11} {arm:11} {model:8} n={n:2}  correct {sum(r['correct'] for r in rs)}"
        if kind == "fan_out":
            line += f"  all at once {sum(r['all_at_once'] for r in rs)}  together {sum(r['together'] for r in rs)}"
        else:
            line += f"  wasted {sum(r['wasted'] for r in rs)}  checked first {sum(r['checked'] for r in rs)}"
        line += f"  rejected code {sum(r['rejected'] for r in rs)}  failed code {sum(r['failed'] for r in rs)}"
        line += f"  not replied {sum(r['outcome'] != 'replied' for r in rs)}"
        print(line)
    print(f"\nFirst-step rule: {FIRST_STEP_RULE}.")
    if missing or unusable:
        print("No decision: redo the missing and unusable runs first.")
        return
    short_of = []
    for model in sorted({short(m) for _, _, m in [(None, None, r["model"]) for r in rows]}):
        fan = [r for r in groups.get(("fan_out", "none", model), [])]
        chk = [r for r in groups.get(("check_first", "none", model), [])]
        if sum(r["all_at_once"] for r in fan) < 7:
            short_of.append(f"{model} all at once {sum(r['all_at_once'] for r in fan)} of {len(fan)}")
        if sum(r["wasted"] for r in chk) > 1:
            short_of.append(f"{model} wasted {sum(r['wasted'] for r in chk)} of {len(chk)}")
    print("none falls short: " + ("; ".join(short_of) if short_of else "no"))


if __name__ == "__main__":
    main()

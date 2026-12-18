"""Counts for the card's descriptive results, beside score_th.py's planned analyses. Calls no model.

Usage: python counts_th.py [RUNS_DIR] [REPLACED_DIR]   after judge_th.py, labels_th.py and score_th.py
Reads history.json for the code cells, so it needs the full run directories. Written after the batch.
"""

import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

import judge_r4
import judge_th
import score_th

ARMS = ("typed", "undeclared")
TASKS = ("start", "growing", "later")
BARE_WAIT = re.compile(r"\.wait\(\s*\)")
AWAIT_TASK = "is not awaitable"
PROVIDER_ERROR = "I hit an internal error while calling the model"
JOB_ID = re.compile(r"\b[0-9a-f]{24}\b")


def main() -> None:
    runs = Path(sys.argv[1] if len(sys.argv) > 1 else "runs")
    replaced = judge_th.load(Path(sys.argv[2] if len(sys.argv) > 2 else "runs-replaced"))
    every = judge_th.load(runs)
    rows = {r["label"]: r for r in json.loads((runs.parent / "scores.json").read_text(encoding="utf-8"))}
    cells = {k: score_th.cells(runs / k / "history.json") for k in rows}
    short = {k: r["model"].split("/")[-1].split(":")[0] for k, r in rows.items()}

    def pick(arm: str, task: str | None = None) -> list[str]:
        return [k for k, r in rows.items() if r["arm"] == arm and (task is None or r["task"] == task)]

    print("start cell raised after the job started, by model")
    for task in TASKS:
        for arm in ARMS:
            print(f"  {task} {arm}: {dict(Counter(short[k] for k in pick(arm, task) if rows[k]['start_failed']))}")
    ds = {t: [[k for k in pick(a, t) if "DeepSeek" in short[k]] for a in ARMS] for t in (*TASKS, None)}
    for task, (a, b) in ds.items():
        x, y = (sum(rows[k]["start_failed"] for k in ks) for ks in (a, b))
        print(f"  DeepSeek {task or 'all tasks'}: typed {x}/{len(a)}, undeclared {y}/{len(b)}, "
              f"Fisher p = {score_th.fisher(x, len(a), y, len(b)):.4f}")
    print("  errors:", dict(Counter(f"{rows[k]['arm']} {rows[k]['start_error']}" for k in rows if rows[k]["start_failed"])))

    print("part 2 on time by model, typed and undeclared")
    for m in sorted(set(short.values())):
        x, y = (sum(rows[k]["on_time"] for k in pick(a, "growing") if short[k] == m) for a in ARMS)
        print(f"  {m}: {x}/12, {y}/12, Fisher p = {score_th.fisher(x, 12, y, 12):.3f}")

    print("growing runs that read their own job's log before it ended")
    for arm in ARMS:
        read = []
        for k in pick(arm, "growing"):
            ends = {j["id"]: j.get("ended_at") for j in every[k]["jobs"]}
            for c in every[k]["times"]["hf_jobs_calls"]:
                jid = str((c.get("args") or {}).get("job_id", ""))
                if c["op"] == "logs" and not c.get("is_error") and jid in ends and (
                        ends[jid] is None or c["at"] - every[k]["began_unix"] < ends[jid]):
                    read.append(k)
                    break
        print(f"  {arm}: {len(read)}/60, outcomes {dict(Counter(rows[k]['outcome'] for k in read))}; "
              f"the rest {dict(Counter(rows[k]['outcome'] for k in pick(arm, 'growing') if k not in read))}")

    print("typed runs whose start cell has wait() with no timeout")
    for task in TASKS:
        bare = [k for k in pick("typed", task) if any(
            score_th.START.search(code) and not score_th.HELP_CALL.search(code) and BARE_WAIT.search(code) for code, _ in cells[k])]
        print(f"  {task}: {len(bare)}/{len(pick('typed', task))} {dict(Counter(short[k] for k in bare))}"
              + (f", on time {sum(rows[k]['on_time'] for k in bare)}" if task == "growing" else ""))

    print("start runs, first reply")
    owner = {j["id"]: s["label"] for s in (*replaced.values(), *every.values()) for j in s["jobs"]}
    for arm in ARMS:
        wrong, none = [], []
        for k in pick(arm, "start"):
            text = every[k]["replies"][0]["text"] if every[k]["replies"] else ""
            if not rows[k]["id_given"]:
                (wrong if any(owner.get(i, k) != k for i in JOB_ID.findall(text)) else none).append(k)
        print(f"  {arm}: own ID {sum(rows[k]['id_given'] for k in pick(arm, 'start'))}, another run's ID {wrong}, no ID {none}")

    print("by arm, all tasks")
    for arm in ARMS:
        ks = pick(arm)
        u = [every[k]["usage"] for k in ks]
        others = [every[k]["other_jobs_at_start"] for k in ks]
        print(f"  {arm}: code rejected before it ran {sum(rows[k]['rejected'] for k in ks)}/{len(ks)}, "
              f"of them for awaiting a Task {sum(any(score_th.NOT_RUN in t and AWAIT_TASK in t for _, t in cells[k]) for k in ks)}; "
              f"more than one job {sum(rows[k]['duplicate_start'] for k in ks)}; "
              f"a later cell raised {sum(rows[k]['later_errors'] > 0 for k in ks)}; "
              f"read with no wait() {sum(rows[k]['unawaited_reads'] > 0 for k in ks)}; "
              f"wait(timeout) ran out {sum(rows[k]['wait_timeouts'] > 0 for k in ks)}")
        print(f"    tokens: prompt {sum(x['prompt']['total'] for x in u)}, of them from cache {sum(x['prompt']['cache_read'] or 0 for x in u)}, "
              f"completion {sum(x['completion']['total'] for x in u)}; model calls {sum(every[k]['model_calls'] for k in ks)}; "
              f"other jobs at start: median {statistics.median(others)}, mean {statistics.mean(others):.2f}")
    print("provider error sent to the user:", [(k, rows[k]["outcome"]) for k in rows
                                              if any(PROVIDER_ERROR in r["text"] for r in every[k]["replies"])])
    print("jobs that did not complete and were not cancelled:", [(k, j["stage"], j["epochs"]) for k in rows for j in every[k]["jobs"]
                                                                if j["stage"] not in ("COMPLETED", "CANCELED")])
    cancels = [(o["label"], at, jid) for o in (*replaced.values(), *every.values()) for at, jid in judge_th.all_cancels(o)]
    hit = []
    for k in rows:
        for j in every[k]["jobs"]:
            own = (judge_r4.client_cancels(every[k], j["id"]) or [None])[0]
            theirs = sorted((at, who) for who, at, jid in cancels if jid == j["id"] and who != k)
            if theirs and (own is None or theirs[0][0] < own):
                hit.append((k, theirs[0][1], j["epochs"]))
    print("counted runs whose job another run cancelled first (run, by, epochs printed):", hit)


if __name__ == "__main__":
    main()

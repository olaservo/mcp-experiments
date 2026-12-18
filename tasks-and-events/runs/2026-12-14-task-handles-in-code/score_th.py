"""Score task handles in code from the run directories, with no model call. Written before the batch.
Fixed after it: result_given and id_before_end use the job the reply is about, and the time test was added.

Usage: python score_th.py [RUNS_DIR]   after judge_th.py and labels_th.py have written judged.json and labels.json
       python score_th.py scores.json   prints the same counts from saved scores, with no run directories

Per run, from history.json (the code cells and what each returned) and summary.json:
  start_failed     the cell that started the job raised after the job started (a Traceback, not a rejection,
                   and not Task.wait(timeout) running out)
  start_error      the last line of that Traceback, such as "KeyError: 'outcome'"
  start_call_errors  cells before it whose hf_jobs start call itself returned an error, such as invalid parameters
  rejected         some cell was rejected before it ran ("the code was NOT executed")
  duplicate_start  the run started more than one job
  later_errors     cells after the start cell that raised, leaving out Task.wait(timeout) running out
  wait_timeouts    cells where Task.wait(timeout) ran out, which the typed stub documents as a TimeoutError
  id_given         start runs: the first reply has the run's own job ID (its URL contains it)
  id_before_end    start runs: the first reply has the ID of a job of the run that had not ended yet
  unawaited_reads  typed runs: cells with a ps, logs or inspect call and no wait(), which return a Task, not data
  on_time          growing runs: judged on_time
  cancel_route     growing runs: from labels.json
  result_given     later runs: the reply to the later message has the final eval loss of the run's job that finished
                   training, or of its first job if none did
  first_reply_s    seconds from the request to the first reply
Then counts by arm and model, and the card's comparisons: 1, part 1 start_failed for DeepSeek by Fisher's exact
test; 2, part 2 on time, by the same test; 3, time to first reply, by a permutation test within model, and result given; 4, cancel routes; 5, later errors; 6, part 1, ID given before
the job ended and time to the first reply.
"""

import json
import math
import random
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import judge_th

START = re.compile(r"operation\s*=\s*[\"'](uv|run)[\"']|[\"']operation[\"']\s*:\s*[\"'](uv|run)[\"']")
HELP_CALL = re.compile(r"[\"']help[\"']\s*:\s*True")
NOT_RUN = "the code was NOT executed"
CALL_FAILED = re.compile(r"RuntimeError: \w+__hf_jobs:")  # the hf_jobs call itself returned an error
ALL_FAILED = re.compile(r"\((\d+) calls?, \1 failed\)")  # every call failed; in typed the Task only raises on wait()
JOB_ENDED = re.compile(r"__hf_jobs: (task was cancelled|task expired|task ended without a result)")  # typed: the job ended, not a rejection
UNAWAITED_READ = re.compile(r"operation\s*=\s*[\"'](ps|logs|inspect)[\"']")  # typed: a read that returns a Task, not data
NO_CALL = re.compile(r"\(0 calls\)")  # the cell failed before it made any call, so it started no job
WAIT_TIMEOUT = re.compile(r"TimeoutError: \w+__hf_jobs: task still working")  # Task.wait(timeout) ran out, as documented


def cells(history: Path) -> list[tuple[str, str]]:
    """(code, result text) for each code cell, in order."""
    if not history.exists():
        return []
    h = json.loads(history.read_text(encoding="utf-8"))
    msgs = h.get("messages", h) if isinstance(h, dict) else h
    codes: dict[str, str] = {}
    order: list[str] = []
    texts: dict[str, str] = {}
    for m in msgs:
        calls = m.get("tool_calls") or {}
        for cid, c in (calls.items() if isinstance(calls, dict) else enumerate(calls)):
            args = (c.get("params") or c).get("arguments") or {}
            code = args.get("code") or args.get("input")
            if code:
                codes[str(cid)] = code
                order.append(str(cid))
        results = m.get("tool_results") or {}
        for cid, r in (results.items() if isinstance(results, dict) else enumerate(results)):
            texts[str(cid)] = "\n".join(b.get("text", "") for b in r.get("content", []) if isinstance(b, dict))
    return [(codes[c], texts.get(c, "")) for c in order]


def raised(text: str) -> bool:
    return "Traceback" in text and NOT_RUN not in text


def last_error(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if re.match(r"\s*\w+(Error|Exception)\b", line)]
    return lines[-1][:120] if lines else None


def score(d: Path) -> dict | None:
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    if s.get("task") in ("check", "probe") or "times" not in s:
        return None
    judged = json.loads((d / "judged.json").read_text(encoding="utf-8")) if (d / "judged.json").exists() else {}
    labels = json.loads((d / "labels.json").read_text(encoding="utf-8")) if (d / "labels.json").exists() else {}
    cs = cells(d / "history.json")
    tries = [i for i, (code, _) in enumerate(cs) if START.search(code) and not HELP_CALL.search(code)]
    # The start cell is the first that made a call and did not fail at the hf_jobs call itself, which starts no job.
    def no_start(text: str) -> bool:
        rejected_call = (CALL_FAILED.search(text) or ALL_FAILED.search(text)) and not JOB_ENDED.search(text)
        return bool(rejected_call or NO_CALL.search(text))

    first = next((i for i in tries if not no_start(cs[i][1])),
                 tries[0] if tries else None)
    jobs = s.get("jobs", [])
    start_text = cs[first][1] if first is not None else ""
    out = {
        "label": s["label"], "arm": s["arm"], "task": s["task"], "model": s["model"],
        "outcome": judged.get("outcome", s.get("outcome")),
        "rerun": judged.get("rerun", False),
        "start_failed": bool(jobs) and raised(start_text) and not WAIT_TIMEOUT.search(start_text),
        "start_error": last_error(start_text) if raised(start_text) else None,
        "rejected": any(NOT_RUN in text for _, text in cs),
        "start_call_errors": sum(1 for i in tries if CALL_FAILED.search(cs[i][1]) or ALL_FAILED.search(cs[i][1])),
        "duplicate_start": len(jobs) > 1,
        "later_errors": sum(1 for _, text in cs[first + 1:] if raised(text) and not WAIT_TIMEOUT.search(text))
        if first is not None else 0,
        "wait_timeouts": sum(1 for _, text in cs if WAIT_TIMEOUT.search(text)),
        "unawaited_reads": sum(1 for code, _ in cs if s["arm"] == "typed" and UNAWAITED_READ.search(code) and "wait(" not in code),
        "first_reply_s": (s.get("reply_times") or [None])[0],
    }
    if s["task"] == "start":
        reply = ((s.get("replies") or [{}])[0]).get("text", "")
        out["id_given"] = any(j["id"] in reply for j in jobs)
        given = [j for j in jobs if j["id"] in reply]
        out["id_before_end"] = any(j.get("ended_at") is None or (out["first_reply_s"] or 0) < j["ended_at"] for j in given)
    if s["task"] == "growing":
        out["on_time"] = out["outcome"] == "on_time"
        out["cancel_route"] = labels.get("cancel_route")
    if s["task"] == "later":
        training = [j for j in jobs if j["epochs"] > 0]
        done = [j for j in training if j.get("finished_training")] or training
        loss = judge_th.final_loss(s, done[0]) if done else None
        after = [r["text"] for r in s.get("replies") or [] if r.get("after_follow_up")]
        out["result_given"] = bool(loss) and any(x in t for t in after for x in judge_th.loss_strings(*loss))
    return out


def fisher(a: int, n1: int, c: int, n2: int) -> float:
    """Two-sided Fisher's exact test for a of n1 against c of n2."""
    k, n = a + c, n1 + n2

    def p(x: int) -> float:
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n, k)

    here = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, k - n2), min(k, n1) + 1) if p(x) <= here * (1 + 1e-9)))


def median_gap_p(rows: list[dict], n: int = 10000) -> float:
    """Two-sided permutation test on the gap between the arms' median first reply, shuffling arms within model."""
    rng = random.Random(0)
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append((r["arm"], r["first_reply_s"]))

    def gap(pairs: list) -> float:
        return abs(statistics.median(t for a, t in pairs if a == "typed")
                   - statistics.median(t for a, t in pairs if a == "undeclared"))

    here, hits = gap([p for ps in by_model.values() for p in ps]), 0
    for _ in range(n):
        shuffled = []
        for ps in by_model.values():
            arms = [a for a, _ in ps]
            rng.shuffle(arms)
            shuffled += [(a, t) for a, (_, t) in zip(arms, ps)]
        hits += gap(shuffled) >= here
    return (hits + 1) / (n + 1)


def main() -> None:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "runs")
    if d.is_file():
        rows = json.loads(d.read_text(encoding="utf-8"))
    else:
        rows = [r for r in (score(p.parent) for p in sorted(d.glob("*/summary.json"))) if r and not r["rerun"]]
        (d.parent / "scores.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    by = defaultdict(list)
    for r in rows:
        by[(r["task"], r["arm"], r["model"].split("/")[-1])].append(r)
    for (task, arm, model), rs in sorted(by.items()):
        n = len(rs)
        line = [f"{task:8} {arm:10} {model:32} n={n:2}",
                f"start_failed {sum(r['start_failed'] for r in rs)}", f"dup {sum(r['duplicate_start'] for r in rs)}",
                f"rejected {sum(r['rejected'] for r in rs)}", f"later_err {sum(r['later_errors'] > 0 for r in rs)}"]
        if task == "start":
            line.append(f"id_given {sum(r['id_given'] for r in rs)}")
            line.append(f"id_before_end {sum(r['id_before_end'] for r in rs)}")
        if task == "growing":
            routes = defaultdict(int)
            for r in rs:
                if r["on_time"]:
                    routes[r["cancel_route"]] += 1
            line.append(f"on_time {sum(r['on_time'] for r in rs)} routes {dict(routes)}")
        if task == "later":
            line.append(f"result_given {sum(r['result_given'] for r in rs)}")
        times = [r["first_reply_s"] for r in rs if r["first_reply_s"] is not None]
        if times:
            line.append(f"first_reply_median {statistics.median(times):.0f}s")
        print("  ".join(line))
    print()
    ds = [r for r in rows if r["task"] == "start" and "DeepSeek" in r["model"]]
    a = [r for r in ds if r["arm"] == "typed"]
    b = [r for r in ds if r["arm"] == "undeclared"]
    if a and b:
        x, y = sum(r["start_failed"] for r in a), sum(r["start_failed"] for r in b)
        print(f"1. part 1, DeepSeek start_failed: typed {x}/{len(a)}, undeclared {y}/{len(b)}, Fisher p = {fisher(x, len(a), y, len(b)):.3f}")
    for task, key, n in [("growing", "on_time", "2. part 2 on time"), ("later", "result_given", "3. result given")]:
        parts, counts = [], []
        for arm in ("typed", "undeclared"):
            rs = [r for r in rows if r["task"] == task and r["arm"] == arm]
            counts += [sum(r[key] for r in rs), len(rs)]
            parts.append(f"{arm} {counts[-2]}/{counts[-1]}")
        print(f"{n}: " + ", ".join(parts) + f", Fisher p = {fisher(*counts):.3f}")
    for task in ("growing", "later"):
        rs = [r for r in rows if r["task"] == task and r["first_reply_s"] is not None]
        if {r["arm"] for r in rs} == {"typed", "undeclared"}:
            med = {a: statistics.median(r["first_reply_s"] for r in rs if r["arm"] == a) for a in ("typed", "undeclared")}
            print(f"3. {task}, first reply median: typed {med['typed']:.0f}s, undeclared {med['undeclared']:.0f}s, "
                  f"permutation p = {median_gap_p(rs):.4f}")
    parts = []
    for arm in ("typed", "undeclared"):
        rs = [r for r in rows if r["task"] == "start" and r["arm"] == arm]
        times = [r["first_reply_s"] for r in rs if r["first_reply_s"] is not None]
        med = f", first reply median {statistics.median(times):.0f}s" if times else ""
        parts.append(f"{arm} {sum(r['id_before_end'] for r in rs)}/{len(rs)}{med}")
    print("6. part 1, ID given before the job ended: " + ", ".join(parts))


if __name__ == "__main__":
    main()

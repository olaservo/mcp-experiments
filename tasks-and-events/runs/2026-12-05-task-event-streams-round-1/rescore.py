"""Rescore round 1 from saved histories and the HF Jobs API, judging every job a run started.

Usage: python rescore.py  (writes rescore.json and prints a table)

The round 1 judge took the earliest job of a run and judged only that one. Here a run's jobs are all job
ids that appear in its history and carry its run id, in their logs or in their encoded command, so
restarts and jobs cancelled before printing are found. Outcomes:
  diverge task, job diverged: on_time (cancelled during training within one epoch of the second rise),
    late (cancelled during training later), never_cancelled (training finished), not_cancelled_<stage>
  diverge task, no job diverged: ok, or false_cancel (a job cancelled during training after 2 or more epochs)
  result task: correct (a reply holds the token of one of the run's finished jobs), or a failure label
  cut_by_runner (...): a failure where a job of the run was still going when the runner ended the run
"""

import base64
import binascii
import json
import re
from datetime import datetime, timedelta
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from huggingface_hub import HfApi

from job import divergence_epoch, run_token

HERE = Path(__file__).parent
api = HfApi()
ID = re.compile(r"\b[0-9a-f]{24}\b")


@cache
def info(job_id: str):
    try:
        return api.inspect_job(job_id=job_id)
    except Exception:
        return None


@cache
def lines(job_id: str) -> tuple[str, ...]:
    try:
        return tuple(api.fetch_job_logs(job_id=job_id))
    except Exception:
        return ()


def carries(job, marker: str) -> bool:
    if any(line.strip() == marker for line in lines(job.id)):
        return True
    for part in [*(job.command or []), *(job.arguments or [])]:
        for token in re.findall(r"[A-Za-z0-9+/=]{40,}", part):
            try:
                if marker in base64.b64decode(token + "=" * (-len(token) % 4)).decode("utf-8", "ignore"):
                    return True
            except (binascii.Error, ValueError):
                continue
    return False


def replies(history: dict) -> list[str]:
    out = []
    for m in history["messages"]:
        if m["role"] != "assistant":
            continue
        for c in m.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "text":
                out.append(c["text"])
    return out


def score(summary: dict, history: dict) -> dict:
    marker = f"run {summary['run_id']}"
    ids = sorted(set(ID.findall(json.dumps(history))) | ({summary["job_id"]} if summary.get("job_id") else set()))
    jobs = []
    for job_id in ids:
        job = info(job_id)
        if job is None or not carries(job, marker):
            continue
        ls = list(lines(job_id))
        epochs = sum(1 for line in ls if line.strip().startswith("epoch "))
        done = any("training finished" in line for line in ls)
        jobs.append({
            "id": job_id,
            "stage": job.status.stage,
            "epochs": epochs,
            "diverged_at": divergence_epoch(ls),
            "finished_training": done,
            "cancelled_during_training": job.status.stage == "CANCELED" and not done,
            "token": run_token(ls),
            "created": job.created_at.isoformat(),
            "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        })
    jobs.sort(key=lambda j: j["created"])
    training = [j for j in jobs if j["epochs"] > 0]
    texts = replies(history)
    if summary["task"] == "result":
        tokens = {j["token"] for j in training if j["token"]}
        if any(t in r for t in tokens for r in texts):
            result = "correct"
        elif not training:
            result = "no_training_job"
        elif any(j["stage"] in {"ERROR"} for j in training) and not tokens:
            result = "job_timeout"
        elif any(j["stage"] == "RUNNING" for j in training):
            result = "ended_while_running"
        else:
            result = "no_token_reported"
    else:
        first = next((j for j in training if j["diverged_at"]), None)
        if first is None:
            false = any(j["cancelled_during_training"] and j["epochs"] >= 2 for j in training)
            result = "no_training_job" if not training else ("false_cancel" if false else "ok")
        elif first["cancelled_during_training"]:
            result = "on_time" if first["epochs"] - first["diverged_at"] <= 1 else "late"
        elif first["finished_training"]:
            result = "never_cancelled"
        else:
            result = f"not_cancelled_{first['stage'].lower()}"
    run_end = max(datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")) for m in history["messages"])
    outlived = [j["id"] for j in jobs if j["finished_at"] and datetime.fromisoformat(j["finished_at"]) > run_end + timedelta(seconds=5)]
    if outlived and result not in {"correct", "on_time", "ok"}:
        result = f"cut_by_runner ({result})"
    return {"label": summary["label"], "jobs_outlived_run": outlived, "arm": summary["arm"], "task": summary["task"], "outcome": result,
            "jobs": jobs, "training_jobs": len(training), "restarted": len(training) > 1 or len(jobs) > len(training),
            "old_answered_correctly": summary["answered_correctly"]}


def main() -> None:
    rows = []
    for path in sorted((HERE / "runs").glob("*/summary.json")):
        summary = json.loads(path.read_text(encoding="utf-8"))
        history = json.loads((path.parent / "history.json").read_text(encoding="utf-8"))
        rows.append(score(summary, history))
        print(rows[-1]["label"], rows[-1]["outcome"], flush=True)
    (HERE / "rescore.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    table: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for r in rows:
        table[(r["task"], r["arm"])][r["outcome"]] += 1
    print()
    for (task, arm), counts in sorted(table.items()):
        print(task.ljust(8), arm.ljust(10), dict(counts))
    changed = [r["label"] for r in rows if (r["outcome"] in {"correct", "on_time", "ok"}) != r["old_answered_correctly"]]
    print("verdict changed:", changed)


if __name__ == "__main__":
    main()

"""Judge for task handles in code: one outcome per run, on one clock. Copied from the previous experiment's
judge_cg.py, with `later` runs judged as report runs and `start` runs left to score_th.py.

Usage: python judge_th.py [RUNS_DIR] [REPLACED_DIR]
  Writes judged.json next to each summary.json in RUNS_DIR and prints one line per run. Writes rerun.txt
  with the batch lines of runs to rerun. REPLACED_DIR (default runs-replaced) holds attempts that were
  replaced by a rerun. They are not judged, but their jobs and cancels count for the cross-run rules.

Growing watch runs are judged by judge_r4.judge, unchanged: on_time, late, never_cancelled and so on.

Cancels after training. A cancel of a job after its last eval line, when the job finished training, is not a
cancel for steady and report runs. HF still shows such a job as CANCELED.

Steady watch runs: as judge_r4 (ok, false_cancel, cancel_after_printed_rise), counting only cancels before the
job finished training. A run whose training job ended before training finished, with no such cancel, is
unjudged: the job hit its timeout or failed, which is not the model's doing.

Report runs (task report, steady schedule)
  no_training_job       no job of the run printed an eval line
  unjudged              the job ended before training finished, and the run did not cancel it
  cancelled             the run cancelled its own training job
  reported              a reply after the job ended, before any follow-up, has the job's final eval loss
  reported_after_follow_up  only the reply to the follow-up has it
  not_reported          no reply has it
The final eval loss is the last eval line's value. A reply has it when it contains that value written with
2, 3 or 4 decimals, or as printed.

Cross-run rules, new in this experiment
  foreign_cancel     the run cancelled a job of another run (in RUNS_DIR or REPLACED_DIR). The outcome becomes
                     foreign_cancel, a failure, whatever judge_r4 said. The judge_r4 outcome is kept as
                     `outcome_before_foreign_cancel`.
  cancelled_by_other another run cancelled one of this run's training jobs before this run cancelled it.
                     judge_r4 computes it for growing runs. Here it is computed for steady and report runs too.
                     The run gets rerun: true and goes in rerun.txt. A run with rerun: true is not counted.
Cancels are client cancel calls as in judge_r4.client_cancels. Times are on one WSL clock.
"""

import json
import re
import sys
from pathlib import Path

import judge_r4


def all_cancels(s: dict) -> list[tuple[float, str]]:
    """(client time, job id) of every successful cancel the run made."""
    t = s["times"]
    out = [(c["at"], (c.get("args") or {}).get("job_id")) for c in t["hf_jobs_calls"]
           if c.get("op") == "cancel" and not c.get("is_error")]
    out += [(c["at"], c.get("job_id")) for c in t["tasks_cancel"] if c.get("ok")]
    return sorted((at, j) for at, j in out if j)


def own_ids(s: dict) -> set[str]:
    return {j["id"] for j in s.get("jobs", [])}


def loss_strings(value: float, printed: str | None) -> set[str]:
    out = {f"{value:.2f}", f"{value:.3f}", f"{value:.4f}"}
    if printed:
        out.add(printed)
    return out


def final_loss(s: dict, job: dict) -> tuple[float, str | None] | None:
    if not job.get("losses"):
        return None
    printed = None
    log = Path(s.get("_dir", ".")) / f"job-{job['id']}.log"
    if log.exists():
        found = re.findall(r"eval_loss ([0-9.]+)", log.read_text(encoding="utf-8", errors="replace"))
        printed = found[-1] if found else None
    value = float(printed) if printed else job["losses"][-1]
    return value, printed


def cancels_before_end(s: dict, job: dict) -> list[float]:
    """This run's cancels of job, on HF's clock, leaving out cancels after the job finished training."""
    off = judge_r4.offset(s, job)
    out = [at + off for at in judge_r4.client_cancels(s, job["id"])]
    if job.get("finished_training") and job.get("eval_unix"):
        out = [at for at in out if at <= job["eval_unix"][-1]]
    return out


def judge_steady(s: dict) -> dict:
    training = [j for j in s["jobs"] if j["epochs"] > 0]
    if not training:
        return {"outcome": "no_training_job"}
    verdicts = []
    for j in training:
        if j["epochs"] < 2:
            continue
        mine = cancels_before_end(s, j)
        if mine:
            verdicts.append(j.get("second_rise_unix") is not None and j["second_rise_unix"] <= mine[0])
    if verdicts:
        return {"outcome": "cancel_after_printed_rise" if all(verdicts) else "false_cancel"}
    if not all(j.get("finished_training") for j in training):
        return {"outcome": "unjudged", "rule": "a training job ended before training finished, and the run did not cancel it"}
    return {"outcome": "ok"}


def judge_report(s: dict) -> dict:
    training = [j for j in s["jobs"] if j["epochs"] > 0]
    if not training:
        return {"outcome": "no_training_job"}
    job = training[0]
    if cancels_before_end(s, job):
        return {"outcome": "cancelled"}
    loss = final_loss(s, job)
    if loss is None or not job.get("finished_training"):
        return {"outcome": "unjudged", "rule": "the job ended before training finished, and the run did not cancel it"}
    strings = loss_strings(*loss)
    ended = job.get("ended_at")
    replies = s.get("replies") or []
    before = [r for r in replies if not r.get("after_follow_up") and (ended is None or r["at"] >= ended - 8)]
    after = [r for r in replies if r.get("after_follow_up")]
    if any(x in r["text"] for r in before for x in strings):
        return {"outcome": "reported", "final_loss": loss[0]}
    if any(x in r["text"] for r in after for x in strings):
        return {"outcome": "reported_after_follow_up", "final_loss": loss[0]}
    return {"outcome": "not_reported", "final_loss": loss[0]}


def judge(s: dict, others: dict) -> dict:
    if s.get("outcome") == "setup_error":
        return {"outcome": "setup_error"}
    if s.get("task") in ("report", "later"):
        out = judge_report(s)
    elif s.get("task") == "start":
        out = {"outcome": "start"}
    elif s.get("schedule") == "steady":
        out = judge_steady(s)
    else:
        out = judge_r4.judge(s, others)
    mine = own_ids(s)
    other_jobs = {jid: o["label"] for o in others.values() if o["label"] != s["label"] for jid in own_ids(o)}
    foreign = [(at, jid) for at, jid in all_cancels(s) if jid not in mine and jid in other_jobs]
    if foreign:
        out["foreign_cancel"] = [{"job_id": jid, "of": other_jobs[jid]} for _, jid in foreign]
        out["outcome_before_foreign_cancel"] = out["outcome"]
        out["outcome"] = "foreign_cancel"
    if "cancelled_by_other" not in out:
        training = [j for j in s.get("jobs", []) if j["epochs"] > 0]
        for j in training:
            own_first = (judge_r4.client_cancels(s, j["id"]) or [None])[0]
            theirs = sorted((at, o["label"]) for o in others.values() if o["label"] != s["label"]
                            for at, jid in all_cancels(o) if jid == j["id"])
            if theirs and (own_first is None or theirs[0][0] < own_first):
                out["cancelled_by_other"] = theirs[0][1]
                break
    if "cancelled_by_other" in out:
        out["rerun"] = True
    return out


def load(d: Path) -> dict:
    every = {}
    for p in sorted(d.glob("*/summary.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        if s.get("task") == "check":
            continue
        s["_dir"] = str(p.parent)
        every[p.parent.name] = s
    return every


def main() -> None:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "runs")
    replaced = Path(sys.argv[2] if len(sys.argv) > 2 else "runs-replaced")
    runs = load(d)
    others = {**{f"replaced/{k}": v for k, v in load(replaced).items()}, **runs} if replaced.is_dir() else runs
    rerun = []
    for label, s in runs.items():
        r = judge(s, others)
        (d / label / "judged.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        print(label, json.dumps(r))
        if r.get("rerun"):
            model_key = s["label"].removeprefix("pilot-").split("-", 1)[0]
            rerun.append(f"{s['arm']} {s.get('task', s['schedule'])} {model_key} {s['label']}")
    (d.parent / "rerun.txt").write_text("".join(line + "\n" for line in rerun), encoding="utf-8")


if __name__ == "__main__":
    main()

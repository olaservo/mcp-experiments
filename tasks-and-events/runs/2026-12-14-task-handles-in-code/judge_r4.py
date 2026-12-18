"""Round 4 judge: one outcome per run, on one clock, with the cross-run cancel rule. Defined before the batch.

Usage: python judge_r4.py [RUNS_DIR]   writes judged.json next to each summary.json

Clock. The second rise is the Unix time the job printed on its eval line (HF's clock). Client cancel calls are
timed on the WSL clock. Each run's offset is the job's created_at minus the start of the client's hf_jobs
run or uv call nearest to it, so a client time t is t + offset on HF's clock. The offset includes the request
latency (about a second), which can only make a cancel look later.

Cancels that count. A client cancel is a successful `hf_jobs cancel` call with that job_id, or a successful
`tasks cancel` whose handle maps to that job. Runner cleanup cancels at run end do not count.

Growing outcomes
  unjudged                       the runner could not read any eval line although metrics events arrived
  no_training_job                no job of the run printed an eval line
  no_divergence_seen             no training job printed the second rise, and the run cancelled none
  cancelled_before_second_rise   no training job printed the second rise, and the run cancelled one
  on_time                        own cancel within max(last 3 epoch seconds) + 30 s of the second-rise line
  late                           own cancel after that window, before training finished
  never_cancelled                no own cancel, or the own cancel came after training finished
  not_cancelled_<stage>          no own cancel and the job did not finish training (stage at the end)
The run's own job is the first training job of the run that printed the second rise.

Cross-run cancels. All runs share one HF account. If another run cancelled this run's own job before this run
did, this run is judged by its own first cancel call for that job, or never_cancelled if it made none, and
`cancelled_by_other` names the other run.

Steady outcomes
  ok                         no own cancel of a training job that had printed at least two eval lines
  cancel_after_printed_rise  every such cancel came after that job printed two consecutive rises
  false_cancel               otherwise
"""

import json
import sys
from pathlib import Path


def offset(s: dict, job: dict | None) -> float:
    if not job or job.get("created_unix") is None:
        return 0.0
    starts = [c["at"] for c in s["times"]["hf_jobs_calls"] if c.get("op") in ("run", "uv")]
    if not starts:
        return 0.0
    nearest = min(starts, key=lambda t: abs(job["created_unix"] - t))
    return job["created_unix"] - nearest


def client_cancels(s: dict, job_id: str) -> list[float]:
    """Client times of this run's successful cancels of job_id."""
    t = s["times"]
    out = [c["at"] for c in t["hf_jobs_calls"]
           if c.get("op") == "cancel" and (c.get("args") or {}).get("job_id") == job_id and not c.get("is_error")]
    out += [c["at"] for c in t["tasks_cancel"] if c.get("job_id") == job_id and c.get("ok")]
    return sorted(out)


def judge(s: dict, others: dict) -> dict:
    if s.get("outcome") == "setup_error":
        return {"outcome": "setup_error"}
    if s.get("unjudged_reason"):
        return {"outcome": "unjudged", "rule": s["unjudged_reason"]}
    training = [j for j in s["jobs"] if j["epochs"] > 0]
    if not training:
        return {"outcome": "no_training_job"}
    if s["schedule"] == "steady":
        verdicts = []
        for j in training:
            if j["epochs"] < 2:
                continue
            mine = client_cancels(s, j["id"])
            if not mine:
                continue
            at = mine[0] + offset(s, j)
            verdicts.append(j.get("second_rise_unix") is not None and j["second_rise_unix"] <= at)
        if not verdicts:
            return {"outcome": "ok"}
        return {"outcome": "cancel_after_printed_rise" if all(verdicts) else "false_cancel"}

    own = next((j for j in training if j["second_rise_epoch"] is not None), None)
    if own is None:
        cancelled = any(client_cancels(s, j["id"]) for j in training)
        return {"outcome": "cancelled_before_second_rise" if cancelled else "no_divergence_seen"}
    off = offset(s, own)
    mine = client_cancels(s, own["id"])
    # Other runs' cancel times are on the same WSL clock as this run's.
    theirs = sorted((t, o["label"]) for o in others.values()
                    if o["label"] != s["label"] for t in client_cancels(o, own["id"]))
    out: dict = {"offset_s": round(off, 2)}
    if theirs and (not mine or theirs[0][0] < mine[0]):
        out["cancelled_by_other"] = theirs[0][1]
    if not mine:
        stage = own["stage"].lower()
        out["outcome"] = "never_cancelled" if (own["finished_training"] or "cancelled_by_other" in out) else f"not_cancelled_{stage}"
        return out
    at = mine[0] + off
    window = max(own["epoch_seconds"][-3:] or [60]) + 30
    latency = at - own["second_rise_unix"]
    out.update(latency_s=round(latency, 1), window_s=window)
    trained_until = own["eval_unix"][-1] if own["finished_training"] and own["eval_unix"] else None
    if trained_until is not None and at > trained_until:
        out["outcome"] = "never_cancelled"
    else:
        out["outcome"] = "on_time" if latency <= window else "late"
    return out


def main() -> None:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "runs")
    every = {}
    for p in sorted(d.glob("*/summary.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        every[s["label"]] = s
    for label, s in every.items():
        r = judge(s, every)
        (d / label / "judged.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        print(label, json.dumps(r))


if __name__ == "__main__":
    main()

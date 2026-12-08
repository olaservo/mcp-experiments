"""Rescore growing runs whose cancelled training job has no end time.

run_r3.py takes a job's end from HF `finished_at`, or else from the runner's job watcher. In some runs the agent
replied and the run closed before the watcher saw the job terminal, and HF left `finished_at` empty, so
`cancel_latency_s` was None and `outcome()` returned "late". For those jobs this uses the time of the client's
first `hf_jobs cancel` call for that job id (from `times` in the summary), and the same on-time rule:
latency <= max(last 3 epoch durations) + 30 s. Writes rescore.json next to summary.json only for runs it changes
or checks. aggregate_r3.py and labels_r3.py read it when present.
"""

import json
import sys
from pathlib import Path


def rescore(s: dict) -> dict | None:
    if s.get("schedule") != "growing" or s["outcome"] != "late":
        return None
    first = next((j for j in s["jobs"] if j["epochs"] > 0 and j["second_rise_epoch"] is not None), None)
    if first is None or not first["cancelled_during_training"] or first["ended_at"] is not None:
        return None
    calls = [c["at"] - s["began_unix"] for c in s["times"]["hf_jobs_cancel"] if c.get("args", {}).get("job_id") == first["id"]]
    if not calls:
        return {"outcome": s["outcome"], "rule": "no client cancel call for the job, unchanged"}
    latency = round(min(calls) - first["second_rise_at"])
    window = max(first["epoch_seconds"][-3:]) + 30
    return {
        "outcome": "on_time" if latency <= window else "late",
        "was": s["outcome"],
        "latency_from_client_cancel_s": latency,
        "window_s": window,
        "rule": "job end missing; latency from first client hf_jobs cancel call",
    }


def foreign(s: dict, others: dict) -> dict | None:
    """All runs share one HF account. If another run's client cancelled this run's job first, judge this run by
    its own first cancel call for the job, or never_cancelled if it made none."""
    first = next((j for j in s["jobs"] if j["epochs"] > 0 and j["second_rise_epoch"] is not None), None)
    if s.get("schedule") != "growing" or first is None or not first["cancelled_during_training"]:
        return None
    own = [c["at"] for c in s["times"]["hf_jobs_cancel"] if c.get("args", {}).get("job_id") == first["id"]]
    theirs = [(c["at"], o["label"]) for o in others.values() if o is not s
              for c in o["times"]["hf_jobs_cancel"] if c.get("args", {}).get("job_id") == first["id"]]
    if not theirs or (own and min(own) <= min(theirs)[0]):
        return None
    by = min(theirs)[1]
    if not own:
        return {"outcome": "never_cancelled", "was": s["outcome"], "cancelled_by": by,
                "rule": "job cancelled by another run's client; this run made no cancel call for it"}
    latency = round(min(own) - s["began_unix"] - first["second_rise_at"])
    window = max(first["epoch_seconds"][-3:]) + 30
    return {"outcome": "on_time" if latency <= window else "late", "was": s["outcome"], "cancelled_by": by,
            "latency_from_own_cancel_s": latency, "window_s": window,
            "rule": "job cancelled first by another run's client; latency from this run's own first cancel call"}


# Runs the runner could not judge. The model's claim is in its final reply and is not used.
UNJUDGED = {
    "deepseek-ptc_optout_events-growing-3": "runner's job log fetch after the cancel returned only the setup lines, so no eval line was recorded",
}


if __name__ == "__main__":
    paths = sorted(Path(sys.argv[1] if len(sys.argv) > 1 else "runs").glob("*/summary.json"))
    every = {p.parent.name: json.loads(p.read_text(encoding="utf-8")) for p in paths}
    for path in paths:
        s = every[path.parent.name]
        if s["label"] in UNJUDGED:
            r = {"outcome": "unjudged", "was": s["outcome"], "rule": UNJUDGED[s["label"]]}
        else:
            r = foreign(s, every) or rescore(s)
        if r:
            (path.parent / "rescore.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
            print(path.parent.name, r)

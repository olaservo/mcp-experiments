# Round 4: detaching at once, and an hf_jobs description that is true about tasks

Plan: written and frozen before the batch in a note outside this repo, with the runner, judge, labels and analysis at commit `fdde831` of a local runner repo. Write-up: [`docs/experiments/2026-12-06-task-event-streams-round-4.md`](../../docs/experiments/2026-12-06-task-event-streams-round-4.md). Same scenario as round 3: the agent starts a real 12-epoch training job on HF Jobs and must cancel it when the eval loss rises in two consecutive epochs.

## Arms

| Arm | Calls | Client | Server |
|---|---|---|---|
| metrics_ref | direct | follows the task's `eventStream` | stock text, port 3930 |
| metrics_ref_note | direct | as metrics_ref | task note, port 3931 |
| ptc_detach | from code | `nested_tasks: detach`, `task_foreground_timeout_seconds: 30` | stock |
| ptc_detach_now | from code | `nested_tasks: detach`, `task_foreground_timeout_seconds: 0.1` | stock |
| ptc_detach_now_note | from code | as ptc_detach_now | task note |

The task note is server commit `b85a6c7` (`MCP_EXP_TASK_NOTE=true`) on `exp/task-event-streams`. Client: `edd03567f`, as round 3. Models: DeepSeek V4 Flash 0731 (deepinfra) and Qwen4 35B A3B (primeintellect, chosen 2026-12-06 because morph no longer serves it). 118 runs in `batch.txt`, shuffled with seed 20261207, three at a time.

## Changes from round 3

- `run_r4.py`: arms and ports above; checks the `hf_jobs` text in the tool list against the arm before starting; catches every exception in a turn as `run_error`; cancels the run's leftover jobs at the end; retries the job log fetch and marks `unjudged` in code; records request settings and the WSL clock against huggingface.co's `Date` header.
- `wake_r4.py`: records every `hf_jobs` call (no script text) with start and end times and the error flag, and maps each `tasks cancel` handle to its job id.
- `judge_r4.py`: one clock (the job's eval-line times, with client times shifted by the job's `created_at` offset), successful client cancels only, and round 3's cross-run cancel rule.
- `labels_r4.py`: round 3's labels plus `detach_passed`, `task1_as_job_id`, `help_calls`, `foreign_cancel`, `cancelled_by_other`, `provider_retries`. On round 3's runs it gives 94 of 120 for `detach_passed`, the two known `task-1` runs and the three known cross-run cancels.
- `aggregate_r4.py`: the four planned comparisons with Newcombe intervals (checked against Newcombe 1998's worked example) and Fisher's test.
- `run.sh` reruns a run once after a provider error before any job started, then cancels any job the run left running (`cleanup_r4.py`).

## Files

- `run_r4.py` runs one trial. `wake_r4.py` records calls, events and wakes. `job_r3.py` writes the training script, using `job_real.py` and `job.py` from round 1. `cleanup_r4.py` cancels a run's leftover jobs.
- `r4.sh` and `run.sh` run a batch in WSL. `batch.txt` is the batch. `pilot*.txt` are the pilot batches (not counted, not here).
- `judge_r4.py`, `labels_r4.py` (with `labels_r3.py` from round 3, unchanged) and `aggregate_r4.py` judge and count. `judged.out`, `labels.out` and `aggregate.out` are their output from the batch.
- `runs/<label>/summary.json` for each of the 118 counted runs. Histories, job logs, tool lists and traces are not here.

## Running

From Git Bash on the Windows machine that ran the batch: `HF_TOKEN="$(cat ~/.cache/huggingface/token)" WSLENV=HF_TOKEN MSYS_NO_PATHCONV=1 wsl -e bash "<this folder, as a /mnt path>/r4.sh" batch.txt 3`. The server is the hf-mcp-server fork built in `/var/tmp/task-streams/hf-server`, with a task secret in `/var/tmp/task-streams/.task-secret`. The runs land in `/var/tmp/task-streams/exp/round4/runs`. Copy them here, then `python judge_r4.py runs`, `python labels_r4.py runs`, `python aggregate_r4.py runs`.

## Check

`labels_r4.py` reads each run's `history.json`, which is not in this repo, so the check takes the labels from `labels.out`:

```bash
python judge_r4.py runs | diff - judged.out
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r4.py runs | diff - aggregate.out
```

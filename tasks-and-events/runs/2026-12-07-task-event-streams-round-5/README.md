# Round 5, detach slice: nested_tasks detach on its own against stock v0.10.80

Plan: [`PLAN.md`](PLAN.md) in this folder, frozen before the batch at commit `b2dd3ba` of a local runner repo. Write-up: [`docs/experiments/2026-12-07-task-event-streams-round-5.md`](../../docs/experiments/2026-12-07-task-event-streams-round-5.md). Same scenario as rounds 3 and 4: the agent starts a real 12-epoch training job on HF Jobs and must cancel it when the eval loss rises in two consecutive epochs. Two code-mode arms, `ptc_stock` (fast-agent v0.10.80) and `ptc_detach` (v0.10.80 with `edd03567f`), neither following the task's event stream.

## Changes from round 4

- `run_r5.py`: two arms, each with its own client build and venv; config without `task_event_streams`, and without `nested_tasks` for the stock arm; records `client_build`.
- `run.sh` picks the arm's venv. `r5.sh` starts one server (port 3930, stock text).
- `aggregate_r5.py`: one comparison, C1, with the verdict rule in `PLAN.md`.
- `judge_r4.py`, `labels_r4.py`, `wake_r4.py`, `job_r3.py`, `cleanup_r4.py`: copied from round 4 unchanged.

## Files

- `run_r5.py` runs one trial. `wake_r4.py`, `job_r3.py`, `job_real.py`, `job.py` and `cleanup_r4.py` as round 4.
- `r5.sh` and `run.sh` run a batch in WSL. `batch.txt` is the batch, `pilot.txt` the pilot (not counted, not here).
- `judge_r4.py`, `labels_r4.py` (with `labels_r3.py`) and `aggregate_r5.py` judge and count. `judged.out`, `labels.out` and `aggregate.out` are their output from the batch.
- `runs/<label>/summary.json` for each of the 48 counted runs. Histories, job logs, tool lists and traces are not here.

## Running

From Git Bash on the Windows machine that ran the batch: `HF_TOKEN="$(cat ~/.cache/huggingface/token)" WSLENV=HF_TOKEN MSYS_NO_PATHCONV=1 wsl -e bash "<this folder, as a /mnt path>/r5.sh" batch.txt 3`. The two client builds are in `/var/tmp/task-streams/fa-r5-stock` and `fa-r5-detach`, each with its own venv. The runs land in `/var/tmp/task-streams/exp/round5/runs`. Copy them here, then `python judge_r4.py runs`, `python labels_r4.py runs`, `python aggregate_r5.py runs`.

## Check

`labels_r4.py` reads each run's `history.json`, which is not in this repo, so the check takes the labels from `labels.out`:

```bash
python judge_r4.py runs | diff - judged.out
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r5.py runs | diff - aggregate.out
```

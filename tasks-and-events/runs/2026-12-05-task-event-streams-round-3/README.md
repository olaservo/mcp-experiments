# Round 3: PTC and Tasks, larger sample, after the round 2 review

Follows round 2 ([`../2026-12-05-task-event-streams-round-2/`](../2026-12-05-task-event-streams-round-2/)) and a review of round 2 that is not in this repo. Write-up: [`docs/experiments/2026-12-05-task-event-streams-round-3.md`](../../docs/experiments/2026-12-05-task-event-streams-round-3.md). Same scenario: the agent starts a real 12-epoch training job on HF Jobs and must cancel it when the eval loss rises in two consecutive epochs.

## Arms

All arms run in WSL against one server instance (`hf_w1`, port 3930: tasks on, `eventStream` `job.metrics`, schedule hook on), interleaved, three at a time.

| Arm | Client |
|---|---|
| metrics_ref | No PTC. The client follows the task's stream. Reference. |
| ptc_block | PTC. Calls from code wait until the task ends (fast-agent's default). |
| ptc_block_hint | As ptc_block, and the instruction says that a `uv` call from code does not return until the job ends. |
| ptc_detach | PTC, `nested_tasks: detach`. A call from code detaches after 30 seconds. |
| ptc_optout | PTC, `nested_tasks: off`. Calls from code do not declare the tasks extension and get a plain result. |
| ptc_optout_shape | As ptc_optout, and the instruction says: hf_jobs results are wrapped as `{"operation": ..., "outcome": {...}}`, and for operation logs the lines are in `result["outcome"]["lines"]`. |
| ptc_optout_events | As ptc_optout, and the runner subscribes to `job.metrics` with wake for each job of the run once it exists. |

Allocation per model (growing / steady): metrics_ref 4/0, ptc_block 4/0, ptc_block_hint 8/1, ptc_detach 10/3, ptc_optout 10/3, ptc_optout_shape 10/3, ptc_optout_events 4/0. Two models, DeepSeek V4 Flash 0731 (deepinfra) and Qwen4 35B A3B (morph). 120 runs in `batch.txt`, shuffled with seed 20261206.

## Comparisons named before the batch

1. Qwen: ptc_optout against ptc_optout_shape, on time.
2. Per model: ptc_block against ptc_block_hint, `concurrent_monitor` (on time second).
3. Qwen: ptc_detach against ptc_optout_events, on time.

## What changed from round 2

- Client: fast-agent v0.10.79 plus two commits on `exp/task-event-streams-r3` in `fast-agent-events`: task event streams (`39984b3e4`) and `ptc.nested_tasks` (`edd03567f`).
- Server: `a87a787` on `exp/task-event-streams` in `hf-mcp-server-events`. Job info the server returns no longer shows the `exp_run` label. The runner still finds jobs by it through the HF API.
- Schedule: growing runs raise the learning rate from a random epoch 5 to 8, so the second rise lands at epoch 6 to 9.
- Follow-up: asked only if no reply came after the run's jobs ended (8-second tolerance for the job watcher). Usage before the follow-up is saved.
- Each run saves the tool list it saw (`tools.json`), and the Unix times of client cancel calls (`hf_jobs cancel`, `tasks cancel`) and of event items reaching the client (`times` in the summary).
- Steady judge: a cancel after the printed losses rose twice is `cancel_after_printed_rise`, not `false_cancel`.
- Strategy labels per run (`labels_r3.py`, written before the batch and checked against round 2): `concurrent_monitor`, `shape_error`, `printed_logs_first`, `subscribed`, `woken`, `used_run_label`, `spanning_cell`, `cancelled_in_cell`, `events_before_cancel`, `cancel_latency_client`, `reply_names_cancel`.

## Files

- `run_r3.py` runs one trial. `wake_r3.py` records calls, events and wakes. `job_r3.py` writes the training script, using `job_real.py` and `job.py` from round 1.
- `r3.sh` and `run.sh` run a batch in WSL. `batch.txt` is the batch, `smoke.txt` the smoke runs (not counted, not here).
- `rescore_r3.py`, `labels_r3.py` and `aggregate_r3.py` judge and count. `labels.out` and `aggregate.out` are their output from the batch.
- `runs/<label>/summary.json` for each of the 120 counted runs. Histories, job logs, tool lists and traces are not here.

## Running

`r3.sh BATCH_FILE PARALLEL` from WSL copies the runner from this folder to `/var/tmp/task-streams/exp/round3`, starts the server, runs the batch and stops the server. The server is the hf-mcp-server fork built in `/var/tmp/task-streams/hf-server`, with a task secret in `/var/tmp/task-streams/.task-secret`. It needs `HF_TOKEN`. Then `python rescore_r3.py runs`, `python labels_r3.py runs` and `python aggregate_r3.py runs`.

## Check

`labels_r3.py` reads each run's `history.json`, which is not in this repo, so the check takes the labels from `labels.out`:

```bash
python rescore_r3.py runs
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r3.py runs | diff - aggregate.out
```

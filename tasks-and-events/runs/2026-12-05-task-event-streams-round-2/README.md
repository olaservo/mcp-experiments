# Round 2: PTC and Tasks, with an assigned schedule

Follows [round 1](../2026-12-05-task-event-streams-round-1/) and a skeptic review of it, which is not in this repo. Wire shapes: round 1's [`SPEC.md`](../2026-12-05-task-event-streams-round-1/SPEC.md). Write-up: [`../../docs/experiments/2026-12-05-task-event-streams-round-2.md`](../../docs/experiments/2026-12-05-task-event-streams-round-2.md). It asks whether the lateness of round 1's `ptc_task` arm comes from the harness blocking, whether telling the model about the block helps, and whether the spec's own opt-out (a call that does not declare the tasks extension gets a plain result, SEP-2663) avoids the problem with events still on.

## Arms

All arms run in WSL against one server instance (`hf_w1`, port 3930: tasks on, `eventStream` `job.metrics`, schedule hook on), interleaved, three at a time.

| Arm | Client |
|---|---|
| metrics_ref | No PTC. The client subscribes to the task's stream. Reference. |
| ptc_block | PTC. Calls from code wait until the task ends (fast-agent's default, `ptc.nested_tasks: wait`). |
| ptc_block_hint | As ptc_block. The instruction adds: "In this harness, an hf_jobs call with operation uv made from code does not return until the job has finished, failed or been cancelled, and the rest of that code waits for it." |
| ptc_detach | PTC, `nested_tasks: detach`. A call from code detaches after the 30-second foreground timeout and returns fast-agent's detached-task result (`status: detached`, `task_id: task-1`, a message naming `tasks(action='wait'\|'status'\|'cancel')`). No other hint. |
| ptc_optout | PTC, `nested_tasks: off`. Calls from code leave the tasks extension out of the request's capabilities, so the server returns a plain result with the job id. Events stay on. |

Models: DeepSeek V4 Flash 0731 (deepinfra) and Qwen4 35B A3B (morph). Per arm and model: 4 runs with the growing schedule, 1 with the steady one. 50 runs.

## What changed from round 1

- Schedule: the server reads `<MCP_EXP_SCHEDULE_DIR>/<run id>`, written by the runner, and passes it to the job as the `EXP_SCHEDULE` secret. The model sees the code that reads it, never the value. Growing runs raise the learning rate from epoch 5.
- Jobs: the server labels each job of a run `exp_run=<run id>`. The runner judges every job of the run, including restarts and jobs cancelled before printing.
- Timing: eval lines end with the Unix time they were printed. Cancel latency is the time from the eval line with the second consecutive rise to the job's end (HF `finished_at`, or when the runner first saw the job terminal; it checks every 4 seconds).
- One deadline of 35 minutes for all turns of a run, job timeout 30 minutes, the same 40-iteration cap, and a runner wake for every arm.
- Outcomes per run: `on_time` (cancelled during training within one epoch plus 30 seconds of the second rise), `late`, `never_cancelled` (training finished), `false_cancel` (steady job cancelled during training after 2 or more epochs), and others named in `run_r2.py`.
- Client and server commits are in each summary.

## Versions

- Server [olaservo/hf-mcp-server](https://github.com/olaservo/hf-mcp-server) `exp/task-event-streams` at `dbeacb3` (adds the schedule hook and label to `e1f1a56`).
- Client [olaservo/fast-agent](https://github.com/olaservo/fast-agent) `exp/task-event-streams` at `971ebe17e` (adds `ptc.nested_tasks` to `5c1e52df3`).

## Running

These start HF Jobs and call models through the HF router. `r2.sh BATCH_FILE PARALLEL` from WSL copies the runner to `/var/tmp/task-streams/exp/round2`, starts the server, runs the batch and stops the server. It expects the server build in `/var/tmp/task-streams/hf-server`, fast-agent's venv in `/var/tmp/task-streams/fa`, and the task secret in `/var/tmp/task-streams/.task-secret`. `HF_TOKEN` comes in through `WSLENV`. Batches: `smoke.txt`, `smoke2.txt`, `batch.txt`.

`job.py`, `job_real.py` and `wake.py` are copies of round 1's. In the experiment folder they sat one level up. `r2.sh` now copies them from this folder, which is the only change to it.

## Reading the results

These read only the files here.

- `python aggregate_r2.py runs`: outcomes, latency, restarts, error results and median tokens per arm and model. Smoke runs are left out.
- `python check.py`: follow-ups, event items, steady outcomes and commits from the summaries.

`runs/<label>/summary.json` is one per run, smoke runs included. Histories, job logs and traces are not here. Cleaned traces are in the Hugging Face dataset linked from the write-up.

Smoke runs (`smoke-*`, DeepSeek, growing): ptc_block never cancelled, ptc_detach cancelled at the second rise (its summary lacks the cancel time; the job watcher was added after it), ptc_optout never cancelled. A first ptc_optout smoke failed at start because YAML read `off` as false.

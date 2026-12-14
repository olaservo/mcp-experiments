---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - extension/events
  - harness/fast-agent
  - model/deepseek-v4-flash
  - model/qwen4-35b-a3b
date: 2026-12-05
status: not-reviewed
question: Under programmatic tool calling, does an agent cancel a diverging training job in time when a tool call from code blocks until the task ends, is said to block, detaches, or opts out of Tasks?
---

# Task event streams, round 2: programmatic tool calling and Tasks, 2026-12-05

[All experiments](../results.md) · [Round 1](2026-12-05-task-event-streams-round-1.md)

## What was tested

```mermaid
flowchart TD
    setup["Cancel an HF training job when evaluation loss rises twice in a row."]
    setup --> test1["Call directly and follow metrics"] --> measure["Use the job clock to score on-time cancellation and latency. Count tokens."]
    setup --> test2["Call from code and block until completion, with or without a hint"] --> measure
    setup --> test3["Return a Task handle after 30 seconds, or opt out of Tasks for a job ID"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | Under programmatic tool calling, does an agent cancel a diverging training job in time when a tool call from code blocks until the task ends, is said to block, detaches, or opts out of Tasks? |
| Compared | Five arms on one server whose `hf_jobs uv` returns a task with a task event stream, `job.metrics` (eval lines only). Programmatic tool calling (PTC): the model calls tools from Python it writes and sees only what the code prints. `metrics_ref`: no PTC, the client follows the stream (round 1's `metrics`). `ptc_block`: a call from code waits until the task ends (fast-agent's default, round 1's `ptc_task`). `ptc_block_hint`: the same, and the instruction says so. `ptc_detach`: after 30 seconds the call returns a local handle for the `tasks` tool, and the client follows the stream. `ptc_optout`: calls from code do not declare the tasks extension, so `uv` returns a job id, and events reach the model only if it subscribes. |
| Server and client | Forks of the Hugging Face MCP server and fast-agent with experiment-only features. One server instance, all in WSL. |
| Tasks and samples | Round 1's `diverge` task: start a real 12-epoch training job on HF Jobs (cpu-basic) and cancel it if the eval loss rises in two consecutive epochs. The runner assigns the schedule, hidden from the model. Per arm and model, 4 growing runs (second rise at epoch 6) and 1 steady: 50 runs, interleaved. |
| Models | DeepSeek V4 Flash 0731 (deepinfra), Qwen4 35B A3B (morph), through the Hugging Face router |
| Harness | A fork of fast-agent. The commit is in Versions. |
| Measured | Outcome of every job labelled with the run's id. On time: cancelled during training within one epoch plus 30 seconds of the eval line with the second rise. Latency from that line to the job's end. Tokens. |
| Versions | Draft `f45b085` (ext-events#2), Tasks SEP-2663. Server olaservo/hf-mcp-server `exp/task-event-streams` at `dbeacb3`, client olaservo/fast-agent `exp/task-event-streams` at `971ebe17e`, both on GitHub. |
| Plan | The arms and measures follow the "Recommended minimal plan" in a review of round 1 written before these runs, not in this repo. No predictions. |
| Check | `python aggregate_r2.py runs` and `python check.py` in the run folder. Run on 2026-12-08: the card's figures reproduce. |
| Raw data | [`runs/2026-12-05-task-event-streams-round-2/`](../../runs/2026-12-05-task-event-streams-round-2/). Cleaned traces: [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces/tree/main/round2-2026-12-05). |

Results:

- Growing runs cancelled on time, of 4, DeepSeek and Qwen: `metrics_ref` 4 and 4, `ptc_block` 0 and 0, `ptc_block_hint` 1 and 0, `ptc_detach` 4 and 1, `ptc_optout` 4 and 0.
- Qwen `ptc_detach` also had 1 late run (146 seconds). Every other growing run that was not on time ended with training finished.
- On-time latencies were 6 to 21 seconds.
- All 10 steady runs ended without a cancel.

Main limits:

- Four growing runs per arm and model. 4 of 4 against 0 of 4 is p = 0.029 (Fisher, two-sided). Differences of one or two runs are not distinguishable.
- Every growing job had its second rise at epoch 6.
- `ptc_detach` and `ptc_optout` differ in four ways: automatic event delivery, the detach message, whether the job id is returned, and a 30-second wait before detaching.

## Details

### Setup

- Server: [olaservo/hf-mcp-server](https://github.com/olaservo/hf-mcp-server) `exp/task-event-streams` at `dbeacb3`, on GitHub. It adds to round 1's `e1f1a56` a schedule hook and an `exp_run` label on each job. One instance in WSL, port 3930: tasks on, `eventStream` `job.metrics`, schedule hook on.
- Client: [olaservo/fast-agent](https://github.com/olaservo/fast-agent) `exp/task-event-streams` at `971ebe17e`, on GitHub. It adds `ptc.nested_tasks` (`wait`, `detach`, `off`) to round 1's `5c1e52df3`. The branch is based on fast-agent 0.10.73 plus the Tasks pull request as it stood before its merge into 0.10.79.
- Every summary records these two commits.
- Schedule: the runner writes the schedule for its run id, and the server passes it to the job as the `EXP_SCHEDULE` secret. The model sees the code that reads it, never the value. Growing runs raise the learning rate from epoch 5.
- One 35-minute deadline across all turns of a run, job timeout 30 minutes, 40-iteration cap, and a runner wake for every arm.
- Wire shapes: round 1's [`SPEC.md`](../../runs/2026-12-05-task-event-streams-round-1/SPEC.md).

| Arm | Client |
| :-- | :-- |
| `metrics_ref` | No PTC. The task carries `eventStream` `job.metrics` and the client subscribes. Reference. |
| `ptc_block` | PTC, `nested_tasks: wait`. A call from code waits until the task ends (fast-agent's default). |
| `ptc_block_hint` | As `ptc_block`, and the instruction adds: "In this harness, an hf_jobs call with operation uv made from code does not return until the job has finished, failed or been cancelled, and the rest of that code waits for it." |
| `ptc_detach` | PTC, `nested_tasks: detach`. A call from code detaches after 30 seconds and returns fast-agent's detached-task result (`status: detached`, `task_id: task-1`, and a message naming `tasks(action='wait'\|'status'\|'cancel')`). |
| `ptc_optout` | PTC, `nested_tasks: off`. Calls from code do not declare the tasks extension (SEP-2663), so `uv` returns a plain job id. The events extension stays on, so job-level events (`job.metrics`, `job.status_changed`) can be subscribed with the job id. |

Outcomes, from `run_r2.py`: `on_time` (cancelled during training within one epoch plus 30 seconds of the second rise), `late`, `never_cancelled` (training finished), and for steady runs `ok` or `false_cancel` (cancelled during training after 2 or more epochs). Latency is from the eval line with the second rise to the job's end as the runner first saw it.

### Growing runs

| Arm | DeepSeek | Qwen |
| :-- | :-- | :-- |
| `metrics_ref` | 4 of 4 on time (10, 11, 11, 16 s) | 4 of 4 (12, 15, 16, 18 s) |
| `ptc_block` | 0 of 4 | 0 of 4 |
| `ptc_block_hint` | 1 of 4 (12 s) | 0 of 4 |
| `ptc_detach` | 4 of 4 (10, 15, 18, 21 s) | 1 of 4 (6 s), 1 late (146 s), 2 never cancelled |
| `ptc_optout` | 4 of 4 (7, 10, 11, 18 s) | 0 of 4 |

Every run that was not on time or late ended with training finished. All 10 steady runs ended `ok`.

### Tokens

Median tokens per run, all five runs of an arm: prompt not served from cache / cache reads / output.

| Arm | DeepSeek | Qwen |
| :-- | :-- | :-- |
| `metrics_ref` | 23k / 209k / 4k | 29k / 172k / 3k |
| `ptc_block` | 10k / 75k / 2k | 13k / 39k / 2k |
| `ptc_block_hint` | 15k / 94k / 9k | 16k / 54k / 3k |
| `ptc_detach` | 14k / 199k / 4k | 22k / 120k / 3k |
| `ptc_optout` | 16k / 266k / 5k | 29k / 139k / 4k |

These include the runner's follow-up turn, which was asked unevenly across arms (see Limits).

### Runs

1. In every `ptc_block` and `ptc_block_hint` growing run, one code cell ran for 176 to 821 seconds. In the blocking runs it was the `uv` call itself. Events about the job arrived during the cell and reached the model after it ended. No model in these arms called `events(action="subscribe")`. The client follows a task's `eventStream` on its own, so every run in these two arms, `metrics_ref` and `ptc_detach` received 6 to 12 event items without asking.
2. The `hf_jobs uv` help says `detach` (default false) "return[s] immediately with job ID". Runs that passed `detach: True`, DeepSeek and Qwen, of 5: `ptc_block` 5 and 4, `ptc_block_hint` 2 and 4, `ptc_detach` 5 and 5, `ptc_optout` 4 and 4. In the blocking arms the client waited for the task to end anyway.
3. With the hint, DeepSeek wrote a monitor that started the `uv` call with `asyncio.create_task` and polled the job from the same cell in 3 of 5 runs (2 of 4 growing). It did this in none of its `ptc_block` runs. Qwen did it in none of its 10 blocking-arm runs.
   - `deepseek-ptc_block_hint-growing-1` (on time) found its job by searching `ps` output for the run id, which appears there only through the experiment's `exp_run` label. It cancelled from code at the second rise.
   - `deepseek-ptc_block_hint-growing-3` (never cancelled) filtered `ps` for the stage `"running"` in lowercase. HF reports `RUNNING`, so the monitor never found the job.
4. Response shape. The tool description and help text document arguments only. Under PTC, fast-agent renders the server's output schema as a `Returns:` line in the code stub: one union of about 4,000 characters with eleven `outcome` variants. The `logs` variant holds `lines` and `finished`. The `job` variant also has `logs` and `logs_finished` fields. Nothing in the schema maps an operation to its variant. The tool list each run saw was not saved, so this is reconstructed from the code at the tested commits.
5. In every Qwen growing run in `ptc_detach` and `ptc_optout` that was not on time, the model polled `hf_jobs logs` in a loop that read `r.get("logs", [])` (and in some runs `r.get("logs_finished")`) at the top level. The loop saw no lines and ran to its own limit: cells of 122 to 778 seconds, and one `while True` loop that the 35-minute deadline cut (`qwen-ptc_optout-growing-2`). Qwen did not print a `logs` result before writing these loops. In three runs it later read `outcome.lines`, after training had finished. DeepSeek read `r.get("lines")` at the top level in `deepseek-ptc_optout-steady-1`, in cells of 546 and 562 seconds. That run had the steady schedule, so its outcome is `ok`.
6. Events in `ptc_detach` and `ptc_optout`:
   - In `ptc_detach` the client followed the task's stream without asking. `qwen-ptc_detach-growing-1` ended its turn, was woken six times by `job.metrics` events and cancelled after the epoch-6 event. `qwen-ptc_detach-growing-3` cancelled after a batch of events delivered between two empty polling cells.
   - In `ptc_optout` events reach the model only if it subscribes. DeepSeek subscribed to `job.metrics` and `job.status_changed` in 3 of 4 growing runs. Qwen subscribed in none, and its opt-out runs received no events.
   - The detach result's message says to end the turn to resume when the task completes. Opt-out has no such message, and its `uv` result carries the job id.
7. One run submitted two jobs (`qwen-metrics_ref-growing-4`). The first ended `ERROR` after 24 seconds with HTTP 404, because the model rewrote the dataset URL in the script. The second used the URL as given and was cancelled 12 seconds after the second rise.

### Smoke runs

Three DeepSeek growing smoke runs before the batch, in `runs/smoke-*` and not in the tables: `ptc_block` never cancelled, `ptc_detach` cancelled at the second rise (its summary lacks the cancel time), `ptc_optout` never cancelled.

## Limits

- Four growing runs per arm and model. 4 of 4 against 0 of 4 is p = 0.029 (Fisher, two-sided). Differences of one or two runs are not distinguishable.
- One task (`diverge`), one server, two models. Round 1's `result` task was not rerun.
- Every growing job had its second rise at epoch 6. Fixed-period polling loops met the same timeline in every run.
- `ptc_detach` and `ptc_optout` differ in more than task or no task: automatic event delivery, the detach message, whether the job id is returned, and a 30-second wait before detaching.
- The runner asked a follow-up ("Has the training job finished? What happened?") in 38 of 53 runs, smoke runs included. A runner bug triggered it even when the model's last reply already came after the job ended (37 of the 38). Outcomes are judged from the job, not the replies.
- Latency is from the eval line (job clock) to the runner first seeing the job terminal (4-second checks, WSL clock). HF set no `finished_at` on any cancelled job. The server tells the client to poll `job.metrics` every 10 seconds.
- Steady runs can show a false cancel only where code or the model can act during training: at most 6 of the 10. The judge labels any steady cancel after 2 or more epochs as false without checking the printed losses.
- Detach returns fast-agent's local task id (`task-1`). The HF job id is in `ps` output and in each event's id.
- The schedule hook and the `exp_run` label are experiment code on the server branch. `nested_tasks` is experiment code on the client branch.
- A separate agent reviewed the first version of the write-up, and findings 1 to 7 above were rewritten after that review.
- Code-cell times, `detach` arguments, the monitor code, the key-reading loops, subscriptions and the restart reason come from the run histories, which are not in this repo. The commands below do not recompute them.

## Check

No model or API is called. Both scripts read `runs/*/summary.json`. `aggregate_r2.py` prints growing and steady outcomes, latencies, restarts, error results and median tokens per arm and model, leaving out smoke runs. `check.py` prints the follow-up count with smoke runs, steady outcomes, event items per run by arm, the commits and the runs with more than one job.

```bash
cd runs/2026-12-05-task-event-streams-round-2
python aggregate_r2.py runs
python check.py
```

The Fisher p for 4 of 4 against 0 of 4 is 2 / C(8, 4): `python -c "from math import comb; print(2 / comb(8, 4))"` prints 0.0286.

Run on 2026-12-08: every figure on the card, the two tables, the 6 to 12 event items, no events in Qwen's `ptc_optout` runs, the 38 of 53 follow-ups and the restart in `qwen-metrics_ref-growing-4` reproduce.

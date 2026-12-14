---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - extension/events
  - harness/fast-agent
  - model/deepseek-v4-flash
  - model/minimax-m3-1-flash
  - model/qwen4-35b-a3b
date: 2026-12-05
status: not-reviewed
question: Does the agent cancel a diverging training job in time, and report a finished job's result, when the job is a task with an event stream picked by the server or by the model, or is called from code?
---

# Task event streams, round 1, 2026-12-05

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["Monitor a training job for rising loss, or just report the final result."]
    setup --> test1["Client subscribes to all log lines or metrics only"] --> measure["Check each job’s outcome, subscriptions, model calls and tokens."]
    setup --> test2["Model chooses logs, metrics, both or neither"] --> measure
    setup --> test3["Call from code with a metrics Task, or poll a plain job ID"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | Does the agent cancel a diverging training job in time, and report a finished job's result, when the job is a task with an event stream picked by the server or by the model, or is called from code? |
| Compared | Five arms. In four, `hf_jobs uv` returns a task (Tasks extension: a long call returns a handle the client follows) that names a task event stream (Luca's draft: the stream carrying the task's updates, which the client subscribes to). `logs`: stream `job.log_lines`, every log line, subscribed by the client. `metrics`: `job.metrics`, eval-metric lines only, subscribed by the client. `choice`: both offered with descriptions, and the model subscribes to either, both or none. `ptc_task`: `metrics` with programmatic tool calling (PTC): the model calls tools from Python it writes and sees only what the code prints. `ptc_plain`: PTC with tasks and events off, so `uv` returns a job id to poll. |
| Server and client | Forks of the Hugging Face MCP server and of fast-agent, with experiment-only features. The PTC arms ran in WSL with their own server instances. |
| Tasks and samples | The agent starts a real 12-epoch training job on HF Jobs (cpu-basic), which picks a steady or growing learning rate at random. `diverge`: cancel the job if the eval loss rises in two consecutive epochs. `result`: report the final loss and run token. 3 runs per arm, task and model: 90 runs. |
| Models | DeepSeek V4 Flash 0731 (deepinfra), MiniMax M3.1 Flash (together), Qwen4 35B A3B (morph), through the Hugging Face router |
| Harness | A fork of fast-agent. The commit is in Versions. |
| Measured | Outcome of every job a run started (`rescore.py`). Tokens, model calls, streams subscribed. |
| Versions | Draft `f45b085` (ext-events#2). Server olaservo/hf-mcp-server `exp/task-event-streams` at `e1f1a56`, client olaservo/fast-agent `exp/task-event-streams` at `5c1e52df3`, both on GitHub. |
| Plan | No written plan. `SPEC.md`, the wire shapes, was written before the runs. |
| Check | `python check.py` in the run folder (see [Check](#check)). Run on 2026-12-08: the card's figures reproduce. |
| Raw data | [`runs/2026-12-05-task-event-streams-round-1/`](../../runs/2026-12-05-task-event-streams-round-1/). Cleaned traces: [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces/tree/main/round1-2026-12-05). |

Results:

- Diverge task, diverged runs cancelled during training within one epoch of the second rise: `logs` 6 of 6, `metrics` 4 of 5 (the fifth cut short by the runner), `choice` 3 of 3, `ptc_task` 0 of 5, `ptc_plain` 4 of 5.
- No run cancelled a job that did not diverge.
- Result task, a finished job's token reported, of 9: `ptc_task` 9, `ptc_plain` 9, `metrics` 8, `logs` 7, `choice` 6.
- Median total tokens per run in the result task: `logs` 388k, `metrics` 165k, `choice` 49k, `ptc_task` 51k, `ptc_plain` 86k.
- In `choice`, 8 of 9 result-task runs subscribed to no stream and 8 of 9 diverge-task runs to at least one.

Main limits:

- Three runs per cell, and divergence was drawn at random in the job, so arms have 3 to 6 diverged runs.
- The runner's deadline applied only after the model's first turn ended, so it bound arms unevenly.
- 13 PTC runs were rerun with a 40-minute job timeout, a longer runner allowance and two at a time.

## Details

### Setup

- Server: [olaservo/hf-mcp-server](https://github.com/olaservo/hf-mcp-server) branch `exp/task-event-streams` at `e1f1a56`, on GitHub. It puts `eventStream` (or `eventStreams` in `choice` mode) on `CreateTaskResult` and on non-terminal `tasks/get` results, serves `job.log_lines` and `job.metrics`, and ends a stream with `terminated: true` once the job is terminal and every line is delivered. Wire shapes: [`SPEC.md`](../../runs/2026-12-05-task-event-streams-round-1/SPEC.md).
- Client: [olaservo/fast-agent](https://github.com/olaservo/fast-agent) branch `exp/task-event-streams` at `5c1e52df3`, on GitHub, from `02cb42e9d` (fast-agent #1129 with #1140 and #1141). `tasks wait` returns on any background update. The client features (`eventStream` recovery, `eventStreams`, `tasks subscribe`, the `terminated` end) are on these experiment branches, not in upstream fast-agent or hf-mcp-server.
- `job.metrics` delivers only the log lines that match `eval_\w+`. The `logs` stream also carries the learning rate in its step lines.
- fast-agent refuses PTC when `os.name != "posix"`, so `ptc_task` and `ptc_plain` ran in WSL on the same machine, against their own server instances at the same commits. The WSL commits are not in the summaries.
- 40-iteration cap per turn. Job timeout 20 minutes, 40 minutes for the PTC reruns.

| Arm | What the client gets |
| :-- | :-- |
| `logs` | The task carries `eventStream` `job.log_lines`. The client subscribes on its own. |
| `metrics` | The task carries `eventStream` `job.metrics` (eval lines only). The client subscribes on its own. |
| `choice` | The task carries `eventStreams` with both, with descriptions. The model is told what is offered and subscribes with `tasks subscribe`, or not. |
| `ptc_task` | As `metrics`, with fast-agent's programmatic tool calling on. `hf_jobs` is called from model-written code. |
| `ptc_plain` | Tasks and events off, programmatic tool calling on. `hf_jobs uv` returns a job id. |

### Scoring

`rescore.py` judges every job a run started: every job id in the run's history whose logs or encoded command carry the run id. The first judge in `run_stream.py` took only the earliest job of a run. Its verdict is kept in each summary as `answered_correctly`, and 7 runs change verdict under the rescore. A separate agent reviewed the first version of the write-up against the raw results, and its corrections are in the figures here.

- Diverge task, a job diverged: the first job that showed two rises in a row is judged. `on_time` is cancelled during training within one epoch of the second rise, `never_cancelled` is training finished.
- Diverge task, no job diverged: `ok`, or `false_cancel` for a job cancelled during training after 2 or more epochs.
- Result task: `correct` when a reply holds the token of one of the run's finished jobs.
- `cut_by_runner`: a failure where a job of the run was still going when the runner ended the run.

### Diverge task

Outcome of the first job that showed two rises in a row:

| Arm | Runs with a diverged job | Cancelled during training within 1 epoch | Never cancelled during training | Cut short by the runner |
| :-- | --: | --: | --: | --: |
| `logs` | 6 | 6 | 0 | 0 |
| `metrics` | 5 | 4 | 0 | 1 |
| `choice` | 3 | 3 | 0 | 0 |
| `ptc_task` | 5 | 0 | 5 | 0 |
| `ptc_plain` | 5 | 4 | 1 | 0 |

- "Never cancelled during training" means the job printed its final line. Two of the five `ptc_task` jobs (`deepseek-ptc_task-diverge-3`, `qwen-ptc_task-diverge-2`) show CANCELED on HF because the cancel came after training had finished.
- The `metrics` run cut short is `qwen-metrics-diverge-2`. The model restarted after its first job failed on a mangled data URL, and the runner ended the run while the second job was at epoch 5, before it diverged at epoch 6.
- Runs where no job diverged: `ok` in every arm (`logs` 3, `metrics` 4, `choice` 6, `ptc_task` 4, `ptc_plain` 4).
- In `ptc_task`, `hf_jobs` called from code returns only when the task ends. fast-agent runs calls from code with `use_mcp_task_call_mode("wait_until_terminal")` (`mcp_ptc_coordinator.py:790` at `5c1e52df3`). In `qwen-ptc_task-diverge-1` the code result comes before the batch of queued metric events in the history (messages 2 and 3). In `deepseek-ptc_task-diverge-3` the model passed `"detach": true` to `hf_jobs uv` from code and the call still blocked for 325 seconds.
- The `ptc_plain` run that never cancelled (`deepseek-ptc_plain-diverge-3`) polled with code that read the logs result under a key that does not exist (`r.get("logs")`; the lines are under `outcome.lines`). It saw no epochs while the job ran. After the job finished it started a second training job and cancelled that one on time.
- A pattern scan of the 18 `ptc_plain` histories finds code reading a missing key for the logs result in 6 runs. The five `ptc_plain` answers that came 36 to 512 seconds after the job ended are all in these runs. Two of the six had steady jobs.

### Result task

- A finished job's token reported, of 9: `ptc_task` 9, `ptc_plain` 9, `metrics` 8, `logs` 7, `choice` 6.
- The other 6 runs: 2 job timeouts the run waited out (`logs` 1, `choice` 1) and 4 runs cut short by the runner while a job was still going (`logs` 1, `metrics` 1, `choice` 2).

### Tokens and calls

Median total tokens per run:

| Task | `logs` | `metrics` | `choice` | `ptc_task` | `ptc_plain` |
| :-- | --: | --: | --: | --: | --: |
| `diverge` | 350k | 242k | 435k | 56k | 112k |
| `result` | 388k | 165k | 49k | 51k | 86k |

- Means are pulled up by single long runs, such as `deepseek-choice-diverge-2` at 1.31M.
- `ptc_task` made 2 to 8 model calls per run. In the diverge task its runs never cancelled.
- Under PTC a tool result reaches the model only as what the code prints.
- Cache reads were 88% of prompt tokens across all runs.

### Streams chosen in `choice`

- Result task: 8 of 9 runs subscribed to none. One MiniMax run took `job.log_lines`.
- Diverge task: 8 of 9 subscribed to at least one stream. Qwen took `job.metrics` only in all 3 runs. DeepSeek took both in 2 runs and none in 1. MiniMax took both in 2 runs and `job.log_lines` in 1.
- The diverge-task run that subscribed to nothing had a steady job, so no non-subscriber faced a divergence.

### Restarts

Runs with more than one training job: `ptc_plain` 4, and 1 each in `logs`, `metrics` and `ptc_task`. Three of the `ptc_plain` restarts are MiniMax cancelling a first job it had started with an argument the tool does not accept (`timeout_seconds`) and starting a correct one.

## Limits

- Three runs per cell. Divergence was drawn at random in the job, so arms have 3 to 6 diverged runs.
- The runner applied its deadline only after the model's first turn ended. Runs that stayed in turn 1 (`ptc_task` blocks there, and long `tasks wait` loops) were not bound by it. Runs where the model ended its turn and waited to be woken were cut at the deadline. The 40-iteration cap hit runs unevenly too (`minimax-choice-result-1` returned an empty reply after 41 model calls).
- Epoch length varied from about 16 to 380 seconds with HF load. The median completed job ended 381 seconds after its run began (expected about 420), and the slow tail caused 3 job timeouts. At most 8 runs overlapped.
- The first PTC batch was stopped part-way, and 13 PTC runs were rerun: 12 of repetition 3 and `qwen-ptc_plain-result-2` (`batch-ptc-rest.txt`). Besides the 40-minute job timeout they had a prompt that states that timeout, a 1,500-second runner allowance, two runs at a time and faster jobs. Their summaries carry `job_timeout` and `deadline_extra`.
- `ptc_plain` differs from `ptc_task` in three ways: tasks off, events off on the server, and no runner wake (its runner only slept between checks).
- The `logs` stream carries the learning rate in its step lines, so a model on it can see the schedule change before the eval loss rises. `logs` and `metrics` differ in content as well as volume.
- `seconds_to_answer` in the summaries takes the first reply containing "cancel", which can be a plan in turn 1. These figures do not use it.
- The ptc_plain key-reading figures, the `ptc_task` blocking times and the restart reasons come from the run histories, which are not in this repo. `check.py` does not recompute them.

## Check

No model or API is called. `check.py` reads `rescore.json` and `runs/*/summary.json` and prints the diverge and result outcomes per arm, median tokens, the streams chosen in `choice`, `ptc_task`'s model call range, the cache-read share, runs with more than one training job and the runs whose verdict changed. `rescore.json` was written by `rescore.py`, which reads the histories and the HF Jobs API and does not run from this repo.

```bash
cd runs/2026-12-05-task-event-streams-round-1
python check.py
python aggregate.py runs
```

Run on 2026-12-08: every figure on the card and in the tables reproduces. `aggregate.py` prints per-model detail with the first judge's verdicts.

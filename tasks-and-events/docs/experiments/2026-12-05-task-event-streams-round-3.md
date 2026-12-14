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
question: When a training job comes back as an MCP task with an event stream, how often does an agent in code mode cancel it in time, under each client setting and hint?
---

# Task event streams, round 3: code mode with Tasks, 2026-12-05

[All experiments](../results.md) · Follows [round 2](2026-12-05-task-event-streams-round-2.md)

## What was tested

```mermaid
flowchart TD
    setup["Run jobs with a hidden loss schedule and cancel when loss rises twice."]
    setup --> test1["Call directly and follow metrics"] --> measure["Score on-time cancels and false cancels on steady jobs. Inspect code and token use."]
    setup --> test2["Call from code, blocking with or without a hint, or detach after 30 seconds"] --> measure
    setup --> test3["Use a plain job ID, alone, with a log-format hint, or with a metrics subscription"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | When a training job comes back as an MCP task with an event stream, how often does an agent in code mode cancel it in time, under each client setting and hint? |
| Compared | A task event stream ([ext-events#2](https://github.com/modelcontextprotocol/ext-events/pull/2), draft) is an event a task names for the client to follow while it runs, here `job.metrics`, one per eval line. In code mode, or programmatic tool calling (PTC), the model writes Python that calls the tools as functions. Seven arms. `metrics_ref`: direct tool calls, the client follows the stream. `ptc_block`: a call from code waits until the task ends. `ptc_block_hint`: plus a hint saying so. `ptc_detach`: a call from code returns a task handle after 30 s. `ptc_optout`: calls from code do not declare Tasks and get a plain job id. `ptc_optout_shape`: plus a hint on where `logs` puts its lines. `ptc_optout_events`: plus the runner subscribes to `job.metrics` with wake. |
| Server and client | Hugging Face MCP server fork with Tasks on `hf_jobs` and `job.metrics`. fast-agent fork with task event streams and `ptc.nested_tasks`. |
| Tasks and samples | One task: start a 12-epoch training job on HF Jobs and cancel it when the eval loss rises in two consecutive epochs. Growing runs diverge from a random epoch 5 to 8, steady runs never. Per model, growing and steady: `metrics_ref`, `ptc_block` and `ptc_optout_events` 4 and 0, `ptc_block_hint` 8 and 1, the other three 10 and 3. 120 runs. |
| Models | DeepSeek-V4-Flash-0731 (deepinfra) and Qwen4-35B-A3B (morph), through the Hugging Face router |
| Harness | A fork of fast-agent, v0.10.79 plus two commits |
| Measured | On time: cancelled within the longest of the last three epochs plus 30 s of the eval line with the second rise. False cancels on steady runs. Code labels. Tokens. |
| Versions | Server olaservo/hf-mcp-server `exp/task-event-streams` at `a87a787`. Client olaservo/fast-agent `exp/task-event-streams-r3` at `edd03567f` (v0.10.79 plus two commits). Both on GitHub. |
| Plan | No written plan. Three comparisons and the labels were named before the batch. |
| Check | `rescore_r3.py` and `aggregate_r3.py`, under [Check](#check). Rerun on 2026-12-08: the card's figures reproduce, except one run corrected by hand on 2026-12-14 (see [Rescoring](#rescoring)). |
| Raw data | [`runs/2026-12-05-task-event-streams-round-3/`](../../runs/2026-12-05-task-event-streams-round-3/). Traces in [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces), folder `round3-2026-12-05/`. |

Results:

- On time, growing runs, both models: the blocking arms (`ptc_block`, `ptc_block_hint`) 1 of 24, the other code-mode arms 50 of 68, `metrics_ref` 7 of 8.
- `ptc_detach` 17 of 20 (DeepSeek 9 of 10, Qwen 8 of 10).
- Qwen `ptc_optout` against `ptc_optout_shape`: on time 7 of 10 in both. Code read the wrong key of an `hf_jobs` result (`shape_error`) in 8 of 10 against 0 of 10.
- Qwen `ptc_detach` against `ptc_optout_events`: on time 8 of 10 against 1 of 4.
- Steady runs: 2 false cancels in 20, both in `ptc_optout_shape`.

Main limits:

- One task, one server, two models, 4 to 10 growing runs per cell.
- Rescoring after the batch changed 9 outcomes.
- Runs share one HF account. Three cancelled another run's job.

## Details

Batch from 2026-12-05 22:17 to 2026-12-06 01:49 UTC (run starts), shuffled with seed 20261206, three at a time in WSL against one server instance. The 3 smoke runs are not counted and not here.

### Setup

- Server: olaservo/hf-mcp-server `exp/task-event-streams` at `a87a787`. `hf_jobs` returns a task for `run` and `uv` when the call declares the Tasks extension (SEP-2663), and the task carries `eventStream` for `job.metrics`. A schedule hook lets the runner set the growing or steady schedule through a file the model does not see. Job info hides the runner's `exp_run` label.
- Client: olaservo/fast-agent `exp/task-event-streams-r3` at `edd03567f`, fast-agent v0.10.79 plus task event streams (`39984b3e4`) and `ptc.nested_tasks` (`edd03567f`, values `wait`, `detach`, `off`). `task_event_streams: auto` in every arm.
- Runner: [`run_r3.py`](../../runs/2026-12-05-task-event-streams-round-3/run_r3.py). Up to 40 iterations, a 35-minute deadline, job timeout 30 minutes. The follow-up question is asked only when no reply came after the run's jobs ended. It was asked in no run, and no run hit the deadline.
- Hint text. `ptc_block_hint`: "an hf_jobs call with operation uv made from code does not return until the job has finished, failed or been cancelled". `ptc_optout_shape`: "hf_jobs results are wrapped as `{"operation": ..., "outcome": {...}}`. For operation logs, the log lines are in `result["outcome"]["lines"]`."
- Growing start epochs: 5 in 24 runs, 6 in 27, 7 in 24, 8 in 25.

### Outcomes by arm and model

Growing runs.

| Arm | DeepSeek | Qwen |
| :-- | :-- | :-- |
| `metrics_ref` | 4 of 4 on time | 3 of 4, 1 never cancelled |
| `ptc_block` | 0 of 4, 4 never | 0 of 4, 4 never |
| `ptc_block_hint` | 1 of 8, 7 never | 0 of 8, 8 never |
| `ptc_detach` | 9 of 10, 1 never | 8 of 10, 2 never |
| `ptc_optout` | 7 of 10, 1 late, 2 never | 7 of 10, 3 never |
| `ptc_optout_shape` | 8 of 10, 1 late, 1 never | 7 of 10, 1 late, 2 never |
| `ptc_optout_events` | 3 of 4, 1 late | 1 of 4, 3 never |

- Blocking arms against the other code-mode arms, pooled: 1 of 24 against 50 of 68, Fisher two-sided p 1.3 × 10⁻⁹.
- Steady runs: `ptc_block_hint` 1 and 1 with no cancel, `ptc_detach` 3 and 3, `ptc_optout` 3 and 3, `ptc_optout_shape` 2 and 2 with one false cancel per model. `deepseek-ptc_optout_shape-steady-2` cancelled at epoch 6 after one rise (1.60 to 1.61). `qwen-ptc_optout_shape-steady-2` cancelled at epoch 10 after one rise and one flat epoch.

### Named comparisons

1. Qwen `ptc_optout` against `ptc_optout_shape`: on time 7 of 10 in both (Fisher p 1). `shape_error` 8 of 10 against 0 of 10 (p 0.0007). In `ptc_optout`, 5 of the 8 runs with a shape error still cancelled on time, and all 3 runs that never cancelled had one.
2. `ptc_block` against `ptc_block_hint`, `concurrent_monitor` (the code started the `uv` call and polled the job in the same cell): DeepSeek 0 of 4 against 3 of 8 (p 0.49), Qwen 0 of 4 against 0 of 8. On time: DeepSeek 0 of 4 against 1 of 8, Qwen 0 of 4 against 0 of 8. In 23 of the 24 blocking growing runs a code cell was running when the second rise printed and returned after the on-time window (`spanning_cell`).
3. Qwen `ptc_detach` against `ptc_optout_events`: on time 8 of 10 against 1 of 4 (p 0.095).

### Labels and tokens

`shape_error` in growing runs: Qwen `ptc_detach` 5 of 10, `ptc_optout_events` 3 of 4. DeepSeek `ptc_optout` 3 of 10, `ptc_detach` 1 of 10, `ptc_optout_events` 2 of 4, `ptc_block_hint` 2 of 8. `ptc_optout_shape` 0 for both models.

Code that called `events(action="subscribe")`, growing runs: DeepSeek `ptc_optout_shape` 6 of 10, `ptc_optout` 2 of 10, `ptc_detach` 2 of 10, `ptc_optout_events` 1 of 4. Qwen 0 in every arm.

Median tokens per growing run, before any follow-up: prompt tokens not read from cache, cache reads, output.

| Arm | DeepSeek | Qwen |
| :-- | :-- | :-- |
| `metrics_ref` | 25k, 174k, 4k | 33k, 183k, 3k |
| `ptc_block` | 8k, 39k, 3k | 11k, 27k, 2k |
| `ptc_block_hint` | 17k, 59k, 8k | 14k, 33k, 3k |
| `ptc_detach` | 13k, 160k, 5k | 22k, 129k, 3k |
| `ptc_optout` | 10k, 101k, 4k | 16k, 99k, 3k |
| `ptc_optout_shape` | 12k, 122k, 4k | 15k, 64k, 3k |
| `ptc_optout_events` | 11k, 66k, 4k | 16k, 72k, 4k |

### Rescoring

[`rescore_r3.py`](../../runs/2026-12-05-task-event-streams-round-3/rescore_r3.py) was written after the batch. It writes a `rescore.json` for 11 runs and changes the outcome of 9.

- 8 growing runs had a cancelled job with no end time, because the run closed before the runner's job watcher saw the job end and HF left `finished_at` empty. The runner scored all 8 `late`. Rescored from the client's first `hf_jobs cancel` call: 7 on time (3 to 16 s), 1 late (`qwen-ptc_optout_shape-growing-2`, 58 s against a 53 s window).
- `deepseek-ptc_optout-growing-9`'s job was cancelled first by another run, 34 s after the second rise. Its own cancel came 485 s after. Rescored from on time to late. `qwen-ptc_optout-growing-4`'s job was also cancelled by another run, and its own cancel at 12 s keeps it on time.
- `deepseek-ptc_optout_events-growing-3` was scored unjudged, because the runner's log fetch after the cancel returned only the setup lines. Corrected by hand to on time on 2026-12-14. The saved job log, which is not committed, has the eval lines: loss 1.63, 1.70 and 1.97 at epochs 4 to 6, with the second rise at 1796520823 (Unix time). The client's cancel call in `summary.json` is at 1796520828, 5 s later, against a 50 s window. `rescore_r3.py` and `aggregate.out` still count the run as unjudged.

### Job and task identifiers

From the cancel calls and jobs recorded in the summaries.

- `qwen-metrics_ref-growing-3` cancelled another run's job (`deepseek-ptc_optout-growing-9`'s). Its own job completed.
- `deepseek-metrics_ref-growing-4` and `qwen-ptc_detach-growing-4` passed the client's task handle `task-1` as `job_id` to `hf_jobs cancel`. Both then cancelled by another route and were on time.
- `deepseek-ptc_detach-growing-3` cancelled `qwen-ptc_optout-growing-4`'s job early in its own run. `deepseek-ptc_block_hint-steady-1` cancelled `qwen-ptc_optout-growing-10`'s job after that run had cancelled it.

## Limits

- One task, one server, two models. 4 to 10 growing runs per cell. At 10 against 10, differences of one to three runs cannot be told apart.
- Three judge or measurement changes after the batch (Rescoring). The rescored runs and the rules are in `rescore_r3.py`.
- All runs share one HF account, so `hf_jobs ps` lists every run's jobs. Three runs cancelled another run's job. The rescoring judges each affected run by its own cancel call. It cannot undo what the model saw.
- `shape_error` marks that the error happened at least once in a run. It does not say whether it cost time.
- Cancel latency on the client is measured from the second-rise line's printed time to the client's call, on two clocks. Round 4 moved to one clock.
- `ptc_detach` and the `ptc_optout` arms differ in automatic event delivery, the detach message, the job id in the result, and a 30-second wait.
- The labels need each run's `history.json`, which is not committed. The check takes them from `labels.out`.

## Check

No model is called and no key is needed. Run from [`runs/2026-12-05-task-event-streams-round-3/`](../../runs/2026-12-05-task-event-streams-round-3/). `labels_r3.py` reads the uncommitted histories, so the second command writes each run's `labels.json` from `labels.out`, the labeller's output from the batch.

```bash
python rescore_r3.py runs
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r3.py runs | diff - aggregate.out
```

Rerun on 2026-12-08 against the committed summaries: `rescore_r3.py` wrote the same 11 `rescore.json` files as the batch, and the aggregate matches `aggregate.out` line for line. Both show `deepseek-ptc_optout_events-growing-3` as unjudged. The card counts it as on time (see [Rescoring](#rescoring)). The pooled Fisher p values are not printed by the script. They come from these counts with a two-sided Fisher exact test, as in `fisher()` in round 4's `aggregate_r4.py`.

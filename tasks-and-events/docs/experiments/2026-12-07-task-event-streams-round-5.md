---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-flash
  - model/qwen4-35b-a3b
date: 2026-12-07
status: not-reviewed
published: false
question: "In code mode, does fast-agent's ptc.nested_tasks: detach on its own give more on-time cancels than stock fast-agent v0.10.80, which blocks a call from code until the task ends?"
---

# Task event streams, round 5: detach alone against stock fast-agent, 2026-12-07

[All experiments](../results.md) · Follows [round 4](2026-12-06-task-event-streams-round-4.md)

## What was tested

```mermaid
flowchart TD
    setup["Python starts a training Task. Neither client subscribes to its metrics stream."]
    setup --> ptc_stock["Stock fast-agent v0.10.80 blocks the code until the Task finishes"] --> measure["When loss rises twice, does the agent cancel on time? Count false cancels on steady jobs."]
    setup --> ptc_detach["fast-agent with the nested_tasks commit returns a handle after 30 seconds and the job continues"] --> measure
    class ptc_stock baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | In code mode, does fast-agent's `ptc.nested_tasks: detach` on its own give more on-time cancels than stock fast-agent v0.10.80, which blocks a call from code until the task ends? |
| Compared | Code mode is programmatic tool calling: the model writes Python that calls the server's tools as functions. When such a call returns an MCP task, stock fast-agent holds the code until the task ends. Two arms. `ptc_stock`: stock v0.10.80. `ptc_detach`: v0.10.80 plus the `nested_tasks` commit, so a call from code returns a task handle after 30 s and the job runs on. The task carries an event stream (`job.metrics`, a draft feature), and neither build follows it. In [round 4](2026-12-06-task-event-streams-round-4.md) every detach arm also followed the stream. |
| Server and client | Hugging Face MCP server fork with Tasks on `hf_jobs`, stock `hf_jobs` text. fast-agent v0.10.80, with and without the one commit. |
| Tasks and samples | [Round 4](2026-12-06-task-event-streams-round-4.md)'s task: cancel a 12-epoch HF Jobs training run when the eval loss rises in two consecutive epochs. Growing runs diverge from a random epoch 5 to 8, steady runs never. Per model, growing and steady: `ptc_stock` 10 and 1, `ptc_detach` 12 and 1. 48 runs. |
| Models | DeepSeek-V4-Flash-0731 (deepinfra) and Qwen4-35B-A3B (primeintellect), through the Hugging Face router |
| Harness | fast-agent v0.10.80, stock and with one commit added |
| Measured | On time, by round 4's judge: cancelled within the longest of the last three epochs plus 30 s of the eval line with the second rise. False cancels on steady runs. Code labels. |
| Versions | Server olaservo/hf-mcp-server `exp/task-event-streams` at `b85a6c7`, on GitHub. `ptc_stock`: fast-agent v0.10.80, `77e9b629f`, on GitHub. `ptc_detach`: `4913f0e75`, `edd03567f` cherry-picked onto it, olaservo/fast-agent branch `exp/r5-detach`, on GitHub. Runner at `b2dd3ba` in a local repo, not on GitHub. |
| Plan | [`PLAN.md`](../../runs/2026-12-07-task-event-streams-round-5/PLAN.md), frozen after a 3-run pilot at runner commit `b2dd3ba`. Prediction: `ptc_detach` higher by 30 points or more. |
| Check | `judge_r4.py` and `aggregate_r5.py`, under [Check](#check). Rerun on 2026-12-08: the card's figures reproduce. |
| Raw data | [`runs/2026-12-07-task-event-streams-round-5/`](../../runs/2026-12-07-task-event-streams-round-5/). Traces in [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces), folder `round5-2026-12-07/`, added 2026-12-16. |

Results:

- On time, growing runs: `ptc_detach` 13 of 24, `ptc_stock` 0 of 20. Difference +54 points [+28, +70], Fisher p 5.0 × 10⁻⁵. The plan's verdict rule gives "gain of 30 points or more".
- DeepSeek 9 of 12 against 0 of 10, +75 [+35, +91]. Qwen 4 of 12 against 0 of 10, +33 [-1, +61].
- Qwen `ptc_detach`: code read the log lines from the top level of an `hf_jobs` result (`shape_error`) in 9 of 12 growing runs.
- No false cancels in 4 steady runs. No run errors, no reruns, nothing unjudged.

Main limits:

- One task, one server fork, two models, 10 or 12 growing runs per cell.
- Runs share one HF account, three at a time.
- fast-agent's unit test suite ran on the same machine for about 6 minutes during the batch.

## Details

Batch from 2026-12-07 15:35 to 17:09 UTC (run starts), shuffled with seed 20261208, three at a time in WSL. The 3 pilot runs are not counted and not here.

### Setup

- Server: olaservo/hf-mcp-server `exp/task-event-streams` at `b85a6c7`, one instance with `MCP_EXP_TASK_NOTE` off (round 4's stock text) and `MCP_TASK_EVENT_STREAM=metrics`.
- `ptc_stock`: fast-agent v0.10.80 (`77e9b629f`) unchanged, `ptc.enabled: true`, `task_foreground_timeout_seconds: 30`. Stock code mode runs calls from code until the task ends.
- `ptc_detach`: `4913f0e75`, v0.10.80 with `edd03567f` cherry-picked, plus `ptc.nested_tasks: detach`. `edd03567f` adds the `nested_tasks` setting and the per-request Tasks declaration. The stream commit `39984b3e4` is in neither build.
- Each arm runs in its own venv. The runner wraps every turn in `use_interactive_task_detach`, as stock fast-agent's interactive prompt does.
- v0.10.80 sends Qwen4-35B-A3B a top-level `reasoning_effort: "high"`, in both arms. Round 4's client did not.
- Runner: [`run_r5.py`](../../runs/2026-12-07-task-event-streams-round-5/run_r5.py). Judge and labels: round 4's `judge_r4.py` and `labels_r4.py`, unchanged. Analysis: [`aggregate_r5.py`](../../runs/2026-12-07-task-event-streams-round-5/aggregate_r5.py), the same interval method as round 4: the mean of the per-model differences, with Newcombe's interval from per-model Wilson intervals.

### Per arm and model

Growing runs.

| Arm | Model | On time | Late | Never cancelled | `detach_passed` | `shape_error` | `reply_names_cancel` |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| `ptc_stock` | DeepSeek | 0/10 | 0 | 10 | 6 | 1 | 1 |
| `ptc_stock` | Qwen | 0/10 | 0 | 10 | 6 | 4 | 4 |
| `ptc_detach` | DeepSeek | 9/12 | 1 | 2 | 11 | 0 | 10 |
| `ptc_detach` | Qwen | 4/12 | 1 | 7 | 11 | 9 | 5 |

- `detach_passed`: the run passed `detach: true` to `hf_jobs`. `reply_names_cancel`: the final reply mentions a cancel and the epoch of the second rise or the next one.
- Every steady run (one per arm and model) was `ok`.
- `qwen-ptc_detach-growing-3` was cut at the 35-minute deadline in its first turn and is judged `never_cancelled`.
- No run cancelled another run's job (`foreign_cancel` and `cancelled_by_other` are 0 in every cell).

### Deviations

From `PLAN.md`, written after the batch.

- About 09:00 to 09:10 local time, fast-agent's full unit test suite ran in WSL with `-n auto` for about 6 minutes, so the client shared the CPU in that window.
- `qwen-ptc_detach-growing-3` was cut at the deadline (above).

## Limits

- One task, one server fork, one client, two models. 10 or 12 growing runs per model and arm.
- Neither arm follows the task's event stream. Round 4's `ptc_detach` did, on another build and day, and was on time in 17 of 24. That comparison was not planned.
- Runs share one HF account and three run at once, so a model can list and cancel another run's job. None did in this round.
- Qwen got `reasoning_effort: "high"` from v0.10.80, which round 4 did not send, so its numbers are less comparable with round 4's.
- The labels need each run's `history.json`, which is not committed. The check takes them from `labels.out`.

## Check

No model is called and no key is needed. Run from [`runs/2026-12-07-task-event-streams-round-5/`](../../runs/2026-12-07-task-event-streams-round-5/). `judge_r4.py` reads only the summaries. `labels_r4.py` reads the uncommitted histories, so the second command writes each run's `labels.json` from `labels.out`, the labeller's output from the batch.

```bash
python judge_r4.py runs | diff - judged.out
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r5.py runs | diff - aggregate.out
```

Rerun on 2026-12-08 against the committed summaries: both outputs match `judged.out` and `aggregate.out` line for line.

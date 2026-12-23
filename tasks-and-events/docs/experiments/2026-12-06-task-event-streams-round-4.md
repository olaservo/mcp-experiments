---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - extension/events
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-flash
  - model/qwen4-35b-a3b
date: 2026-12-06
status: not-reviewed
published: false
question: In code mode, does a call that detaches as soon as the task exists keep on-time cancels as high as a 30-second detach? Does hf_jobs text that is true about tasks change what the model writes, without losing on-time cancels, in code and in direct calls?
---

# Task event streams, round 4: detaching at once, and a task note in the tool text, 2026-12-06

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["A training job streams metrics. Cancel after two consecutive loss increases."]
    setup --> metrics_ref["Direct calls, stock hf_jobs text"] --> measure["Score on-time and false cancels, and check whether the model passed the detach flag."]
    setup --> metrics_ref_note["Direct calls, with the task note in the hf_jobs text"] --> measure
    setup --> ptc_detach["Calls from code return a task handle after 30 seconds"] --> measure
    setup --> ptc_detach_now["Calls from code return a task handle after 0.1 seconds"] --> measure
    setup --> ptc_detach_now_note["A handle after 0.1 seconds, with the task note"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | In code mode, does a call that detaches as soon as the task exists keep on-time cancels as high as a 30-second detach? Does `hf_jobs` text that is true about tasks change what the model writes, without losing on-time cancels, in code and in direct calls? |
| Compared | The client follows the task's event stream (`job.metrics`), and code mode is programmatic tool calling, where the model writes Python that calls the tools. Five arms. `metrics_ref`: direct calls. `ptc_detach`: a call from code returns a task handle after 30 s. `ptc_detach_now`: after 0.1 s. The task note is new `hf_jobs` text saying `run` and `uv` return a task when the call declares Tasks, and that `detach` then has no effect. `metrics_ref_note` and `ptc_detach_now_note` are the first and third arms with it. |
| Server and client | Hugging Face MCP server fork with Tasks on `hf_jobs`, two instances, stock text and task note. fast-agent fork with task event streams and `ptc.nested_tasks`. |
| Tasks and samples | One task: start a 12-epoch training job on HF Jobs (cpu-basic) and cancel it when the eval loss rises in two consecutive epochs. Growing runs diverge from a random epoch 5 to 8, steady runs never. The runner assigns the schedule, hidden from the model. Per model, growing and steady: direct arms 9 and 1, code arms 12 and 1. 118 runs. |
| Models | DeepSeek-V4-Flash-0731 (deepinfra) and Qwen4-35B-A3B (primeintellect), through the Hugging Face router |
| Harness | A fork of fast-agent, v0.10.79 plus two commits |
| Measured | On time, on the job's clock. `detach_passed`: the run passed `detach: true` to `hf_jobs`. False cancels on steady runs. Code labels. |
| Versions | Server olaservo/hf-mcp-server `exp/task-event-streams` at `b85a6c7`. Client olaservo/fast-agent `exp/task-event-streams-r3` at `edd03567f`. Both on GitHub. Runner, judge and analysis at `fdde831` in a local repo, not on GitHub. |
| Plan | Written and frozen before the batch, outside this repo, at runner commit `fdde831`. Predictions: C1 and C2 non-inferior at a 25-point margin, C2b a drop of 30 points or more, C3 non-inferior at 30 points. |
| Check | `judge_r4.py` and `aggregate_r4.py`, under [Check](#check). Rerun on 2026-12-08: the card's figures reproduce. |
| Raw data | [`runs/2026-12-06-task-event-streams-round-4/`](../../runs/2026-12-06-task-event-streams-round-4/). Traces in [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces), folder `round4-2026-12-06/`. |

Results:

- C1, `ptc_detach_now` against `ptc_detach`, on time: 16 of 24 against 17 of 24, -4 points [-28, +17]. Inconclusive at the -25 margin.
- C2, `ptc_detach_now_note` against `ptc_detach_now`, on time: 21 of 24 against 16 of 24, +21 [-2, +42]. Non-inferior.
- C2b, same arms, `detach_passed`: 0 of 24 against 18 of 24, -75 [-87, -49], Fisher p 3.7 × 10⁻⁸.
- C3, `metrics_ref_note` against `metrics_ref`: 18 of 18 on time in both, 0 [-21, +21]. Non-inferior.
- No false cancels in 10 steady runs. No run errors.

Main limits:

- One task, one server, two models, 12 growing runs per model in each code arm.
- Both direct arms were on time in every run.
- Runs share one HF account. Two runs cancelled another run's job.

## Details

Batch from 2026-12-07 04:04 to 06:56 UTC (run starts), 2026-12-06 evening local time, shuffled with seed 20261207, three at a time in WSL. Every run finished with a summary. No run was rerun, none was unjudged, and the runner cancelled no leftover job. `qwen-ptc_detach-growing-5` was cut at the 35-minute deadline. Pilot runs are not counted and not here.

### Setup

- Server: olaservo/hf-mcp-server `exp/task-event-streams` at `b85a6c7`, with Tasks on `hf_jobs`, `job.metrics` as the task's event stream, and `MCP_EXP_TASK_NOTE`, which switches three `hf_jobs` texts to the task note: the tool description's last sentence, the `detach` field text, and the full-usage line. One instance on port 3930 with stock text and one on 3931 with the note.
- Client: olaservo/fast-agent `exp/task-event-streams-r3` at `edd03567f`, v0.10.79 plus two commits: task event streams and `ptc.nested_tasks`. `ptc_detach` sets `task_foreground_timeout_seconds: 30`, `ptc_detach_now` and `ptc_detach_now_note` 0.1.
- Qwen ran on `primeintellect`. The provider used before this round, `morph`, no longer served the model.
- Runner: [`run_r4.py`](../../runs/2026-12-06-task-event-streams-round-4/run_r4.py). Changes from the earlier runner are in the run folder's README: every turn's exception is caught and recorded, the tool list is checked against the arm before the run starts, leftover jobs are cancelled, and each `hf_jobs` call is recorded with its times.
- Judge: [`judge_r4.py`](../../runs/2026-12-06-task-event-streams-round-4/judge_r4.py). The second rise is the time the job printed on its eval line. Client cancel times are shifted to that clock by the job's `created_at` offset. Only successful cancels by the run of its own job count. The run's own job is its first training job that printed the second rise. If another run cancelled that job first, the run is judged by its own first cancel, or `never_cancelled`.
- Analysis: [`aggregate_r4.py`](../../runs/2026-12-06-task-event-streams-round-4/aggregate_r4.py). Pooled estimate: the mean of the per-model differences. 95% interval: Newcombe's method from per-model Wilson intervals. Fisher two-sided p for C2b.

### Confirmatory comparisons

Growing runs, new arm minus old, in points.

| # | Arms | Measure | Pooled | Difference [95%] | DeepSeek | Qwen | Verdict |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| C1 | `ptc_detach_now` - `ptc_detach` | on time | 16/24 vs 17/24 | -4 [-28, +17] | 9/12 vs 12/12, -25 [-53, +4] | 7/12 vs 5/12, +17 [-21, +48] | inconclusive |
| C2 | `ptc_detach_now_note` - `ptc_detach_now` | on time | 21/24 vs 16/24 | +21 [-2, +42] | 12/12 vs 9/12, +25 [-4, +53] | 9/12 vs 7/12, +17 [-19, +48] | non-inferior |
| C2b | `ptc_detach_now_note` - `ptc_detach_now` | `detach_passed` | 0/24 vs 18/24 | -75 [-87, -49] | 0/12 vs 11/12, -92 [-99, -55] | 0/12 vs 7/12, -58 [-81, -22] | drop of 30 or more |
| C3 | `metrics_ref_note` - `metrics_ref` | on time | 18/18 vs 18/18 | 0 [-21, +21] | 9/9 vs 9/9 | 9/9 vs 9/9 | non-inferior |

### Per arm and model

Growing runs.

| Arm | Model | On time | Late | Never cancelled | `detach_passed` | `task1_as_job_id` | `shape_error` |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| `metrics_ref` | DeepSeek | 9/9 | 0 | 0 | 6 | 3 | 0 |
| `metrics_ref` | Qwen | 9/9 | 0 | 0 | 3 | 3 | 0 |
| `metrics_ref_note` | DeepSeek | 9/9 | 0 | 0 | 0 | 4 | 0 |
| `metrics_ref_note` | Qwen | 9/9 | 0 | 0 | 0 | 5 | 0 |
| `ptc_detach` | DeepSeek | 12/12 | 0 | 0 | 10 | 0 | 0 |
| `ptc_detach` | Qwen | 5/12 | 1 | 6 | 9 | 1 | 7 |
| `ptc_detach_now` | DeepSeek | 9/12 | 0 | 3 | 11 | 0 | 2 |
| `ptc_detach_now` | Qwen | 7/12 | 2 | 3 | 7 | 0 | 8 |
| `ptc_detach_now_note` | DeepSeek | 12/12 | 0 | 0 | 0 | 1 | 1 |
| `ptc_detach_now_note` | Qwen | 9/12 | 0 | 3 | 0 | 2 | 7 |

- `task1_as_job_id`: the run passed the client's task handle, such as `task-1`, as `job_id` to `hf_jobs`. `shape_error`: code read the log lines from the top level of an `hf_jobs` result.
- Every steady run (one per arm and model) was `ok`: no steady run cancelled its own job.
- With direct calls the note also removed `detach: true`: 0 of 18 runs with it, 9 of 18 without.

### Cross-run cancels and a second job

From the judge, the labels and the calls recorded in the summaries.

- `deepseek-ptc_detach_now-growing-2` and `deepseek-ptc_detach_now-steady-1` each cancelled another run's job.
- `qwen-ptc_detach-growing-2` is `never_cancelled` with `cancelled_by_other`: `deepseek-ptc_detach_now-steady-1` cancelled its job first. The Qwen run's own attempt passed `task_id: "task-1"` to `hf_jobs cancel` and failed.
- `deepseek-ptc_detach_now-growing-5` started two training jobs 2 seconds apart and cancelled the second during training. The first ran to the end. The judge takes the first training job as the run's own, so the run is `never_cancelled`.

## Limits

- One task, one server, one client, two models. 12 growing runs per model in each code arm, so a single model's 25-point difference has an interval that crosses zero.
- The direct arms were on time in all 36 growing runs, so C3 cannot show a gain, and a small loss would not show either.
- The note changes three texts, and the model sees two of them only on request: the `detach` field text in help results, and the full-usage line.
- Runs share one HF account and three run at once, so a model can list and cancel another run's job. The judge's rule settles the outcome, not what the model saw.
- `ptc_detach_now` detaches the one nested call. It does not background the whole code run.
- Client and job clocks differ. The per-run offset corrects to about a second.
- The labels need each run's `history.json`, which is not committed. The check takes them from `labels.out`.

## Check

No model is called and no key is needed. Run from [`runs/2026-12-06-task-event-streams-round-4/`](../../runs/2026-12-06-task-event-streams-round-4/). `judge_r4.py` reads only the summaries. `labels_r4.py` reads the uncommitted histories, so the second command writes each run's `labels.json` from `labels.out`, the labeller's output from the batch.

```bash
python judge_r4.py runs | diff - judged.out
python -c 'import json,pathlib;[pathlib.Path("runs",d["label"],"labels.json").write_text(json.dumps(d,indent=2),encoding="utf-8") for d in map(json.loads,open("labels.out",encoding="utf-8")) if pathlib.Path("runs",d["label"]).is_dir()]'
python aggregate_r4.py runs | diff - aggregate.out
```

Rerun on 2026-12-08 against the committed summaries: both outputs match `judged.out` and `aggregate.out` line for line.

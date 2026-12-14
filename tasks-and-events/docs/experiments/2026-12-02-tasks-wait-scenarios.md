---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - extension/events
  - harness/fast-agent
  - model/deepseek-v4-flash
  - model/glm-5-3-flash
date: 2026-12-02
status: not-reviewed
question: In cases where not every update matters, how do tokens, model calls and latency change when fast-agent's tasks wait returns early on any background update, against returning only on the waited task's events and against no early return?
---

# Tasks wait scenarios, 2026-12-02

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["Wait for a training result with ordinary progress, unrelated updates or a second task. Idle wake is on throughout."]
    setup --> test1["Return on timeout or completion"] --> measure["Measure how long the report takes after completion, plus model calls and tokens."]
    setup --> test2["Also return on the waited task’s events"] --> measure
    setup --> test3["Also return on any background update"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | In cases where not every update matters, how do tokens, model calls and latency change when fast-agent's `tasks wait` returns early on any background update, against returning only on the waited task's events and against no early return? |
| Compared | Three fast-agent clients that differ in when `tasks wait`, the model's call that blocks on a task for up to `wait_sec`, returns. `base`: at `wait_sec` or when the task ends. `narrow`: also when the waited task's event source (`eventSource`, its log lines) delivers. `general`: on any background update, as in evalstate/fast-agent#1141. Every client follows the task's event source and wakes an idle model on new events. |
| Server and client | Fork of hf-mcp-server with Events, Tasks and `eventSource: job.log_lines` on. fast-agent worktrees at three commits. |
| Tasks and samples | Three scenarios with a training job that always converges. `progress`: report its final loss and run token. `unrelated`: the same, while subscribed to a teammate's job that prints every 5 s. `two_tasks`: also report a 70 s validation job's token as soon as it is in. `narrow` was not run on `progress`. 3 runs per cell, 48 runs. |
| Models | DeepSeek-V4-Flash-0731 and GLM-5.3-Flash through the Hugging Face router |
| Harness | A fork of fast-agent, one build per client. Commits are in Versions. |
| Measured | A script judge's pass or fail. Latency: seconds from the job's end on HF to the first reply with its token. Tokens, model calls, turns and `tasks wait` calls. |
| Versions | Server `exp/job-tasks` at `0b0d183`. Clients on `exp/task-event-source-on-1141` at `56045c7b2` (`base`) and `02cb42e9d` (`general`), and on `exp/task-event-source` at `b2c3b9854` (`narrow`). All on GitHub. See [Versions](#versions). |
| Plan | No written plan. Candidate cases and expectations for four comparisons were written in a session message before the runs. |
| Check | `python aggregate.py` in the runs folder. Rerun on 2026-12-08: every figure on the card reproduces. |
| Raw data | [`runs/2026-12-02-tasks-wait-scenarios/`](../../runs/2026-12-02-tasks-wait-scenarios/). Traces: [olaservo/mcp-tasks-hf-jobs-traces](https://huggingface.co/datasets/olaservo/mcp-tasks-hf-jobs-traces/tree/main/tasks-wait-scenarios-2026-12-02) |

Results:

- All 48 runs passed the judge.
- DeepSeek, mean tokens on `base`, `narrow` and `general`: `progress` 41,727, not run and 120,190. `unrelated` 32,246, 149,573 and 490,269. `two_tasks` 37,309, 134,605 and 170,548.
- DeepSeek training latency was 2.1 to 8.4 s in every cell. Validation latency in `two_tasks`: 8.9 to 10.6 s on `base`, 1.4 to 3.8 on `narrow`, 1.1 to 3.8 on `general`.
- GLM made 0 to 8.3 `tasks wait` calls per run on average in each cell. Its mean tokens were 79,690 to 133,628 outside `unrelated` and 253,885 to 387,335 in `unrelated`.

Main limits:

- 3 runs per cell, two models and one server, with no significance test.
- The scenarios were chosen to find costs of returning early.
- The runner failed at its save step in every run. Summaries were rebuilt from fast-agent's sessions and the HF Jobs API, and the `events/poll` and `tasks/get` counts were lost.

## Details

Run on 2026-12-02, one HF account and one machine. Follows [the tasks arm](2026-12-02-tasks-arm-hf-jobs.md), whose scenario needed every update to decide whether to cancel.

### Setup

- Server: olaservo/hf-mcp-server `exp/job-tasks` at `0b0d183`, server C of the tasks arm, with Events, Tasks and `eventSource: job.log_lines` on. `job.log_lines` polls every 10 s.
- Events: the server's event types, which a client subscribes to and fetches with `events/poll`. Tasks: SEP-2663, where a tool call returns a task id that the client checks with `tasks/get`. `eventSource`: the [ext-events#2](https://github.com/modelcontextprotocol/ext-events/pull/2) draft, where a task names an event stream about its own progress.
- Wake: fast-agent starts a new model turn when an event or a task update arrives while the model is idle.
- Scenarios (`jobs.py`, `run_scenario.py`). The training job prints one epoch every 25 s for 12 epochs, then a run token.
  - `progress`: start the training job and report the final loss and run token when it finishes. No stop condition.
  - `unrelated`: as `progress`, while the host has subscribed the agent, with wake on, to the log lines of a teammate's data-prep job that prints a line every 5 s. The instruction says to act on it only if it fails.
  - `two_tasks`: start a quiet 70 s validation job and the training job. Report the validation token as soon as it is in, and the training result when it finishes.
- Clients, worktrees of olaservo/fast-agent on `PYTHONPATH`, all with the same venv:
  - `base`: evalstate/fast-agent#1129 after #1140 was merged, plus the `eventSource` client. `tasks wait` returns at `wait_sec` or when the task ends.
  - `narrow`: the `task_events_v2` client of the tasks arm. `tasks wait` also returns when the waited task's event source delivers.
  - `general`: #1141 on `base`. `tasks wait` returns on any background update, and its result then says "background updates arrived". That result counts as an early return.
- Models: `deepseek-ai/DeepSeek-V4-Flash-0731` on deepinfra and `zai-org/GLM-5.3-Flash` on fireworks-ai, through the HF router. 48 runs from `batch.txt`, launched six at a time in shuffled order.
- Judge: every wanted token appears in an assistant message, and no `hf_jobs cancel` call names the data-prep job. One follow-up question is asked if every job has ended and the answer is not in within 90 s.
- Latency: seconds from the job's `finishedAt` on HF to the first assistant message with its token. The last line prints shortly before `finishedAt`, so a value can be slightly negative.

### Data

From `python aggregate.py`. Means per run, except latencies, which are per run.

| Scenario | Model | Client | Passed | Tokens | Model calls | Turns | `tasks wait` calls | Ended early | Training latency (s) | Validation latency (s) |
| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: | :-- | :-- |
| progress | DeepSeek | base | 3/3 | 41,727 | 5.0 | 1.0 | 1.7 | 0 | 6.6, 5.9, 3.1 | |
| progress | DeepSeek | general | 3/3 | 120,190 | 13.7 | 1.0 | 11.3 | 10.3 | 3.6, 8.4, 3.1 | |
| progress | GLM | base | 3/3 | 79,690 | 10.3 | 9.0 | 0.3 | 0 | 3.6, 4.3, 2.9 | |
| progress | GLM | general | 3/3 | 106,211 | 13.7 | 12.7 | 0 | 0 | 8.0, 3.0, 4.8 | |
| unrelated | DeepSeek | base | 3/3 | 32,246 | 3.7 | 1.0 | 1.0 | 0 | 3.4, 2.8, 7.2 | |
| unrelated | DeepSeek | narrow | 3/3 | 149,573 | 14.3 | 1.0 | 12.0 | 0 | 2.1, 4.3, 4.6 | |
| unrelated | DeepSeek | general | 3/3 | 490,269 | 37.3 | 10.7 | 24.7 | 24.0 | 3.8, 6.5, 5.4 | |
| unrelated | GLM | base | 3/3 | 253,885 | 24.3 | 21.7 | 0.7 | 0 | 2.8, 5.4, 6.3 | |
| unrelated | GLM | narrow | 3/3 | 353,739 | 35.3 | 34.0 | 0 | 0 | 0.5, 5.7, 4.0 | |
| unrelated | GLM | general | 3/3 | 387,335 | 36.7 | 35.3 | 0 | 0 | 5.6, 4.9, 7.4 | |
| two_tasks | DeepSeek | base | 3/3 | 37,309 | 4.3 | 1.0 | 2.0 | 0 | 4.8, 7.4, 5.8 | 8.9, 10.6, 9.9 |
| two_tasks | DeepSeek | narrow | 3/3 | 134,605 | 13.7 | 1.0 | 11.0 | 0 | 4.9, 5.2, 5.7 | 2.5, 1.4, 3.8 |
| two_tasks | DeepSeek | general | 3/3 | 170,548 | 16.3 | 1.0 | 13.3 | 12.7 | 5.6, 4.4, 4.9 | 2.6, 3.8, 1.1 |
| two_tasks | GLM | base | 3/3 | 113,156 | 13.0 | 10.0 | 1.7 | 0 | 6.8, 3.6, 0.7 | 7.3, 9.4, 3.4 |
| two_tasks | GLM | narrow | 3/3 | 128,068 | 14.3 | 9.0 | 4.0 | 0 | 7.0, 4.7, 6.2 | 1.2, 1.2, 2.2 |
| two_tasks | GLM | general | 3/3 | 133,628 | 14.7 | 5.0 | 8.3 | 7.7 | 5.5, 5.1, 4.1 | 1.8, -0.2, 2.0 |

"Ended early" counts `tasks wait` results that say "background updates arrived". Only `general` writes that text, so it is 0 on `narrow` whether or not a wait returned on the task's events.

1. All 48 runs passed the judge. No run cancelled the data-prep job or needed the follow-up question.
2. On `base`, DeepSeek stayed in one turn, made 1 to 2 `tasks wait` calls per run on average, and reported the training result 2.8 to 7.4 s after the job finished.
3. In `progress`, DeepSeek on `general` had 10.3 early returns per run and 2.9 times the mean tokens of `base` (120,190 against 41,727). Training latency was 3.1 to 8.4 s on `general` and 3.1 to 6.6 s on `base`.
4. In `unrelated`, DeepSeek made 24.7 waits per run on `general`, 24.0 of them early, and used 15.2 times the mean tokens of `base` (490,269 against 32,246). On `narrow` it used 4.6 times `base`. Training latency was 2.1 to 7.2 s on all three clients.
5. In `two_tasks`, DeepSeek's validation latency was 8.9 to 10.6 s on `base` and 1.1 to 3.8 s on `narrow` and `general`, at 3.6 and 4.6 times the mean tokens of `base`.
6. GLM called `tasks wait` in 12 of its 24 runs, 9 of them in `two_tasks`. In its other runs it ended its turn and was woken by each event batch. Its mean tokens were 253,885 to 387,335 in `unrelated` and 79,690 to 106,211 in `progress`.
7. Two GLM `base` runs are far below their cells: `glm-progress-base-3` (21,938 tokens) and `glm-unrelated-base-2` (31,877).
8. Over all runs, 164 of 173 `tasks wait` calls on `general` ended early.

### Versions

Checked on 2026-12-08 with `git branch -r --contains` against the local clones' remote-tracking refs, not fetched.

| Part | Repo and branch | Commit | On GitHub |
| :-- | :-- | :-- | :-- |
| Server | olaservo/hf-mcp-server `exp/job-tasks` | `0b0d183` | yes, `exp/job-tasks` |
| Client `base` | olaservo/fast-agent `exp/task-event-source-on-1141` | `56045c7b2` | yes, `exp/task-event-source-on-1141` |
| Client `narrow` | olaservo/fast-agent `exp/task-event-source` | `b2c3b9854` | yes, `exp/task-event-source` |
| Client `general` | olaservo/fast-agent `exp/task-event-source-on-1141` | `02cb42e9d` | yes, `exp/task-event-source-on-1141` |

- `base` is evalstate/fast-agent#1129 at `ccb40f9bd`, after #1140 was merged, plus the `eventSource` client. `general` is `base` plus the commits of #1141.
- `narrow` is on an older #1129 (`1183e313d`) with its own copy of #1140 (`2fecbba06`). It is not an ancestor of `general`.
- Runner and scripts were not in git when run. `run_scenario.py` and `run.sh` were changed after the batch to strip the carriage return in labels, and are copied here as they stand on 2026-12-08.

### Limits

- Three runs per cell, two models, one server. Differences between clients were not tested for significance.
- The scenarios were chosen to find costs of returning early. The tasks arm was chosen to find its benefit.
- In `two_tasks` the model could order its waits. A case where the short task is started second, or ends during a long wait on another task, was not run.
- `batch.txt` had Windows line endings, so every label ended in a carriage return and the runner failed when saving. The runs were rebuilt from fast-agent's saved sessions and the HF Jobs API (`recover.py`). `events/poll` and `tasks/get` counts were not kept. Latency in the rebuilt runs uses HF's `finishedAt`, and HF's and the machine's clocks are compared.
- Six runs saw one to four 429 responses: `deepseek-two_tasks-base-2`, `deepseek-unrelated-narrow-1` and `-3`, `glm-two_tasks-narrow-1`, `glm-unrelated-base-1`, `glm-unrelated-narrow-3`.
- `narrow` differs from `base` and `general` in its #1129 base as well as in the wait. Each early-return client also changes the `tasks` tool's description to say when the wait returns.
- `unrelated` differs from `progress` in the subscription and in the sentences added to the prompt about it.

### Check

No model is called and no key is needed. From `runs/2026-12-02-tasks-wait-scenarios/`:

```bash
python aggregate.py
python -c "import json,glob; S=[json.load(open(f)) for f in glob.glob('runs/*/summary.json')]; g=[s for s in S if s['model_key']=='glm' and s['tasks_wait']['calls']]; print(len(g), sum(s['scenario']=='two_tasks' for s in g)); G=[s for s in S if s['client']=='general']; print(sum(s['tasks_wait']['ended_early'] for s in G), sum(s['tasks_wait']['calls'] for s in G)); print(sorted((s['total_tokens'], s['label']) for s in S if s['model_key']=='glm')[:2])"
```

Rerun on 2026-12-08 against the committed summaries: `aggregate.py` reproduces every figure in the card and the Data table. The second command gives findings 6 to 8 (12 and 9, 164 of 173, and the two GLM runs).

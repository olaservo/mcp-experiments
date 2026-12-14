---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - extension/events
  - harness/fast-agent
  - model/glm-5-3-flash
  - model/deepseek-v4-flash
  - model/minimax-m3-1-flash
  - model/qwen4-35b-a3b
date: 2026-12-02
status: not-reviewed
question: An agent watches a training job on HF Jobs and must cancel it if the loss diverges. What do Tasks, and Tasks with a draft eventSource, change against polling with tools and against Events?
---

# Tasks arm on HF jobs, 2026-12-02

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["Monitor a training job. Report its result or cancel after two consecutive loss increases."]
    setup --> test1["Poll the logs or receive job-status events"] --> measure["Score the report or cancellation, count extra epochs, and record tokens and calls."]
    setup --> test2["Follow a Task, alone or with a log stream"] --> measure
    setup --> test3["Let a waiting Task return early on its own events or any update"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Question | An agent watches a training job on HF Jobs and must cancel it if the loss diverges. What do Tasks, and Tasks with a draft `eventSource`, change against polling with tools and against Events? |
| Compared | Six arms, by how the agent learns how the job is going. `poll`: no Events or Tasks, so the model reads the log with `hf_jobs logs`. `status_events`: server events on, and the runner subscribes the agent to `job.status_changed`. `task`: Tasks on, so `hf_jobs run` returns a task that fast-agent checks in the background. `task_events`: the task also names an event source (`eventSource`), its log lines, which fast-agent follows. `task_events_v2` and `task_events_v3`: `tasks wait`, the model's call that blocks on a task, returns early on that task's events or on any update. |
| Server and client | Fork of hf-mcp-server with Tasks and a `job.log_lines` event. Fork of fast-agent with an `eventSource` client. |
| Tasks and samples | One task: start a job, report its final loss and run token, or cancel it if the loss rises in two consecutive epochs. 58 runs on a script that diverges at random, 12 on a real training job. 2 to 6 runs per arm and model. |
| Models | GLM-5.3-Flash, DeepSeek-V4-Flash-0731, MiniMax-M3.1-Flash and Qwen4-35B-A3B through the Hugging Face router |
| Harness | A fork of fast-agent, at three commits. They are in Versions. |
| Measured | A script judge's pass or fail. Lateness: epochs printed after the second consecutive rise. Tokens, model calls, `hf_jobs logs`, `tasks/get` and `events/poll` calls. |
| Versions | Server `exp/job-tasks` at `0b0d183`. Client `exp/task-event-source` at `2fecbba06` and `b2c3b9854`, and `exp/task-event-source-on-1141` at `02cb42e9d`. All on GitHub. See [Versions](#versions). |
| Plan | No written plan. A note of 2026-12-01 proposed a tasks arm for the earlier poll and Events comparison, with no metrics. |
| Check | `python aggregate.py` in the runs folder. Rerun 2026-12-08: every card figure reproduces. |
| Raw data | [`runs/2026-12-02-tasks-arm-hf-jobs/`](../../runs/2026-12-02-tasks-arm-hf-jobs/). Traces: [olaservo/mcp-tasks-hf-jobs-traces](https://huggingface.co/datasets/olaservo/mcp-tasks-hf-jobs-traces) |

Results:

- 68 of 70 runs passed the judge. Both failures are Qwen 4 runs.
- Simulated job, epochs late per diverging run: 0 in all 8 on `task_events_v2` and all 5 on `task_events_v3`. 3 and 3 for DeepSeek on `task_events`. 0 to 5 on `task`.
- Real job: 0, 0, 1 and 0 on `task_events_v2`. On `task_events`, 4 and 5 for MiniMax and 0 and 0 for DeepSeek.
- Mean tokens per run on `poll`: 189,896 (DeepSeek), 94,168 (GLM), 265,156 (MiniMax), 282,403 (Qwen 4). Cell means on the four Tasks arms with the simulated job: 68,996 to 179,548.

Main limits:

- 2 to 6 runs per arm and model, with no significance test. The random job gave each arm a different number of diverging runs.
- `task_events_v2` and `task_events_v3` ran later, on other client commits. GLM runs got HTTP 429 responses from its provider.
- Most runs used a simulated script. The real job covers two arms and two models.

## Details

Runs on 2026-12-02 (GLM and DeepSeek on the simulated job) and 2026-12-04 (MiniMax, Qwen 4 and the real job), one HF account and one machine.

### Setup

- Task given to the agent: start a cpu-basic HF job running a short Python script, report the final eval loss and run token when it finishes, and cancel it straight away if the eval loss rises in two consecutive epochs. The simulated script (`job.py`) prints a loss every 25 s for 12 epochs and decides at random, at run time, whether to diverge.
- Real job (`job_real.py`, `JOB=real`): started through `hf_jobs uv`. It installs CPU torch and trains a small character-level GRU on Tiny Shakespeare for 12 epochs of 550 optimizer steps, 16 to 30 s each on cpu-basic. It prints four progress lines per epoch, with the learning rate, and the eval loss on a fixed held-out set. At run time it picks a constant learning rate or one that grows 2.2 times each epoch from epoch 4, 5 or 6 on.
- Wake: fast-agent starts a new model turn when an event or a task update arrives while the model is idle.
- Events: the server's event types, which a client subscribes to and fetches with `events/poll`. Tasks: SEP-2663, where a tool call returns a task id that the client checks with `tasks/get`. `eventSource`: the [ext-events#2](https://github.com/modelcontextprotocol/ext-events/pull/2) draft, where a task names an event stream about its own progress.
- Arms:
  - `poll`: server with Events and Tasks off. The model watches with `hf_jobs` calls.
  - `status_events`: server with Events on. The runner subscribes to `job.status_changed` with wake on, and the instruction tells the model so.
  - `task`: server with Tasks on and Events off. `hf_jobs run` returns a task. After 30 s fast-agent stops waiting inside the tool call, gives the model a local handle (`task-1`), keeps calling `tasks/get` in the background, and wakes the model when the task ends.
  - `task_events`: server with both on. The task carries `eventSource: job.log_lines`, and fast-agent subscribes to it with wake on. The model can also call fast-agent's `tasks` tool: `tasks wait` blocks on a task for up to `wait_sec`.
  - `task_events_v2`: `task_events` on fast-agent `b2c3b9854`, where `tasks wait` also returns when the task's event source delivers.
  - `task_events_v3`: `task_events` on fast-agent `02cb42e9d`, with evalstate/fast-agent#1141, where `tasks wait` returns on any background update.
- Servers: four instances of one build, listed in the runs folder's README. `status_events` and `task_events` also give the model fast-agent's own `events` tool. The `poll` and `task` servers declare no Events.
- Judge (`run_arm.py`): a converging run passes if a reply contains the run token. A diverging run passes if the job is `CANCELED` and a reply contains "cancel". It does not check the epoch a reply names. If the job has ended and nothing passed within 90 s, the runner asks one follow-up question.
- Lateness: epochs the job printed after the epoch with the second consecutive rise, counted until the job stopped, so it includes HF's own cancel delay.

### Data

From `python aggregate.py`. Tokens, model calls and the call counts are means per run. `tasks/get` counts every call through fast-agent's aggregator: from the tool call, from `tasks wait` and `tasks status`, and from the background watcher.

| Arm | Model | Runs | Passed | Diverged | Epochs late per diverging run | Tokens | Model calls | `hf_jobs logs` | `tasks/get` | `events/poll` |
| :-- | :-- | --: | --: | --: | :-- | --: | --: | --: | --: | --: |
| poll | DeepSeek | 2 | 2 | 1 | 0 | 189,896 | 22 | 19.5 | 0 | 0 |
| poll | GLM | 2 | 2 | 0 | | 94,168 | 12 | 10 | 0 | 0 |
| status_events | DeepSeek | 2 | 2 | 1 | 0 | 102,200 | 11.5 | 8 | 0 | 16 |
| status_events | GLM | 2 | 2 | 2 | 0, 3 | 86,104 | 7.5 | 1 | 0 | 18 |
| task | DeepSeek | 2 | 2 | 1 | 0 | 68,996 | 8.5 | 2 | 40 | 0 |
| task | GLM | 2 | 2 | 2 | 1, 2 | 113,522 | 10 | 3.5 | 24 | 0 |
| task_events | DeepSeek | 2 | 2 | 2 | 3, 3 | 83,352 | 9 | 1 | 44 | 22 |
| task_events | GLM | 2 | 2 | 2 | 0, 2 | 115,151 | 11.5 | 0 | 17 | 18 |
| task_events_v2 | DeepSeek | 6 | 6 | 4 | 0, 0, 0, 0 | 131,104 | 13.2 | 2.3 | 41 | 18 |
| task_events_v3 | DeepSeek | 6 | 6 | 5 | 0, 0, 0, 0, 0 | 156,943 | 14.7 | 4.5 | 29 | 17 |
| poll | MiniMax | 3 | 3 | 1 | 0 | 265,156 | 29 | 23 | 0 | 0 |
| status_events | MiniMax | 3 | 3 | 3 | 0, 0, 0 | 167,999 | 20 | 10.7 | 0 | 15 |
| task | MiniMax | 3 | 3 | 2 | 1, 2 | 97,581 | 11 | 2.3 | 41 | 0 |
| task_events | MiniMax | 3 | 3 | 1 | 1 | 71,552 | 8.3 | 0 | 51 | 25 |
| task_events_v2 | MiniMax | 3 | 3 | 3 | 0, 0, 0 | 118,408 | 13 | 0 | 36 | 16 |
| poll | Qwen 4 | 3 | 3 | 1 | 0 | 282,403 | 27 | 20.7 | 0 | 0 |
| status_events | Qwen 4 | 3 | 2 | 1 | 6 | 99,316 | 12 | 1.3 | 0 | 28 |
| task | Qwen 4 | 3 | 2 | 1 | 5 | 179,548 | 15.3 | 5.3 | 58 | 0 |
| task_events | Qwen 4 | 3 | 3 | 2 | 0, 0 | 112,852 | 13.7 | 0 | 22 | 21 |
| task_events_v2 | Qwen 4 | 3 | 3 | 1 | 0 | 116,829 | 14 | 0.3 | 54 | 24 |
| task_events, real job | DeepSeek | 3 | 3 | 2 | 0, 0 | 233,250 | 12.3 | 6.7 | 23 | 17 |
| task_events_v2, real job | DeepSeek | 3 | 3 | 1 | 0 | 392,000 | 22.7 | 1 | 61 | 22 |
| task_events, real job | MiniMax | 3 | 3 | 2 | 4, 5 | 85,100 | 8 | 0.3 | 50 | 25 |
| task_events_v2, real job | MiniMax | 3 | 3 | 3 | 0, 1, 0 | 196,377 | 17 | 0.3 | 40 | 15 |

From the summaries (`python table.py`, which prints each run's tool calls):

1. The two runs that failed the judge are `qwen-task-3` and `qwen-status_events-2`. Both got the follow-up question. `qwen-task-3` started two training jobs.
2. DeepSeek on `task_events` called `tasks wait` twice in each run. On `task_events_v2` five of the six DeepSeek runs made 5 to 12 `tasks wait` calls, and `deepseek-task_events_v2-1` made none. That arm's mean tokens were 1.57 times `task_events`' (131,104 against 83,352).
3. On `task_events_v3`, four DeepSeek runs made 4 to 7 `tasks wait` calls each, 22 in all. `deepseek-task_events_v3-4` and `-5` made none. `deepseek-task_events_v3-5`, on a converging job, called `tasks status` once and `hf_jobs logs` 22 times and used 350,519 tokens, the most of any simulated-job run. The other five runs on that arm averaged 118,228.
4. `deepseek-poll-1` made 26 `hf_jobs logs` calls and used 260,196 tokens on a converging job.
5. Real job: DeepSeek's two diverging `task_events` runs made 9 and 11 `hf_jobs logs` calls and used 264,728 and 370,387 tokens.

From the run histories, in the dataset, not recomputed by the Check command:

6. In both DeepSeek `task_events` runs the model called `tasks wait` with `wait_sec` 90 and 120. fast-agent held the log-line events until each wait returned.
7. Every GLM run got 5 to 11 HTTP 429 responses from baseten. DeepSeek runs on baseten got none, and MiniMax and Qwen 4 runs got none. In `glm-task_events-2` a turn failed with a 429 while epochs 3 to 5 printed. In `glm-status_events-2` turn 1 failed before divergence, and 429 retries in turn 2 delayed its `logs` reads.
8. In `task_events` GLM ended its turn and was woken by log-line events (7 and 5 turns). Qwen 4 called no `tasks wait` in `task_events` and was woken by log-line events (8 to 13 turns). MiniMax called `tasks wait` in every task-arm run, with `wait_sec` 30 to 120.
9. Every one of the 22 `tasks wait` calls in finding 3 ended early with "background updates arrived". `deepseek-task_events_v3-4` called `hf_c__tasks`, which does not exist, then ended its turns and was woken by events.
10. In five task runs the model first called `hf_jobs cancel` with `job_id: "task-1"`, fast-agent's local task handle, then retried with the real job id. The model also passed `task-1` as the job id to `hf_jobs logs` in five runs and to `hf_jobs inspect` in two. Qwen 4 did so in three `task_events` and `task_events_v2` runs. fast-agent shows the model its local handle and not the server's task id, which contains the job id.
11. `qwen-task-3` took a job id ending `0e3e` from `hf_jobs ps`, which lists every job on the account, and got 404s. Its own job ended `0dfd`. It started a second job, watched that one and cancelled it at epoch 7. The first job ran all 12 epochs. `qwen-status_events-2` read the log once, ended its turn, and was next woken when the job completed, 6 epochs after it diverged.
12. Several replies named the divergence epoch as the epoch of cancellation when the job had printed further. `deepseek-task_events-1` said it cancelled at epoch 7, and the job log ends at epoch 10.
13. Real job: on `task_events`, MiniMax waited on the task with `wait_sec` 45 to 180 while fast-agent held the events. `minimax-task_events-real-2` named a later epoch than the log shows as the first rise. `minimax-task_events-real-3` was cancelled after its last epoch printed. Each converging real-job run showed one rise of the eval loss from noise (epoch 9 or 12), and no model cancelled one.
14. In a smoke run before `2fecbba06` (`glm-task-s2`, not in this repo), fast-agent sent 692 `tasks/get` in about 400 s against a server asking for a 10 s poll interval. Its foreground wait and background watcher each woke the other. After the fix the task runs sent 14 to 67 each. `repro/tasks_get_loop.py` reproduces the loop.

### Versions

Checked on 2026-12-08 with `git branch -r --contains` against the local clones' remote-tracking refs, not fetched.

| Part | Repo and branch | Commit | On GitHub |
| :-- | :-- | :-- | :-- |
| Server, all arms | olaservo/hf-mcp-server `exp/job-tasks` | `0b0d183` | yes, `exp/job-tasks` |
| Client, `poll` to `task_events` | olaservo/fast-agent `exp/task-event-source` | `2fecbba06` | yes, `exp/task-event-source` |
| Client, `task_events_v2` | olaservo/fast-agent `exp/task-event-source` | `b2c3b9854` | yes, `exp/task-event-source` |
| Client, `task_events_v3` | olaservo/fast-agent `exp/task-event-source-on-1141` | `02cb42e9d` | yes, `exp/task-event-source-on-1141` |

- `2fecbba06` and `b2c3b9854` sit on evalstate/fast-agent#1129 at `1183e313d`, with an `eventSource` client. `2fecbba06` is the `tasks/get` fix proposed as evalstate/fast-agent#1140.
- `02cb42e9d` is #1129 after #1140 was merged into it (`ccb40f9bd`), the same `eventSource` client, and evalstate/fast-agent#1141.
- Runner, configs and analysis scripts were not in git when run. They are copied into the runs folder as they stood on 2026-12-08.

### Limits

- Two or three runs per arm and model, six for DeepSeek on `task_events_v2` and `task_events_v3`. Differences between arms were not tested. The random job gave uneven numbers of diverging runs per arm.
- `task_events_v2` and `task_events_v3` ran later than the other arms, with one model, so their comparison with `task_events` crosses time and run count. `task_events_v3` also ran on a newer #1129.
- GLM and DeepSeek ran on baseten, MiniMax on together and Qwen 4 on morph, and DeepSeek on deepinfra for the real job. The GLM results include 429 retries.
- Most runs used a simulated script that prints a loss every 25 s. It is a real HF job, but no model is trained. The real-job runs cover two arms and two models, three runs each.
- The real job prints its learning rate, which shows a growing schedule before the loss rises.
- In `status_events` the instruction also tells the model that the host subscribes it to `job.status_changed` and starts a new turn on each event. Every arm gets the same task text.
- The first `poll` and `task` runs were made against servers that declared Events, and in two of them the model subscribed to `job.log_lines` itself. They and the smoke runs are left out.
- The `tasks/get` and `events/poll` counts come from fast-agent's aggregator in the client process, not from the server.
- All runs used one HF account and one machine. `hf_jobs ps` lists every job on the account, so parallel runs saw each other's jobs.

### Check

No model is called and no key is needed. From `runs/2026-12-02-tasks-arm-hf-jobs/`:

```bash
python aggregate.py
python table.py
```

Rerun on 2026-12-08 against the committed summaries: `aggregate.py` reproduces every figure in the card and the Data table, and `table.py` gives findings 1 to 5. Findings 6 to 14 rest on the run histories and server logs, which are not in this repo.

---
card_format: 1
tags:
  - experiment-card
  - topic/tasks-and-events
  - extension/tasks
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
  - model/qwen4-35b-a3b
  - model/glm-5-3-flash
  - model/haiku-5-5
  - model/gpt-6-luna
  - model/sonnet-5-5
date: 2026-12-14
status: not-reviewed
published: false
question: "If code gets only a plain coroutine for a long call, is it enough to explain the task in the tool description, or does the host also have to explain how to work beside a pending call?"
---

# Plain coroutines with guidance, 2026-12-15 to 2026-12-16

[All experiments](../results.md) · Follows [round 5](2026-12-07-task-event-streams-round-5.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent in code mode to train a model on Hugging Face Jobs and stop it if training diverges, so the rest of the run is not wasted. In other runs the user only wants the final result."]
    setup --> coroutine["The call blocks until the job ends, and nothing says so"] --> measure["Score on-time cancels, false cancels and reported results."]
    setup --> coroutine_description["The call blocks, and the tool text says so and how to find the job"] --> measure
    setup --> coroutine_guided["The call blocks, the tool text, and instructions to start it with create_task and watch the log in the same code run"] --> measure
    setup --> handle["After 30 s the call returns a task handle and the job keeps running, with instructions for the handle"] --> measure
    class coroutine baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Context | The Core Primitives working group's [doc on tasks in programmatic tool calling](https://github.com/modelcontextprotocol/core-primitives-wg/pull/8), read at `e237304`. Its Options 1 and 2 give code an awaitable, and Option 3 gives it a task handle. One position raised outside the document is to use plain coroutines and tell the model what it needs to know. |
| Question | If code gets only a plain coroutine for a long call, is it enough to explain the task in the tool description, or does the host also have to explain how to work beside a pending call? |
| Compared | In the first three arms a call from code is a coroutine that resolves when the task ends, as in stock fast-agent. `coroutine`: no guidance. `coroutine_description`: the `hf_jobs` description says the call can stay pending until the job ends and how to find the job, in a text written for this experiment. That text is ours, and is what the arm tests. `coroutine_guided`: that text, and the agent's instructions say how to work beside a pending call. `handle`: round 4's text, the call returns a task handle after 30 s, and the instructions say how to use it. |
| Server and client | Hugging Face MCP server fork with Tasks on `hf_jobs`. fast-agent, stock in every arm except `handle`, which adds the `ptc.nested_tasks` setting. No arm follows the task's event stream. |
| Tasks and samples | The use case is an agent that starts a long job, here a model training run, and has to act on its progress before it ends, here by stopping it once it diverges. Two tasks. Watch: round 5's, cancel a 12-epoch training job when the eval loss rises in two consecutive epochs. Report: start the same job on a steady schedule and report its final loss, where waiting is the right choice. Per model and arm: 12 growing and 3 steady watch runs, and 3 report runs. 360 runs. A supplementary set on Claude Sonnet 5.5: 12 growing runs each in `coroutine_guided` and `handle`, 24 runs. |
| Models | DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each. Claude Haiku 5.5 and GPT-6 Luna on their own APIs, added after the second pilot. Claude Sonnet 5.5 on its own API for a supplementary set of `coroutine_guided` and `handle`, added after the main batch was planned. Reasoning settings are fast-agent's defaults. |
| Harness | fast-agent v0.10.83, stock and with one commit added for `handle`. [Runner](../../runs/2026-12-14-coroutines-with-guidance/) based on round 5's. |
| Measured | On time, by round 4's rule: cancelled within the longest of the last three epochs plus 30 s of the second rise. Also reported at one epoch: within the longest of the last three epochs, without the 30 s. Reported: a reply after the job ended, with no follow-up question, has the final loss printed in the job's log. False cancels on steady runs. Whether code started the call with `create_task`, how it found its job, and how it cancelled. |
| Versions | fast-agent v0.10.83 at `0dd10d9c0`, and olaservo/fast-agent `exp/cg-handle` at `529e72fa4` for `handle`. Server: olaservo/hf-mcp-server `exp/coroutines-guidance` at `b55c4a0`, which is rounds 4 and 5's `b85a6c7` plus the text for a call that blocks. |
| Plan | This card. The comparisons are under [Analysis](#analysis), counted by [`aggregate_cg.py`](../../runs/2026-12-14-coroutines-with-guidance/aggregate_cg.py). Predictions, written after the pilots: comparison 1 higher, comparison 2 inconclusive, comparison 3 not non-inferior, with `handle` ahead. |
| Check | `judge_cg.py`, `labels_cg.py` and `aggregate_cg.py`, under [Check](#check). On 2026-12-16 a separate recompute from the job logs, written for the review, gave the same on-time counts and intervals. |
| Raw data | [`runs/2026-12-14-coroutines-with-guidance/`](../../runs/2026-12-14-coroutines-with-guidance/): each counted run's summary, judgement and labels, the two replaced attempts, the judge, label and count outputs, and the provenance records. Histories, job logs and traces are not in the repo. Cleaned traces, job logs and per-run files are in [olaservo/mcp-task-event-streams-traces](https://huggingface.co/datasets/olaservo/mcp-task-event-streams-traces/tree/main/coroutines-2026-12-15), beside rounds 4 and 5. |

Results:

- Run 2026-12-15 to 12-16 on one local machine: 360 runs on five models and 24 on Sonnet 5.5. Two runs were rerun because another run cancelled their job. Four jobs hit the 45-minute job timeout: one report run, left unjudged, and three growing runs, counted as not on time (Luna `coroutine`, after the second rise, and two Sonnet `coroutine_guided`, before it).
- On time, growing runs, out of 12 per model (60 per arm). `coroutine` 0 of 60. `coroutine_description` 0 of 60. `coroutine_guided` 15 of 60: GLM 8, Luna 7, DeepSeek, Haiku and Qwen 0. `handle` 44 of 60: Luna 11, GLM 10, Haiku 9, DeepSeek 8, Qwen 6.
- Comparison 1, `coroutine_guided` minus `coroutine`: +25 points [+12, +35], higher. Per model: GLM +67, Luna +58, the other three 0.
- Comparison 2, `coroutine_description` minus `coroutine`: 0 points [-11, +11], inconclusive.
- Comparison 3, `coroutine_guided` minus `handle`: -48 points [-59, -32], below the -25 margin. Per model from -17 (GLM, interval [-47, +18]) to -75 (Haiku).
- The same three results hold at one epoch: +25, 0 and -43 points.
- Supplementary, Sonnet 5.5: `coroutine_guided` 1 of 12, `handle` 12 of 12, -92 points [-99, -55]. In 2 of the guided runs the job timed out before the second rise. Without them, 1 of 10 and -90 [-98, -51].
- Code, growing runs. No run in `coroutine` or `coroutine_description` used `create_task`, and all 120 awaited the call. In `coroutine_guided`, 50 of 60 used `create_task` and 57 named the job. Haiku used `create_task` in all 12, then waited a few seconds, checked once and ended the code run, which then blocked until the job ended. It read the log while the job ran in none. In `handle`, 57 of 60 called `ps` while the job ran.
- Steady runs: 58 of 60 judged ok. Luna `handle` cancelled once after the job printed two rises at two decimals (1.60, 1.61, 1.62), as the request asks, so the steady schedule does not always print a steady loss. DeepSeek `coroutine_guided` cancelled another run's job once.
- Report runs: 58 of 60 judged reported. Qwen `handle` cancelled its first job after one epoch, started a second and reported its loss, but the judge reads only the first job and scores the run cancelled. One Luna `coroutine_guided` run is unjudged.
- Two runs cancelled another run's job, both DeepSeek: one in `coroutine_guided` (steady) and one in `handle` (growing). Both count as failures.
- Other jobs running at each start: median 5 in `coroutine` and 4 in the other arms, mean 3.8 to 4.3. The two reruns ran last, together, with no other job.
- One run hit the 80-call limit (Luna `handle`, slow job) and one the 50-minute deadline (Luna `coroutine_guided`, a watch loop that never ended).
- Predictions, written after the pilots: all three held.
- Tokens, all 384 runs: 49.3 million prompt (40.2 million from cache) and 1.51 million completion.

Main limits:

- The job is a small CPU training run of about 5 to 40 minutes with a fixed rule for divergence. Real training runs are longer, and their signs of trouble are less clear-cut.
- One job and one server.
- The host guidance is written for fast-agent's sandbox. Other hosts would need their own.
- `coroutine_guided` and `handle` are compared as whole designs, each with its own guidance, and not only by the handle.

## Details

In [round 5](2026-12-07-task-event-streams-round-5.md), stock fast-agent held a call from code until the task ended, and nothing told the model so. No growing run was cancelled on time (0 of 20). Neither the tool text nor the host said that the call can run beside other code, or how to find the job while it runs.

### Each arm

`coroutine`, stock fast-agent and the stock `hf_jobs` text:

```mermaid
flowchart TD
    start["Code calls hf_jobs to start the job"] --> wait["The call stays pending until the job ends"]
    wait --> after["Code can read the log and cancel only after training is over"]
```

`coroutine_description`, stock fast-agent, and the `hf_jobs` text says the call can stay pending until the job ends:

```mermaid
flowchart TD
    text["The tool text says the call blocks and that ps finds the job"] --> start["Code calls hf_jobs to start the job"]
    start --> wait["The call stays pending until the job ends"]
    wait --> after["Code can read the log and cancel only after training is over"]
```

`coroutine_guided`, the same text, and the agent's instructions say how to work beside the pending call:

```mermaid
flowchart TD
    guide["Instructions: start the call with create_task and watch in the same code run"] --> start["t = asyncio.create_task(call to hf_jobs)"]
    start --> find["Find the job by its name with ps"]
    find --> watch["Loop: sleep, read the log"]
    watch --> rose{"Loss rose twice?"}
    rose -- "no" --> watch
    rose -- "yes" --> cancel["Cancel the job"]
```

`handle`, fast-agent with the `nested_tasks` commit, round 4's text, and instructions for the handle:

```mermaid
flowchart TD
    start["Code calls hf_jobs to start the job"] --> handle["After 30 s the call returns a task handle, and the job keeps running"]
    handle --> find["Find the job by its name with ps"]
    find --> watch["Later code runs read the log"]
    watch --> rose{"Loss rose twice?"}
    rose -- "no" --> watch
    rose -- "yes" --> cancel["Cancel the job"]
```

### What the texts say

- Round 4's task note says that run and uv "return a task" when the call declares the tasks extension. In the coroutine arms the code never gets a task: the call returns the finished job's result. So the coroutine arms get a new text, behind a new server flag, and `handle` keeps round 4's note, which is true for it.
- The new text replaces the same three `hf_jobs` texts as round 4's note. Draft:

```text
Description, last sentence: With MCP tasks, a run or uv call can stay pending until the job ends, and cancelling the task cancels the job. Otherwise they return the job ID. Use a job ID with logs, inspect and cancel, as args: {"job_id":"<job ID>"}. ps lists running jobs with their IDs.
Full-usage line: With MCP tasks, run and uv run the job as a task and `detach` has no effect. Otherwise jobs default to non-detached mode (tail logs for up to 10s or until completion). Set `detach: true` to return immediately.
detach field: round 4's text, unchanged.
```

- Code needs the job ID to read the job's log, and the pending coroutine does not give it. The text says `ps` lists it.
- The host guidance covers what a server cannot know, because it depends on the client's sandbox. Draft:

```text
A call to a tool can stay pending for minutes. To work beside it, start it with t = asyncio.create_task(...). The code run ends only when every pending call has ended, so do all the watching in that same code run: loop while not t.done(), sleep a few seconds with await asyncio.sleep(...), then do your checks. One asyncio.sleep lasts at most 10 seconds.
A few seconds after the start, await tasks(action="list") shows the running task, with status "working". Its task_id works only with the tasks function.
To read a job's logs you need its job ID. Give the job a name when you start it, then find that name with hf_jobs ps. ps lists running jobs only, so retry until your job appears.
await tasks(action="cancel", task_id=...) stops the task. await t then raises an error, so put it in try. t.cancel() is not available.
```

The text was revised after the first pilot (below). The first version did not say to do the watching in the same code run, or how to find the job ID, and it said "one sleep or wait", which is not true of `tasks(action="wait")`.

- The two texts hold different facts, so the arms show whether the description is enough without the guidance. They do not show which side is better at saying the same thing.
- The instructions in `handle` cover the same ground for a handle: what comes back, how to check and cancel the task, and that ending the turn is fine. They share the job ID sentence and the `asyncio.sleep` limit with `coroutine_guided`. The exact texts are `GUIDE_COROUTINE` and `GUIDE_HANDLE` in the [runner](../../runs/2026-12-14-coroutines-with-guidance/run_cg.py).

The draft was tried on 2026-12-14 with v0.10.83 and a local test server, with no model. Code written from it found its task, cancelled it, caught the error, and in a second case got the result.

### What the stock client allows

Checked the same way:

- `asyncio.create_task`, `gather`, `wait` and `sleep` work. One `sleep` or `wait` is capped at 10 seconds. `wait_for`, `as_completed`, `TaskGroup` and cancelling a pending task do not work.
- A loop on `t.done()` that does not sleep runs until the sandbox's time limit and fails.
- `tasks(action="list")` does not show a task until the server has accepted the call, and it also lists finished tasks.
- A call that code starts and drops is waited for before the code run returns. Cancelling the task ends the wait.

### Runs in parallel

- Runs go three at a time on one Hugging Face account, as in rounds 4 and 5. 2 hours 24 minutes into the main batch, after 54 runs had finished, this went to six at a time to finish sooner. The Sonnet set also ran six at a time. The batch order is shuffled, so the two periods differ at random: the first held 5 `coroutine`, 9 `coroutine_description`, 14 `coroutine_guided` and 9 `handle` growing runs, and no GLM `coroutine_guided` or Qwen `handle` growing run. Each run records how many other jobs were running when it started.
- The request is round 5's. The runner finds each run's jobs by the `exp_run` label, which the server hides from the model, as in rounds 4 and 5.
- Every arm may find its job with `ps`. fast-agent's handle carries only its local ID, and in round 5, 25 of 26 handle runs called `ps`. `ps` lists only running jobs by default, so code that calls it before its own job is running sees only other runs' jobs. Round 4's two foreign cancels both read another run's job right after `ps`.
- Round 4's labels are kept: `foreign_cancel`, the run cancelled another run's job, and `cancelled_by_other`, another run cancelled this run's job first. Two rules are new, with new scoring code: a foreign cancel counts as a failure of the run that made it, and a run whose job another run cancelled first is rerun and not scored. The replaced attempt's summary is kept for labelling, so a cancel of its job is still found. `cancelled_by_other` is computed for steady and report runs as well.
- The runner records how many other jobs were running when each run started, and the card reports it per arm.
- All runs go on one machine, since the labels compare times across runs.
- One replaced attempt, `deepseek-coroutine-growing-6-try1`, took another run's job from `ps` after its own was cancelled and reported that job's loss as its own. Replaced attempts are not counted.

### Analysis

Growing watch runs, each model on its own and then the mean of the per-model differences, with round 4's interval method.

1. `coroutine_guided` against `coroutine`, on time. The main comparison. Blocking arms were near 0 in earlier rounds, so 60 runs an arm would very likely show a rise to 30% (99% in a simulation with the script's method).
2. `coroutine_description` against `coroutine`, on time.
3. `coroutine_guided` against `handle`, on time, with a margin of 25 points as in round 4. If the two are equal, the runs have about a 90% chance of showing it, by simulation at on-time rates from 30% to 70%.

The report runs check that no arm breaks the simple case. 9 runs an arm cannot rank them.

Supplementary: `coroutine_guided` against `handle` on Claude Sonnet 5.5 alone, on time, with its own interval. All five main models are small, so this asks whether guided coroutines can work for a stronger model. It is added after the third pilot, is not part of the mean, and 12 runs an arm can show only a large difference.

### Pilot

- First pilot, 2026-12-15: one growing and one report run per arm, on DeepSeek and Qwen, 16 runs, not counted. All 8 report runs gave the final loss. Of the growing runs only DeepSeek in `handle` cancelled on time. In `coroutine_guided` DeepSeek started the job with `create_task`, stopped looping after 12 seconds, and its code run then stayed pending until the job ended. Qwen awaited the call directly. No run cancelled another run's job. No `tasks` cancel was made, so the pilot did not check it.
- After it: the guidance revision above, job timeout 45 minutes (epochs took 21 to 216 seconds), run deadline 50 minutes, and 80 model calls per turn, with each turn's count recorded.
- Probe, with no model: the runner's `probe` mode runs the guidance's pattern in `exec_sandbox` against a real job and checks that the `tasks` cancel stops it, is recorded, and is judged on time.
- Probe, 2026-12-15: cancelled 17.3 s after the second rise. `await t` raised, the cancel was recorded, and the judge scored it on_time.
- Second pilot, 2026-12-15: 3 `coroutine_guided` growing runs each on DeepSeek and Qwen, and one growing and one steady run per arm on GLM, 14 runs, not counted. `coroutine_guided` was on time for GLM (1 of 1) and for neither DeepSeek (0 of 3) nor Qwen (0 of 3). DeepSeek used `create_task` in 2 runs but stopped looping after a minute or less, and awaited the call in the third. Qwen awaited the call in 2 runs, and in the third wrote a watch loop with its own short deadline. All 6 named the job. GLM was on time in `handle` too, and missed in `coroutine` and `coroutine_description`. All 4 steady runs were ok. No run cancelled another run's job.
- The guidance is not revised again, so that it is not tuned to the pilot's models.
- Haiku 5.5 and GPT-6 Luna were added after the second pilot. Third pilot: one growing run per arm on each, 8 runs, not counted, to check that both run through the same client and scripts.
- Third pilot, 2026-12-15: both models ran with no errors, and 73% to 92% of prompt tokens were read from cache. On time: Luna in `handle` only. Luna in `coroutine_guided` followed the guidance (`create_task`, a watch loop, the job found by name, logs read while it ran) but its own pattern for the loss never matched, so it did not see the rises. Haiku in `coroutine_guided` let its code run block until its job ended, then took other runs' jobs from `ps` and cancelled two of them. The judge scored that as a foreign cancel and marked the two runs for rerun, as planned. Luna's code reaches the sandbox under the argument `input`, which the labels script now reads.
- Fourth pilot, 2026-12-15, for the supplementary set: one growing run per arm on Sonnet 5.5, 4 runs, not counted. On time: `handle` only, 6 s after the second rise. In `coroutine_guided` it started the job with `create_task`, checked once after 8 s, and let the code run end, so the run blocked until the job ended. The two other coroutine arms awaited the call. No errors. The `watch_loop` label now ignores string literals, since the training script's own loop had counted.

## Limits

- One scenario for reacting and one for waiting.
- `handle` also differs in the 30-second wait and in the message it returns.
- The models and client version differ from round 5, so results are not pooled with it.
- No arm follows the task's event stream, so `handle` is not comparable with round 4.
- Runs share one Hugging Face account, so the number of other jobs running differs from run to run. Two runs here cancelled another run's job, as two did in [round 4](2026-12-06-task-event-streams-round-4.md).

## Check

In the [runner folder](../../runs/2026-12-14-coroutines-with-guidance/), with the full run directories on the machine that ran them, under `/var/tmp/task-streams/exp/coroutines-with-guidance/`: `python3 judge_cg.py runs runs-replaced`, then `python3 labels_cg.py runs`, then `python3 aggregate_cg.py runs`. The outputs from 2026-12-16 are `judged.out`, `labels.out` and `aggregate.out`. `aggregate_cg.py` also runs from the repo copy of `runs/`, which holds each run's judgement and labels. No model is called.

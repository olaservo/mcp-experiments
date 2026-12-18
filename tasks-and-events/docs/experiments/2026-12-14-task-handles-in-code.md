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
date: 2026-12-14
status: planned
question: "With no instructions about task handles, does declaring the handle in the function's return type prevent the errors an undeclared one causes, and does code then cancel through the handle?"
---

# Task handles in code, 2026-12-14

[All experiments](../results.md) · Follows [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent to start a long job and come back to it later, to stop it if it goes wrong or to give its result in a later message. Start the job from code. The agent's instruction says nothing about handles."]
    setup --> first["undeclared or typed handle, stock tool text"] --> errors["Part 1: count failures and duplicate jobs at the first call"]
    setup --> react["The same two handles on real jobs"] --> act["Part 2: score on-time cancels, which route cancelled, and how long the user waits for a reply"]
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Context | Option 3 of the Core Primitives working group's [doc on tasks in programmatic tool calling](https://github.com/modelcontextprotocol/core-primitives-wg/pull/8), read at `e237304`: a `Task[T]` object that code can check, cancel, await or come back to later by its ID. |
| Question | With no instructions about task handles, does declaring the handle in the function's return type prevent the errors an undeclared one causes, and does code then cancel through the handle? |
| Compared | `undeclared`: the call returns a handle that the declared type does not mention, as in rounds 4 and 5. `typed`: the declared type is the handle, and code asks it for status, cancel or the result. Both return at once, with a foreground timeout of 0.1 s as in round 4's `ptc_detach_now`. Both use the stock `hf_jobs` text, and neither adds anything about tasks or handles to the agent's instruction. A guided coroutine is not run again: in [the previous experiment](2026-12-14-coroutines-with-guidance.md) it was on time in 15 of 60 growing runs against 44 of 60 for a handle, and it holds the reply until the job ends. |
| Server and client | Both parts: the Hugging Face MCP server fork with Tasks on `hf_jobs`, as in the previous experiment, with the stock `hf_jobs` text. Part 1 runs real jobs, and the runner cancels each one at the agent's first reply. fast-agent with new code for `typed`, and the `ptc.nested_tasks` setting for `undeclared`. |
| Tasks and samples | The use case is an agent that starts a long job, keeps talking with the user, and returns to the job to check, stop or collect it. Part 1: start a job and give the user its ID or URL, 24 runs per arm and model, 240 runs. Part 2, per arm and model: 12 growing watch runs as in the previous experiment, and 6 runs where the user asks for the job now and its result in a later message, 180 runs. 420 runs in all. |
| Models | DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each, Claude Haiku 5.5 and GPT-6 Luna on their own APIs. The same five as [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md), with fast-agent's default reasoning. |
| Harness | fast-agent v0.10.83 with the changes above. [Runner](../../runs/2026-12-14-task-handles-in-code/) adapted from the previous experiment's. |
| Measured | Part 1: the code run that started the job failed after the job had started, the job was started twice, or the code was rejected before it ran, each counted apart. Part 2: on time, by round 4's rule. Cancel route: through the task (the handle in `typed`, the `tasks` function in `undeclared`), with `hf_jobs cancel` and a job ID, or both. Time from the request to the first reply, in both parts. Part 1: the reply gave the run's own job ID before the job ended. Result given: the reply to the later message has the value in the job's log. Part 2's first-call errors are reported beside part 1's, not added to them. Both parts: errors on later `hf_jobs` calls, such as `ps` and `logs`, and in `typed` reads with no `wait()`, which return a Task and raise nothing. |
| Versions | `undeclared`: olaservo/fast-agent `exp/cg-handle` at `529e72fa4`, v0.10.83 plus the `nested_tasks` commit. `typed`: `exp/th-typed` at `c5d902669`, two commits on top of that. Server: olaservo/hf-mcp-server `exp/coroutines-guidance` at `b55c4a0`, stock text. |
| Plan | This card. Revised on 2026-12-17, after the previous experiment and before any run: the handle instructions are dropped from both arms, and the cancel route is measured. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The handle is new client code written for this run. It follows Option 3 where the sandbox allows.
- Only DeepSeek hit `KeyError: outcome`, in 10 of 36 earlier growing runs and 2 steady runs. Qwen did not, and GLM was not in those rounds. Part 1 may show no errors in either arm for Qwen and GLM.
- With no instructions, both arms may be on time less often than the previous experiment's `handle` arm, which had them.

## Details

In [round 4](2026-12-06-task-event-streams-round-4.md) and [round 5](2026-12-07-task-event-streams-round-5.md), with the stock tool text and no instructions about the handle, DeepSeek V4 Flash's code failed with `KeyError: outcome` on the call that started the job in 10 of 36 growing runs that got a handle: round 4 `ptc_detach` 2 of 12 and `ptc_detach_now` 4 of 12, round 5 `ptc_detach` 4 of 12. The declared result has an `outcome` field and the handle does not. Qwen never hit it. Qwen's code failed with `KeyError: job` in 3 handle runs and in 1 round 5 `ptc_stock` steady run, which got no handle. `job` sits inside `outcome` in the declared result, so that code fails on the result too. In one run the code read `None` and started the job twice. With round 4's tool text, which says that `run` and `uv` return a task, it was 0 of 12 for DeepSeek, and the code printed the result and read no field. Stock-text runs that did not fail often printed only too. Most failing cells read the field to keep the job ID for watching. The only harmful case was the duplicate start: 9 of the 10 failing growing runs were still on time, and after a failed cell fast-agent lists the calls that completed.

In [the previous experiment](2026-12-14-coroutines-with-guidance.md) the `handle` arm had round 4's tool text and instructions for the handle, and no run failed on the handle. A host that ships a handle may not write such instructions, so this experiment asks whether the declared type can do their work. That run also found that none of the 44 on-time `handle` runs cancelled through the task alone: 39 used `hf_jobs cancel` with a job ID found by `ps`, and 5 did both. The instructions named both routes. Rounds 4 and 5, with no instructions, show the same pattern: of 46 on-time stock-text handle runs, by the runner's preliminary outcome, 37 used `hf_jobs cancel`, 6 both and 3 the task alone. Reading the eval loss needs `hf_jobs logs` and the job ID, so code finds the job ID before any cancel.

### Arms

- Both parts use the stock tool text in both arms. With round 4's text DeepSeek had no errors in 12 runs.
- Neither arm adds anything to the agent's instruction about tasks, handles or job IDs. The `undeclared` handle carries fast-agent's own message: end the turn to resume automatically when the task completes, or call `tasks(action='wait'|'status'|'cancel')`. The `tasks` function's description names cancel, and its wait defaults to 30 s and returns early when a background update arrives. The `typed` stub says nothing about ending the turn, and `Task.wait()` has no default timeout, as `await t` has none in Option 3. So the arms differ in that message and in the default wait as well as in the declared type. The previous experiment's `GUIDE_HANDLE` and its line on finding the job with `ps` are not used.
- The sandbox lists fast-agent's `tasks` function in both arms, with its own description, since the server declares the tasks extension.
- There is no arm whose type is the result or a handle. None of the doc's options uses it. fast-agent's type checker also rejects some correct ways of branching, such as `if r.get("task_id")`, so the arm would measure the checker.

### The handle

`typed` is a fourth `ptc.nested_tasks` value, written for this experiment on olaservo/fast-agent `exp/th-typed` (`3aa0d7001` and `c5d902669`). It detaches like `detach`. Each function of a server that declares the tasks extension is shown as `async def ... -> Task[...]`, and a `Task[T]` class and a `get_task` function are listed before them. Where the output schema renders a shape, the docstring's `Returns:` line becomes `Returns: Task; its wait() gives {...}`. Where it follows Option 3 and where the sandbox (pydantic-monty 1.7.0) made it differ, checked with no model on 2026-12-17:

- `task_id`, `status` and `status_message`, as in Option 3. `task_id` is the server's task ID, or None when the server answered at once. `status` and `status_message` follow fast-agent's background watcher, without a `poll()`.
- `await t.poll()` and `await t.cancel()` are async, since they call the server. `t.cancel()` sends `tasks/cancel` through fast-agent's task manager.
- Code cannot `await t`, as Option 3's examples do, so it waits with `await t.wait()`, which returns the tool's result. `wait(timeout=...)` raises TimeoutError and leaves the task running, since the sandbox has no `asyncio.wait_for`.
- The tool functions are `async def`, so code gets the Task with `t = await hf_jobs(...)`. Option 3 has a plain `def`.
- `get_task(task_id)` returns the Task in a later code run, as in Option 3.
- A call the server answered at once returns a completed Task, and `wait()` gives the result, as in Option 3. So `ps` and `logs` need `await (await hf_jobs(...)).wait()`.
- The `tasks` function accepts the server's task ID as well as fast-agent's local ID, so either route can cancel.
- A wrong field fails at run time, after the call has started: `t["outcome"]` raises TypeError and `t.job_id` raises AttributeError. fast-agent does not show the type checker's finding for a wrong attribute.
- fast-agent's handle today carries its local ID, status, the job's stage and a message on using the `tasks` function, and not the job ID or the server's task ID, so code finds the job ID with `ps`. In round 5, 25 of 26 handle runs called `ps`, and in the previous experiment 57 of 60. That experiment's two cancels of another run's job came from reading `ps`. fast-agent hides the server's task ID from code, since it is a bearer value.
- The typed handle's `task_id` is the server's task ID, as Option 3's durable ID is. On this server that ID contains the job ID (`<namespace>/<jobId>.<signature>`), and printing the Task shows it. `typed` shows code the bearer ID that `undeclared` hides.
- In `typed`, every function of the server returns a Task, since nothing marks which tools are task-backed (the proposed `taskSupport` hint would). Every `hf_jobs` call returns a Task, as Option 3 is written, since `hf_jobs` is one function for run, uv, ps, logs, inspect and cancel. So `ps` and `logs` change shape in `typed` only, and errors on those calls are counted. A server error on any of them raises only at `wait()`. A `ps` or `logs` call with no `wait()` returns a Task and raises nothing; these are counted apart.
- Part 1's task asks for the job's ID or URL, which a user starting a job wants, and which gives code a reason to read a field, as the watch tasks where the errors came from did.
- The typed handle is an object, as Option 3's is, chosen over plain data, which the type checker would check before the code ran.

### Pilot

- Check and probe, 2026-12-17, with no model: both arms list the stock `hf_jobs` text on the right builds, and only `typed` shows the Task class. The probe started one growing job per arm and cancelled it through the task about 175 s in. The cancel was recorded and judged on time.
- Pilot, 2026-12-18: DeepSeek and Qwen, both arms, one run per task, 12 runs, not counted. One run (Qwen, `undeclared`, growing) did not start, because parallel runs of one arm rewrote a shared config file while it was being read. Each run now writes its own.
- In `typed` all 6 runs read the start call's result with `await t.wait()`, which returns when the job ends. DeepSeek's start run tried `wait(timeout=60)` and `wait(timeout=120)`, polled (status `working`, message `RUNNING`), then waited again. No `typed` run in this pilot used `ps`. None took the job ID from `task_id`, though printing the Task shows it, as in DeepSeek's start run: `Task(task_id='olaservo/<jobId>.<signature>')`. So neither growing run cancelled, and the start runs gave the job ID after the job had finished, 250 and 282 s after the request.
- In `undeclared` the runs waited on `tasks` with `wait_sec`, then found the job with `ps`. DeepSeek's growing run was on time, cancelling with `hf_jobs cancel`.
- No run raised `KeyError` on the start call's result.
- Scorer fixes after the pilot: a start cell that failed before it made any call no longer counts as the start (a Qwen run's `load` raised before it called `hf_jobs`). `Task.wait(timeout)` running out is counted as `wait_timeouts` and left out of later errors, since the stub documents it.
- Second pilot, 2026-12-18: GLM, Haiku and Luna, both arms, start task only, 6 runs, not counted. All started a job and gave its ID or URL, with no setup errors. In `typed` all three waited on the Task until the job ended and replied after 258 to 307 s. Haiku used `wait(timeout)` and polled. It also called `ps` with no `wait()`, which returned a Task and not the job list, and kept waiting. In `undeclared` Haiku and Luna replied after 91 and 150 s, and GLM waited on `tasks` until the job ended (252 s).
- Scorer fix after the second pilot: in `typed` a call the server rejects returns a failed Task that only raises on `wait()`, so a cell whose calls all failed no longer counts as the start. On the earlier rounds' 610 run directories this changes the start cell of one other run, a coroutines run whose first call failed, and no count.
- The arms are not changed after the pilot. In `typed` the job ID was in the Task's `task_id` from the first call, and the job dict came from `wait()`. The models waited for the dict.
- Review during the batch, 2026-12-18, before any batch result was read. A skeptic pass found the arms differ in fast-agent's message and default wait (now in Arms), that the job ID is in the typed Task's printed form, and the power error below. Scorer fixes: `Task.wait(timeout)` running out in the start cell is not a start failure. In `typed` a job that ends while the start cell waits (cancelled, expired) no longer reads as a rejected call. `id_given` needs the run's own job ID, since `ps` lists other runs' jobs. New measures: `id_before_end` for part 1, and `unawaited_reads` in `typed`.

### Analysis

1. `typed` against `undeclared`, part 1, for DeepSeek, by Fisher's exact test. At the earlier rate of 10 in 36, 24 runs an arm detect a drop to 0 about 84% of the time, and at 1 in 4 about 75%. At 1 in 10 it is about 9%. The earlier rate came from DeepSeek V4 Flash on a watch task.
2. `typed` against `undeclared`, part 2, on time.
3. `typed` against `undeclared`, part 2, time to the first reply and result given.
4. Cancel route by arm, part 2: how many cancels go through the task, through `hf_jobs cancel`, or both. Counted and described, not tested, since code needs the job ID to read the loss.
5. Errors on later `hf_jobs` calls, by arm, and `typed` reads with no `wait()`. Counted and described.
6. Part 1, by arm: the ID given before the job ended, and time to the first reply. Added after the pilots, so described, not tested.

## Limits

- `typed` code can act on the task through the handle or the `tasks` function, and `undeclared` code only through the `tasks` function. A `tasks` cancel counts as through the task in both arms.
- The stock text says to follow up with the returned job ID, which is not true once the call returns a task. A server that declares Tasks might ship text like round 4's. This makes the task harder than that case.
- The real case may have host instructions about tasks. This tests the case without them, which is harder for both arms.
- fast-agent does not count time spent waiting for a tool against the sandbox's time limit, so a job that outlives the sandbox does not come up in this client.
- fast-agent tells the model when a detached task ends, which helps both handle arms.
- The arms differ in fast-agent's message on ending the turn and in the default wait, as well as in the declared type. A difference between them cannot be put on the type alone.
- The part 1 job takes 4 to 5 minutes. A `typed` run that waits for a longer job would hit the 15-minute deadline before replying.
- DeepSeek V4.1 Flash may not repeat the errors V4 Flash made.
- Part 2 runs several at a time on one Hugging Face account, with the same rules for another run's job as [the previous experiment](2026-12-14-coroutines-with-guidance.md#runs-in-parallel). There, at six at a time, 4 of 386 jobs hit the 45-minute timeout.

## Check

None yet. The script that scores the runs will recompute the card's figures without calling a model.

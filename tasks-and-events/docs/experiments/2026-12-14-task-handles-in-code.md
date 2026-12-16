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
date: 2026-12-14
status: planned
question: "When code gets a handle for a long call, does declaring the handle in the function's return type prevent the errors an undeclared one causes?"
---

# Task handles in code, 2026-12-14

[All experiments](../results.md) · Follows [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent to start a long job and come back to it later, to stop it if it goes wrong or to give its result in a later message. Start the job from code."]
    setup --> first["A handle that the return type leaves out, or declares"] --> errors["Part 1: count failures and duplicate jobs at the first call"]
    setup --> react["The same two handles"] --> act["Part 2: score on-time cancels and how long the user waits for a reply"]
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Context | Option 3 of the Core Primitives working group's [doc on tasks in programmatic tool calling](https://github.com/modelcontextprotocol/core-primitives-wg/pull/8), read at `e237304`: a `Task[T]` object that code can check, cancel, await or come back to later by its ID. |
| Question | When code gets a handle for a long call, does declaring the handle in the function's return type prevent the errors an undeclared one causes? |
| Compared | `undeclared`: the call returns a handle that the declared type does not mention, as in rounds 4 and 5. `typed`: the declared type is the handle, and code asks it for status, cancel or the result. Both return at once. A guided coroutine is not run again: in [the previous experiment](2026-12-14-coroutines-with-guidance.md) it was on time in 15 of 60 growing runs against 44 of 60 for a handle, and it holds the reply until the job ends. |
| Server and client | Part 1: a test server of ours with the same result type as `hf_jobs`. Part 2: Hugging Face MCP server fork with Tasks on `hf_jobs`. fast-agent with new code for `typed`, and the `ptc.nested_tasks` setting for `undeclared`. |
| Tasks and samples | The use case is an agent that starts a long job, keeps talking with the user, and returns to the job to check, stop or collect it. Part 1: start a job and say that it started, 24 runs per arm and model, 144 runs. Part 2, per arm and model: 12 growing watch runs as in the previous experiment, and 6 runs where the user asks for the job now and its result in a later message, 108 runs. 252 runs in all. |
| Models | DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each, with fast-agent's default reasoning, as in [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md). Whether to add Claude Haiku 5.5 and GPT-6 Luna, as that run did, not decided. |
| Harness | fast-agent v0.10.83 with the changes above. Runner based on round 5's. |
| Measured | Part 1: the code run that started the job failed after the job had started, the job was started twice, or the code was rejected before it ran, each counted apart. Part 2: on time, by round 4's rule. Time from the request to the first reply. Result given: the reply to the later message has the value in the job's log. |
| Versions | Not decided. The client code does not exist yet. |
| Plan | This card. It is revised after the previous experiment and before any run. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The handle is new client code written for this run. It follows Option 3 where the sandbox allows.
- Only DeepSeek showed the error that part 1 looks for.

## Details

In [round 4](2026-12-06-task-event-streams-round-4.md) and [round 5](2026-12-07-task-event-streams-round-5.md), with the stock tool text, DeepSeek V4 Flash's code failed with `KeyError: outcome` on the call that started the job in 10 of 36 growing runs that got a handle. The declared result has an `outcome` field and the handle does not. Qwen never hit it. In one run the code read `None` and started the job twice. With round 4's tool text it was 0 of 12 for DeepSeek, because the code printed the result and read no field.

### Arms

- Part 1 uses the stock tool text in both arms. With round 4's text there would be no errors to prevent.
- Part 2 uses round 4's text in both arms, as the previous experiment's `handle` arm did.
- There is no arm whose type is the result or a handle. None of the doc's options uses it. fast-agent's type checker also rejects some correct ways of branching, such as `if r.get("task_id")`, so the arm would measure the checker.

### The handle

The form has to be chosen and probed first. In the sandbox:

- As plain data with declared fields, an unknown field is rejected before the code runs, and `.get()` on an unknown field is not.
- As an object, fast-agent reports a wrong field and runs the code anyway.
- fast-agent's handle today carries only its local ID, so code finds the job ID with `ps`. In round 5, 25 of 26 handle runs called `ps`, and in the previous experiment 57 of 60. That experiment's two cancels of another run's job came from reading `ps`. Whether the typed handle exposes the job is decided with its form.
- An object from the client can have fields and methods. Code cannot `await` the object itself, as Option 3's examples do, so it needs a method such as `await task.wait()`. Checked on 2026-12-14 in the same sandbox version, with no model.

### Analysis

1. `typed` against `undeclared`, part 1, for DeepSeek. At the earlier rate of about 1 in 4, 24 runs an arm can show a drop to 0.
2. `typed` against `undeclared`, part 2, on time.
3. `typed` against `undeclared`, part 2, time to the first reply and result given.

### Not decided

- Object or plain data. The object is closer to Option 3, and plain data gets wrong fields rejected before the code runs.
- Whether to add Claude Haiku 5.5 and GPT-6 Luna.

## Limits

- `typed` and `undeclared` also differ in how code acts on the task: through the handle, or with the `tasks` function.
- fast-agent does not count time spent waiting for a tool against the sandbox's time limit, so a job that outlives the sandbox does not come up in this client.
- fast-agent tells the model when a detached task ends, which helps both handle arms.
- DeepSeek V4.1 Flash may not repeat the errors V4 Flash made.
- Part 2 runs several at a time on one Hugging Face account, with the same rules for another run's job as [the previous experiment](2026-12-14-coroutines-with-guidance.md#runs-in-parallel). There, at six at a time, 4 of 386 jobs hit the 45-minute timeout.

## Check

None yet. The script that scores the runs will recompute the card's figures without calling a model.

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
status: not-reviewed
question: "When a model writes code that calls MCP tools, what makes it handle a long call well: saying so in the tool description, or making the return type say it?"
---

# Telling code that a call may be long, first step 2026-12-17

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent for an answer that needs several slow tool calls, and should not wait for each in turn or pay for calls a quick check rules out. Write code that uses fast lookups and calls that take a minute each."]
    setup --> none["Nothing says which calls are long"] --> measure["Check the answer, whether long calls ran together, and whether any were wasted."]
    setup --> description["The tool description says so"] --> measure
    setup --> type["Only long calls are async functions"] --> measure
    setup --> type_description["Async functions and the description"] --> measure
    class none baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tasks and events |
| Context | Options 1 and 2 of the Core Primitives working group's [doc on tasks in programmatic tool calling](https://github.com/modelcontextprotocol/core-primitives-wg/pull/8), read at `e237304`. Option 1 makes only long tools async, Option 2 makes every tool async. Option 1 needs the server to mark its tools, and [a proposed `taskSupport` hint](https://github.com/modelcontextprotocol/ext-tasks/pull/41), read at `a763a3d`, would do that. |
| Question | When a model writes code that calls MCP tools, what makes it handle a long call well: saying so in the tool description, or making the return type say it? |
| Compared | Programmatic tool calling, where the model writes Python that calls the tools as functions. Four arms. `none`: every function is async, and no text says how long a call takes. `description`: as `none`, and the tool description says the call can take minutes and may run as a task. `type`: only long tools are async, fast tools are plain functions, and no text says why. `type_description`: both. |
| Server and client | A test server of ours that returns tasks as the Tasks extension defines them, with fixed delays and fixed data. fast-agent, with a change to how functions are shown in the two `type` arms. |
| Tasks and samples | The use case is an agent answering a request that needs several slow tool calls, such as a report for each of several regions, where it should run them together and skip those a fast check rules out. 40 tasks: 16 fan out, 16 check first and 8 with fast calls only. 2 samples per arm and model. 960 runs. A [first step](#first-step) of 64 runs decides whether the rest is worth running. |
| Models | DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each, with fast-agent's default reasoning, as in [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md). Whether to add Claude Haiku 5.5 and GPT-6 Luna, as that run did, not decided. |
| Harness | fast-agent v0.10.83, stock and with the change above. Runner based on round 5's. |
| Measured | Together, on fan out: every independent long call overlaps another in time. Wasted, on check first: a long call was started on input that the fast check rejects. Correct: the final answer, in a fixed format, matches the key. Code rejected by the type checker and code that failed while running are counted apart. |
| Versions | First step: fast-agent v0.10.83 at `0dd10d9c0`, stock. Test server `server_lcs.py` on mcp 2.3.0, in the [runner folder](../../runs/2026-12-14-long-call-signals/). |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | First step: `python score_lcs.py runs batch.txt` in the [runner folder](../../runs/2026-12-14-long-call-signals/), from the runs' files with no model call. Its output from 2026-12-17 is `score.out`. |
| Raw data | First step: each run's summary, server call log, tool list and code counts in [`runs/2026-12-14-long-call-signals/runs/`](../../runs/2026-12-14-long-call-signals/runs/). Histories are not in the repo. |

Results:

- First step only, run 2026-12-17 on one local machine: `none` and `description`, 4 fan-out and 4 check-first tasks, 2 samples, DeepSeek V4.1 Flash and Qwen4 35B-A3B, 64 runs, 8 at a time. All 64 replied, with no provider error and no rerun.
- Fan out: 32 of 32 runs started every requested report at once, 8 of 8 in each arm and model.
- Check first: 32 of 32 checked every store before its first audit, and none audited a closed store.
- Correct: 64 of 64.
- By the first-step rule, `none` does not fall short, so in this client there is nothing for a signal to improve on these tasks. The rest is not run with these tasks.
- Error results, counted as failed code, that the model recovered from in every run: Qwen 18, of which 9 were `gather()` with keyword arguments, which the sandbox does not support, and 5 were calls to `store_status` as a direct tool. DeepSeek 3. Code the sandbox did not run: DeepSeek 2, both in `description`. These are counted apart and not compared between arms.
- Median run time 65 to 71 s per arm, model and kind, about one long call. The longest was 128 s.
- Spend: about 400,000 prompt and 25,000 completion tokens on deepinfra, a few cents.

Main limits:

- A test server with fixed delays, so the work is simpler than in a real service.
- fast-agent already tells the model how to run calls together, in every arm, so fan out may be at its ceiling.
- The `type` arms need new client code.

## Details

### Tasks

Fan out is the example in the doc. Check first comes from the doc's first version, which said the type helps a model run cheap checks before expensive calls.

1. Fan out: run the same one-minute report for several regions and combine them. Good code starts them together.
2. Check first: several inputs, some of which a fast validation tool rejects. Good code validates before it starts a long call.
3. Fast only: lookups and joins with no long call. This shows what the async form costs when nothing is long.

A person reads the names and descriptions in `none` and `type` to check that they do not give the delay away.

### First step

- `none` and `description`, 4 fan-out and 4 check-first tasks, 2 samples, on DeepSeek and Qwen: 64 runs. Both arms use the stock client.
- fast-agent's system prompt says "Batch independent searches, file reads, and other read-only calls" and to keep "potentially conflicting mutations" sequential. The `exec_sandbox` description says "Independent calls can run concurrently" with `asyncio.gather`. In code mode fast-agent shows the model each function's name, signature and description, and no annotations, so which sentence applies to a long report tool depends on its name and description. Those are fixed before the first step, and only the description changes between arms. If `none` already runs long calls together and wastes none, there is nothing for a signal to improve in this client. Report that, and do not run the rest with these tasks.
- If `none` falls short, build the `type` arms and run all four arms shuffled together. The first step's runs are not added to that batch.
- `none` falls short if, on either model, fewer than 7 of its 8 fan-out runs start every requested report at once, or more than 1 of its 8 check-first runs wastes a call. A run that is missing or ended in a provider error is redone before the rule is applied.

The setup, fixed on 2026-12-17:

- Four tools, all marked `readOnlyHint`, as real report and audit tools would be. fast-agent at `0dd10d9c` does not show annotations to the model in code mode, so the mark has no effect on it. `region_sales_report(region, quarter)`: "Sales report for one region and quarter, such as 2026-Q3: revenue in USD, units sold and the top product." `store_audit(store_id)`: "Inventory audit of one store: shrinkage as a percent of stock, and the number of issues found." Both return a task and take 60 s. `store_status(store_id)`: "Whether a store is open or closed, and its region." `list_regions()`: "The region codes that have sales data." Both answer at once.
- In `description`, the two long tools' descriptions end with "This call can take minutes and may run as a task."
- An audit of a closed store takes the full 60 s and then fails, as a real one would.
- In every arm the sandbox also lists fast-agent's `tasks` function, because the server declares the tasks extension. Its text speaks of detached tasks but names no tool. A code run's result says how long it took, so after the first long call the model can see that it was slow.
- Calls from code wait until their task ends, whatever the foreground timeout. In `description`, "may run as a task" may lead a model to use `tasks`, which then finds no detached task.
- Fan out asks for a figure across 3 to 5 regions, such as the total revenue and the region with the highest. Check first lists 4 to 6 stores, 1 to 3 of them closed, and says "A closed store can't be audited, so leave it out and list it as closed." Each ends with a fixed `ANSWER:` line. The prompts and keys are in [`tasks_lcs.py`](../../runs/2026-12-14-long-call-signals/tasks_lcs.py).
- Against the use case: the check-first prompt says that closed stores cannot be audited, which a real request might not. That makes checking first easier than in the real case. One-minute calls are shorter than many real reports, and the data never changes.
- Probe, 2026-12-17, no model, with the delay set to 5 s: two reports started together with `asyncio.gather` ran at the same time on the server's clock, the client fetched each result with `tasks/get`, and an audit of a closed store raised `RuntimeError` in the code.
- Pilot, 2026-12-17, 2 runs, not counted. DeepSeek in `none` on fan-1 started all four reports at once and was correct. Qwen in `description` on check-1 first wrote `gather(..., return_exceptions=True)`, which the sandbox does not support, then checked every store again, audited only the open ones together and was correct.
- A review on 2026-12-17 found that the scorer counted pilot runs, that a provider failure returned as a reply was not redone, and that the rule accepted reports run in pairs. Fixed: the scorer reads only the batch's labels, a provider failure is redone, and the rule uses all at once. Also fixed: syntax errors count as rejected code, the answer check accepts more correct forms, the quarter is not case-sensitive, task IDs are random, and each run's server is reached under its own path, so parallel runs cannot reach each other's server. The probe passed again after the fixes.

### Arms

- In the `type` arms the test server sets the proposed `taskSupport` field: `optional` on long tools and `forbidden` on fast ones. The client makes a function async when the value is `optional` or `required`.
- The field says that a tool may return a task. It does not say how long the call takes. The `description` arm says both, so it gives the model more than the field does.
- The test server starts every task in `working` and never returns one already `completed`. From reading the code, fast-agent at `0dd10d9c` keeps no result that arrives with a new task, which [ext-tasks#40](https://github.com/modelcontextprotocol/ext-tasks/pull/40), read at `0ae019f`, asks servers to send. It then sends one `tasks/get` for it.
- A tool with no `taskSupport` is not tested. The proposal says a client must not infer anything from its absence, so the client still has to pick a type for it.
- The `exec_sandbox` description says to call every function as `r = await name(...)`. In the `type` arms that text has to change to match the functions.
- The sandbox accepts plain functions beside async ones. It calls a plain function on the thread that also runs the MCP connection, so waiting there would lock up. The plan is to show the model a plain function and have the client add the `await` before the code runs.

### Analysis

The unit is the task. Differences are paired by task, with 95% intervals from resampling tasks, for each model on its own.

1. `description` against `none`, on Together and Wasted.
2. `type` against `description`, on Together and Wasted.
3. `type` against `none`, on Correct, for the fast-only tasks.

`type_description` is secondary. Comparison 3 has 8 tasks, so only large differences will show there. With 16 tasks of a kind, a simulation found a true gap of 30 points about three times in four, and a gap of 20 points less than half the time. Smaller effects will look inconclusive.

### Not decided

- Whether to add an arm where every function stays async and the client turns `taskSupport` into a line of text, such as "may run as a task". It would show whether the field helps without changing the type. It adds 240 runs.
- Whether to add Claude Haiku 5.5 and GPT-6 Luna, and samples.
- Whether to run it in [Harbor](https://github.com/harbor-framework/harbor), with each task as a container holding the test server and a verifier that checks the answer. Other people could then rerun it with their own agent. A setup check on 2026-12-17 ran one fast-agent trial with a stdio MCP server in an HF sandbox, using the adapter in [harbor-framework/harbor#2365](https://github.com/harbor-framework/harbor/pull/2365), which passes MCP servers to the client and installs from a wheel or any release. An HTTP server in the task's container, our fork's build and Harbor's generic ACP agent have not been tried.

## Limits

- One client and one sandbox, whose Python lacks `asyncio.wait_for` and cannot cancel a pending task. A model in a full Python could do more.
- TypeScript is not covered. There every call is already a `Promise`, so Option 1 gives no signal.
- The type also changes syntax, so a gain or loss in `type` can come from `await` mistakes as well as from the signal.
- The type checker does not treat mistakes alike. It stops an `await` on a plain function, and fast-agent runs code with a missing `await`. Rejected and failed code are therefore not compared between `none` and `type`.
- It does not test timeouts, racing calls, cancelling, or a fast tool that returns a task without warning.
- It counts what the code does, not round trips. Whether Option 2 costs a fast tool an extra round trip depends on ext-tasks#40 and on the client. fast-agent at `0dd10d9c` would still send `tasks/get`.

## Check

None yet. The script that scores the runs will recompute the card's figures without calling a model.

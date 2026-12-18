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
question: "When a model writes code that calls MCP tools, what makes it handle a long call well: saying so in the tool description, or making the return type say it?"
---

# Telling code that a call may be long, 2026-12-14

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent for an answer that needs several slow tool calls, and should not wait for each in turn or pay for calls a quick check rules out. Write code that uses fast lookups and calls that take a minute each."]
    setup --> none["Nothing says which calls are long"] --> measure["Check the answer, whether long calls ran together, and whether any were wasted."]
    setup --> desc["The tool description says so"] --> measure
    setup --> type["Only long calls are async functions"] --> measure
    setup --> both["Async functions and the description"] --> measure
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
| Check | First step: [`score_lcs.py`](../../runs/2026-12-14-long-call-signals/score_lcs.py), from the runs' files with no model call. |
| Raw data | None yet |

Results:

- Planned. No runs yet.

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
- fast-agent's system prompt says "Batch independent searches, file reads, and other read-only calls" and to keep "potentially conflicting mutations" sequential. The `exec_sandbox` description says "Independent calls can run concurrently" with `asyncio.gather`. Which sentence applies to a long report tool depends on its name and annotations, which are fixed before the first step and are the same in every arm. If `none` already runs long calls together and wastes none, there is nothing for a signal to improve in this client. Report that, and do not run the rest with these tasks.
- If `none` falls short, build the `type` arms and run all four arms shuffled together. The first step's runs are not added to that batch.
- `none` falls short if, on either model, fewer than 7 of its 8 fan-out runs are together, or more than 1 of its 8 check-first runs wastes a call.

The setup, fixed on 2026-12-17:

- Four tools, all marked `readOnlyHint`, as real report and audit tools would be. That puts them under the system prompt's sentence on batching read-only calls. `region_sales_report(region, quarter)`: "Sales report for one region and quarter, such as 2026-Q3: revenue in USD, units sold and the top product." `store_audit(store_id)`: "Inventory audit of one store: shrinkage as a percent of stock, and the number of issues found." Both return a task and take 60 s. `store_status(store_id)`: "Whether a store is open or closed, and its region." `list_regions()`: "The region codes that have sales data." Both answer at once.
- In `description`, the two long tools' descriptions end with "This call can take minutes and may run as a task."
- An audit of a closed store takes the full 60 s and then fails, as a real one would.
- Fan out asks for a figure across 3 to 5 regions, such as the total revenue and the region with the highest. Check first lists 4 to 6 stores, 1 to 3 of them closed, and says "A closed store can't be audited, so leave it out and list it as closed." Each ends with a fixed `ANSWER:` line. The prompts and keys are in [`tasks_lcs.py`](../../runs/2026-12-14-long-call-signals/tasks_lcs.py).
- Against the use case: the check-first prompt says that closed stores cannot be audited, which a real request might not. That makes checking first easier than in the real case. One-minute calls are shorter than many real reports, and the data never changes.
- Probe, 2026-12-17, no model: two reports started together with `asyncio.gather` ran at the same time on the server's clock, the client fetched each result with `tasks/get`, and an audit of a closed store raised `RuntimeError` in the code.
- Pilot, 2026-12-17, 2 runs, not counted. DeepSeek in `none` on fan-1 started all four reports at once and was correct. Qwen in `description` on check-1 checked every store, audited only the open ones and was correct.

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
- Whether to run it in [Harbor](https://github.com/harbor-framework/harbor), with each task as a container holding the test server and a verifier that checks the answer. Other people could then rerun it with their own agent. The first setup step checks whether Harbor can run fast-agent with an MCP server: its fast-agent adapter in `evalstate/harbor` does not pass MCP servers to the client and installs a pinned release unless given a wheel, and its generic ACP agent has not been tried.

## Limits

- One client and one sandbox, whose Python lacks `asyncio.wait_for` and cannot cancel a pending task. A model in a full Python could do more.
- TypeScript is not covered. There every call is already a `Promise`, so Option 1 gives no signal.
- The type also changes syntax, so a gain or loss in `type` can come from `await` mistakes as well as from the signal.
- The type checker does not treat mistakes alike. It stops an `await` on a plain function, and fast-agent runs code with a missing `await`. Rejected and failed code are therefore not compared between `none` and `type`.
- It does not test timeouts, racing calls, cancelling, or a fast tool that returns a task without warning.
- It counts what the code does, not round trips. Whether Option 2 costs a fast tool an extra round trip depends on ext-tasks#40 and on the client. fast-agent at `0dd10d9c` would still send `tasks/get`.

## Check

None yet. The script that scores the runs will recompute the card's figures without calling a model.

---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
  - model/qwen4-35b-a3b
  - model/glm-5-3-flash
date: 2026-12-14
status: planned
published: false
question: "When a model writes code that reads a tool result, what makes it read the right fields: the tool description, an output schema shown as text, or a checked return type? Does a plain value do better than a wrapped one?"
---

# Telling code the shape of a result, 2026-12-14

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["A user asks an agent for figures that come from a tool, so the agent's code has to take the right values out of the tool's result. Write code that calls a tool and pulls values out of its result."]
    setup --> none["Nothing describes the result"] --> measure["Check the first code submitted, the final answer, and empty results reported as real."]
    setup --> description["The description explains it in words"] --> measure
    setup --> schema["An output schema is shown as text"] --> measure
    setup --> typed["The schema is the function's return type, checked before running"] --> measure
    setup --> test1["Repeat each with a wrapped result and a plain one"] --> measure
    class none baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | The Core Primitives working group's [tool result problem statement](https://github.com/modelcontextprotocol/core-primitives-wg/pull/2) and [typed results proposal](https://github.com/modelcontextprotocol/core-primitives-wg/pull/3), both merged into the working group's repo on 2026-12-14 and read at `380fa91d` and `4bd1c508`. The proposal requires an `outputSchema` on every tool and returns one value. |
| Question | When a model writes code that reads a tool result, what makes it read the right fields: the tool description, an output schema shown as text, or a checked return type? Does a plain value do better than a wrapped one? |
| Compared | Four ways to tell the model, each with two result forms, so eight arms. `none`: no output schema, and the description is silent. `description`: the description says which fields come back. `schema`: an `outputSchema`, which fast-agent shows in the function's docstring under "Returns", with a return type of `dict[str, Any]`. `typed`: the same schema as the function's return type, which the client checks before it runs the code. Forms: `wrapped`, one union of many result kinds under an `outcome` field, as `hf_jobs` returns today. `plain`, the value itself, as the proposal describes. |
| Server and client | A test server of ours that returns fixed data, with the `wrapped` form copied from real `hf_jobs` results. fast-agent, with new code for `typed` only. |
| Tasks and samples | The use case is an agent whose code takes values from a tool's result to report them or pass them to another tool. 20 tasks: 16 that read known fields, 2 with columns known only at run time, and 2 with a tool error. 2 samples per arm and model. 960 runs. |
| Models | DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each, with fast-agent's default reasoning, as in [plain coroutines with guidance](2026-12-14-coroutines-with-guidance.md). Whether to add Claude Haiku 5.5 and GPT-6 Luna, as that run did, not decided. |
| Harness | fast-agent v0.10.83, stock and with one change for `typed`. Runner not decided. |
| Measured | First code right: the first code submitted runs and extracts the right value, scored on the 16 field tasks. Other first outcomes are counted apart: rejected by the type checker, failed while running, returned an empty or wrong value, or only printed the result to look at it. Correct: the final answer, in a fixed format, matches the key. False empty: the final answer says there is no data when there is. |
| Versions | fast-agent v0.10.83. The rest is fixed before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- Fixed data from a test server.
- `wrapped` and `plain` differ in nesting, size and schema length at once, so they are compared as whole designs.
- The `typed` arms need new client code.

## Details

In rounds 4 and 5, Qwen's code read the log lines from the top level of an `hf_jobs` result, skipping the `outcome` field (`shape_error`), in 7 to 9 of 12 growing runs in each code arm that got a handle, and in 4 of 10 when the call blocked. DeepSeek's code did so in 0 to 2 of 12, and 1 of 10 when blocked ([round 4](2026-12-06-task-event-streams-round-4.md), [round 5](2026-12-07-task-event-streams-round-5.md)). Neither round told the model the path to the log lines.

### Tasks

- 16 read known fields: nested fields, lists, optional fields and log lines. 4 of them pass a value to another tool.
- 2 call a query tool whose columns are known only at run time, so its schema is `{}` and no arm can state the fields. They are reported on their own.
- 2 get a tool error on the first call. They are scored on Correct only. The proposal says a client can show a tool error to code as an exception.

### Arms

- `description` and `schema` state the same fields on the 16 field tasks.
- A wrong field read with `.get()` returns nothing and raises no error, and the type checker lets it through. It shows up as an empty value, which is why empty values are counted.
- With `typed` and `wrapped`, code has to check which kind it got before it reads a field, or the type checker rejects it. The pilot checks that the checker accepts correct code that branches on `outcome.kind`. fast-agent's checker rejects some correct branching, such as `if r.get("task_id")`. If it rejects correct code here, comparison 4 leaves `typed` out.
- fast-agent reads a result that is not an object only through FastMCP's `x-fastmcp-wrap-result` wrapper. A `plain` result that is a list or a single value goes on the wire that way.

### Analysis

The unit is the task, over the 16 field tasks. Differences are paired by task, with 95% intervals from resampling tasks, for each model on its own.

1. `description` against `none`, first code right, in each form.
2. `schema` against `description`, first code right, in each form.
3. `typed` against `schema`, on Correct and on first code that returned an empty or wrong value. A rejection costs a retry and is not counted as wrong.
4. `plain` against `wrapped`, first code right, over the four ways of telling.

With 16 tasks, a simulation found a true gap of 30 points about three times in four, and a gap of 20 points less than half the time. Smaller effects will look inconclusive.

### Pilot

- 4 field tasks, 1 sample, the six arms that use the stock client, on DeepSeek and Qwen: 48 runs.
- If `schema` is right on the first code in nearly every run, harder shapes are needed before the full run.

### Not decided

- Whether to add Claude Haiku 5.5 and GPT-6 Luna, and samples.
- Whether to add an arm with both the description and the schema, or a wrapper with only one kind of result.
- Whether to run it in [Harbor](https://github.com/harbor-framework/harbor), with each task as a container holding the test server and a verifier that checks the answer. Other people could then rerun it with their own agent. A setup check on 2026-12-17 ran one fast-agent trial with a stdio MCP server in an HF sandbox, using the adapter in [harbor-framework/harbor#2365](https://github.com/harbor-framework/harbor/pull/2365), which passes MCP servers to the client and installs from a wheel or any release. An HTTP server in the task's container, our fork's build and Harbor's generic ACP agent have not been tried.

## Limits

- One client, which shows a schema in its own way. It shows parts nested deeper than four levels as `Any`.
- The `wrapped` form copies one server. Other unions may be easier or harder.
- Field names are written for this run, and good names help every arm.
- The proposal's new result fields are not on the wire. The arms copy what code would see.
- It does not test what enters the model's context, media results, `resultSchema`, or the proposal's helper functions.
- The proposal requires a `resultSchema` on every result, and when the output schema is a union it SHOULD be the one kind returned. Code is written before the call, so it still sees the whole union, as in `wrapped`.

## Check

None yet. The script that scores the runs will recompute the card's figures without calling a model.

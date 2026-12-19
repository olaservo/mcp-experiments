---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - harness/fast-agent
  - model/deepseek-v4-1-flash
  - model/qwen4-35b-a3b
  - model/haiku-5-5
date: 2026-12-19
status: planned
question: When a result is too long to show at once, do three models read on equally well with paging arguments, less, read_result and slice_file? Does a tool named after a file command make them act as if they had a file system?
---

# Reader tool for long results with three models, 2026-12-19

[All experiments](../results.md) · follows [the pilot](2026-12-19-reader-tool-for-long-results.md)

## What was tested

```mermaid
flowchart TD
    setup["Someone asks an agent that has no shell about a long handbook and a service's logs and deployments, all reached over MCP."]
    setup --> params["Paging arguments on get_resource, other long results cut as today"] --> measure["Check the answer. Count stray calls, signs of a file system, tool calls and tokens."]
    setup --> less["First page and a handle, read on with a tool named less"] --> measure
    setup --> read_result["The same tool, named read_result"] --> measure
    setup --> slice_file["First page and a path, read on with slice_file and first and last lines"] --> measure
    class params baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Informs [evalstate/fast-agent#1180](https://github.com/evalstate/fast-agent/pull/1180). `slice_file` is a suggestion from its maintainer, after a helper of that name in fast-agent's code sandbox. |
| Question | When a result is too long to show at once, do three models read on equally well with paging arguments, `less`, `read_result` and `slice_file`? Does a tool named after a file command make them act as if they had a file system? |
| Compared | `params`, `less` and `read_result` as in [the pilot](2026-12-19-reader-tool-for-long-results.md#the-three-versions). `slice_file`: the same first page with a path such as `results/r1.txt` in place of the handle, and `slice_file(path, start, end)` reads on. |
| Server and client | The pilot's server and data, unchanged. The client is the pilot's fast-agent branch with `slice_file` added. It has no shell and no programmatic tool calling. |
| Tasks and samples | Use case: someone asks an agent that has no shell about a long handbook and about a service's logs and deployments, and it has to find the answer past the first page. The pilot's 6 tasks, 5 samples for each version and model, 360 trials. Trials that crash, time out or reach 12 model calls count as failures. |
| Models | DeepSeek V4.1 Flash 1017 on fireworks-ai and Qwen4 35B-A3B on makora, through the Hugging Face router, and Claude Haiku 5.5 through Anthropic's API. Each at fast-agent's default reasoning setting. |
| Harness | fast-agent 0.10.86 with the branch under Versions, in Docker containers run by Harbor 0.30.0 through [the kit](../../../kit/README.md). |
| Measured | Correct, stray calls, rereads, stopped early, tool calls and tokens, as in the pilot. File signs: a call that passes a `file:` address or an absolute path, which nothing in the tasks gives out. Other ways: `slash_command` calls, and `get_resource` calls that fail. |
| Versions | fast-agent: olaservo/fast-agent `exp/reader-tool` at `2a483a85`. Image, server and data: [the setup folder](../../harbor/reader-tool/), committed with this card. |
| Plan | This card, committed before the first run. The [hypothesis](#hypothesis) is about the names. The comparisons are under [Comparisons](#comparisons). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- In `params` the model never sees the middle of a long listing, so task 6 favours the other three by design. It is reported apart from the rest.
- The notice on each first page gives the model the reader call to make, which may hide confusion that a bare tool would cause.

## Details

### What differs from the pilot

- Two more models and one more version.
- Trials run in containers that can reach only the model's provider. A server that the model attaches for itself cannot be downloaded.
- A trial makes at most 12 model calls. The pilot allowed 31. The longest right trial in the pilot made 8. This lowers the cost of a stuck trial and does not change the tasks.
- File signs and other ways are new. In the pilot the only signs of a file system came from `params` on task 6, and no measure counted them.

Pilot trials are not added to these.

### The `slice_file` version

- It differs from `read_result` in the tool's name, its argument names, and a path in place of a handle. `end` is the last line to show, where `limit` is a number of lines.
- Pages are held to 4,000 characters, as in the other versions. fast-agent's sandbox helper has no such limit and numbers the lines. This version does neither.
- The path is a label. There is no file, and any other path is answered with the list of saved ones.

### Hypothesis

A reader named after a file command, `less` or `slice_file`, makes a model act as if it had a Unix file system.

Against it: `less` and `slice_file` have no more stray calls and file signs than `read_result`, in each model.

### Comparisons

1. `less` and `slice_file`, each against `read_result`, on all six tasks: stray calls and file signs first, then correct.
2. `params` against `read_result` on tasks 1 to 4: correct, tool calls, tokens.
3. `params` against `read_result` on task 5: correct, tool calls, tokens.
4. Task 6 on its own: correct in each reader version.

Each is read per model. Stray calls and file signs are listed one by one as well as counted.

### Checks on the tasks

Each question is also asked 3 times per model with no tools, 54 trials that are not counted in the 360.

One sample of each version, task and model runs first, and its traces are read against the scorer. Those trials count, unless the setup has to change.

## Limits

- 5 samples for each version, task and model. Small differences will not show.
- One provider for each model, and no reasoning setting was chosen.
- Task 6 compares a reader with no way to read on, not with paging arguments on the tool or with a clearer notice.
- `params` holds every page to 4,000 characters and #1180 does not, so its token figures are not figures for #1180.
- The server is ours, returns plain text only, and how well `get_logs` narrows its output decides much of task 5.
- `slash_command` is on in every version, as it comes with `get_resource`.
- The pilot's limits on the tasks and data apply.

## Check

None yet.

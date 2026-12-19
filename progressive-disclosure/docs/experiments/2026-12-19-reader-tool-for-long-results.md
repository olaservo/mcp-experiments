---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - harness/fast-agent
  - model/deepseek-v4-1-flash
date: 2026-12-19
status: planned
question: When a result is too long to show at once, do models read on better with paging arguments on the tool that fetched it, or with one separate reader tool? Does naming the reader less make them act as if they had a Unix shell?
---

# A reader tool for long results, 2026-12-19

[All experiments](../results.md) · follows the smoke runs in [evalstate/fast-agent#1180](https://github.com/evalstate/fast-agent/pull/1180)

## What was tested

```mermaid
flowchart TD
    setup["Someone asks an agent that has no shell about a long handbook and a service's logs and deployments, all reached over MCP."]
    setup --> params["Paging arguments on get_resource, other long results cut as today"] --> measure["Check the answer. Count stray calls, rereads, tool calls and tokens."]
    setup --> less["First page and a handle, read on with a tool named less"] --> measure
    setup --> read_result["The same tool, named read_result"] --> measure
    class params baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Informs [evalstate/fast-agent#1180](https://github.com/evalstate/fast-agent/pull/1180), and the question to its maintainer of whether one reader tool should replace paging arguments on each read tool. |
| Question | When a result is too long to show at once, do models read on better with paging arguments on the tool that fetched it, or with one separate reader tool? Does naming the reader `less` make them act as if they had a Unix shell? |
| Compared | `params`: `get_resource(uri, line, limit)` as in #1180. Other long tool results keep their start and end and lose the middle, as fast-agent ships today. `less`: any long result, from a resource or a tool, returns its first page and a handle, and `less(handle, line, limit)` reads on. `read_result`: the same as `less` with only the tool's name changed. |
| Server and client | One small MCP server of ours, so that every input can be published. It serves the NASA Systems Engineering Handbook as resources, and generated logs and deployments through two tools. It uses only core Resources and Tools, returns plain text, and records every request. The client is custom: fast-agent with the three versions above. It has no shell and no programmatic tool calling. |
| Tasks and samples | Use case: someone asks an agent that has no shell about a long handbook and about a service's logs and deployments, and it has to find the answer past the first page. 6 tasks, listed under [Tasks](#tasks), 3 samples each, 54 trials. This is a pilot. Errors and timeouts count as failures. |
| Models | DeepSeek V4.1 Flash 1017 through the Hugging Face router, provider fireworks-ai, at fast-agent's default reasoning setting. Qwen4 35B-A3B and Haiku 5.5 if a full run follows. |
| Harness | fast-agent 0.10.86 with the branch under Versions. The runner is a script, adapted from the #1180 smoke runs. |
| Measured | Correct: the answer matches a fixed key. Stray calls: a tool that does not exist, an argument the tool does not have, or a handle the client never gave out. Rereads: the same part of the same result requested twice. Stopped early: an answer given without the part that holds it. Tool calls, and input and output tokens, per trial. |
| Versions | fast-agent: olaservo/fast-agent `exp/reader-tool` at `08962bb4`, a throwaway branch on `592d924a`. Server and data: [the run folder](../../runs/2026-12-19-reader-tool/), committed with this card. Handbook: NASA/SP-2016-6105 Rev 2, [NTRS 20170001761](https://ntrs.nasa.gov/citations/20170001761). |
| Plan | This card, committed before the first run. The [hypothesis](#hypothesis) is about the name `less`. The comparisons are under [Comparisons](#comparisons). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- A pilot with 3 samples and one model shows only large differences.
- In `params` the model never sees the middle of a long listing, so task 6 favours the other two by design. It is reported apart from the rest.
- The notice on each first page tells the model how to call the reader, which may hide confusion that a bare tool would cause.

## Details

### Tasks

| | Served as | What it asks | Why it is here |
| :-- | :-- | :-- | :-- |
| 1 | Resource | The last three entries in the handbook's contents list | Reading to the end |
| 2 | Resource | The URI of a section listed in the middle of the same contents | Reading to the middle |
| 3 | Resource | The URI of a section on the first page of the same contents | No reading on is needed |
| 4 | Two resources | One fact from near the end of each of two sections | Keeping two results apart |
| 5 | Tool result | One event in the middle of a day's logs, from `get_logs` | The tool can narrow its own output by time |
| 6 | Tool result | One entry in the middle of a long list, from `list_deployments` | The tool has no way to return part of the list |

The questions are in [`tasks.py`](../../runs/2026-12-19-reader-tool/tasks.py), with keys computed from the data. Tasks 1 to 3 ask for URIs made for this server, because a model may know the handbook itself. Section URIs are hashes, so they cannot be guessed from a title.

### The server

- Resources: the contents, and one resource for each of the handbook's 112 bookmarked sections. The contents list gives each section's title, URI and opening sentence, and is 23,860 characters long. 48 of the sections are over 4,000 characters.
- `get_logs(service, since, until)`: log lines for one service. `since` and `until` are optional, and without them it returns the whole day, 49,783 characters for the service in task 5. The log also holds a similar event at another time, and another service has one at about the same time.
- `list_deployments()`: every deployment, one line each, with no arguments, 23,557 characters.
- The logs and deployments are generated from a fixed seed. Both full results are over the output limit of 16,000 bytes.
- The tools, their descriptions and the data are committed with this card before any run, since a better or worse `get_logs` would change task 5.
- The question in task 5 gives a rough time of day, as a user often would. That makes asking again easy and helps `params`.

The handbook's NASA record lists it as public, with public use permitted and no third-party material. It replaces the copyrighted book of the #1180 smoke runs, so figures from those runs do not carry over.

### The three versions

- One build with a setting that picks the version, so nothing else differs.
- All three use the same paging code and the same page size, 4,000 characters, for anything they page. A larger `limit` does not make a page longer. A line longer than a page is split.
- Every version also has fast-agent's `slash_command` tool, which comes with `get_resource`.
- The three faults found in #1180 are fixed first: a page over the output limit loses its middle, a failed save fails the whole read, and a resource that is one long line returns only its header.
- Handles are short and do not look like paths, such as `r3`.
- `less` and `read_result` have the same arguments, description and notice, apart from the name.
- No search argument in any version. It would help the reader for a reason other than the one under test.

### Hypothesis

Naming the reader `less` makes a model act as if it had a Unix file system (Ola, 2026-12-19, asked as a question).

Against it: `less` has no more stray calls than `read_result`.

### Comparisons

1. `params` against `read_result` on tasks 1 to 4: is a separate tool harder to use than arguments? Correct, stopped early, tool calls, tokens.
2. `less` against `read_result` on all six tasks: does the name matter? Stray calls first, then correct.
3. `params` against `read_result` on task 5: does a reader do better than asking the tool again? Correct, tool calls, tokens.
4. Task 6 on its own: does the handle work for a tool result?

Stray calls are listed one by one with the exact name and arguments, as well as counted.

### What the pilot has to settle

- Whether a call to a tool that does not exist reaches the saved messages with this provider, so that it can be counted. It does when the call is scripted, without a model.
- Whether [the scoring script](../../runs/2026-12-19-reader-tool/score.py) agrees with a read of all 54 traces.
- Whether any task is always right or always wrong in every version, and so tells us nothing.
- Whether the model can answer without reading. Each question is also asked 3 times with no tools. Those 18 runs are not counted in the 54.

Pilot trials are not added to a later full run.

### Traces

Every trial's full messages are saved, which the #1180 smoke runs did not do. All of the inputs can be published, so the cleaned traces need no text removed for copyright.

## Limits

- 3 samples, one model and one provider in the pilot.
- Task 6 favours the reader versions by design.
- The server is ours, and how well `get_logs` narrows its output decides much of task 5. If the pilot shows a clear difference, a full run repeats tasks 5 and 6 on the reference filesystem server.
- The server returns plain text only. Many servers also return structured JSON, which fast-agent shows on one line, and a reader that counts lines cannot page that.
- For tool results, `params` shows up to 16,000 bytes from both ends and the other two show a first page of 4,000 characters, so the first view differs in size and in place.
- The notice on each first page teaches the call.
- No shell and no programmatic tool calling. With either one, fast-agent already saves long results where the model can reach them.
- One handbook, and generated logs and deployments.

## Check

None yet.

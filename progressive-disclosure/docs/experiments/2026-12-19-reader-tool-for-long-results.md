---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - harness/fast-agent
  - model/deepseek-v4-1-flash
date: 2026-12-19
status: not-reviewed
published: false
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
| Compared | `params`: `get_resource(uri, line, limit)`, close to #1180 but with every page held to 4,000 characters, see [The three versions](#the-three-versions). Other long tool results keep their start and end and lose the middle, as fast-agent ships today. `less`: any long result, from a resource or a tool, returns its first page and a handle, and `less(handle, line, limit)` reads on. `read_result`: the same as `less` with only the tool's name changed. |
| Server and client | One small MCP server of ours, so that every input can be published. It serves the NASA Systems Engineering Handbook as resources, and generated logs and deployments through two tools. It uses only core Resources and Tools, returns plain text, and records every request. The client is custom: fast-agent with the three versions above. It has no shell and no programmatic tool calling. |
| Tasks and samples | Use case: someone asks an agent that has no shell about a long handbook and about a service's logs and deployments, and it has to find the answer past the first page. 6 tasks, listed under [Tasks](#tasks), 3 samples each, 54 trials. This is a pilot. No trial crashed or timed out. The 3 `params` trials of task 6 stopped at 31 model calls, the most the setting allows, without an answer and count as failures. |
| Models | DeepSeek V4.1 Flash 1017 through the Hugging Face router, provider fireworks-ai, at fast-agent's default reasoning setting. Qwen4 35B-A3B and Haiku 5.5 if a full run follows. |
| Harness | fast-agent 0.10.86 with the branch under Versions. The runner is a script, adapted from the #1180 smoke runs. |
| Measured | Correct: the answer matches a fixed key. Stray calls: a tool that does not exist, an argument the tool does not have, or a handle the client never gave out. Rereads: a long result that the model had already been shown, returned again. Stopped early: an answer given without the part that holds it. Tool calls, and input and output tokens, per trial. Input tokens include cached ones. |
| Versions | fast-agent: olaservo/fast-agent `exp/reader-tool` at `08962bb4`, a throwaway branch on `592d924a`. Server and data: [the run folder](../../runs/2026-12-19-reader-tool/), committed with this card. Handbook: NASA/SP-2016-6105 Rev 2, [NTRS 20170001761](https://ntrs.nasa.gov/citations/20170001761). |
| Plan | This card, committed in `2bf3318` before the first run. The [hypothesis](#hypothesis) is about the name `less`. The comparisons are under [Comparisons](#comparisons). Three changes to the scorer came after, under [Changes after the plan](#changes-after-the-plan). |
| Check | `python runs/2026-12-19-reader-tool/score.py runs/2026-12-19-reader-tool/trials.jsonl`, under [Check](#check). Run on 2026-12-19: the figures it prints reproduce. |
| Raw data | [`trials.jsonl`](../../runs/2026-12-19-reader-tool/trials.jsonl), one row per trial. The traces are not published. · [Data and trace access](../data-and-traces.md#long-results) |

Results:

- Tasks 1 to 5, correct: `params` 14 of 15, `less` 15 of 15, `read_result` 15 of 15. The one miss gave two of the three URIs asked for.
- Stray calls: 0 in all 54 trials, so `less` had no more than `read_result`. Rereads: 22 in `params`, 21 of them in task 6, and 0 in the other two. Stopped early: 0.
- Tasks 1 to 4, where the long result is a resource: median input tokens per task were within 4% between `params` and `read_result`.
- Task 5, logs: correct in 9 of 9. Every trial asked `get_logs` for part of the day in its first call, and none used the reader tool.
- Task 6, the long list: `params` 0 of 3, `less` 3 of 3, `read_result` 3 of 3. Median input tokens were 1,374,397, mostly cached, 14,691 and 14,666.
- With no tools, 0 of 18 correct.

Main limits:

- A pilot with 3 samples and one model shows only large differences.
- In `params` the model never sees the middle of a long listing, so task 6 favours the other two by design. It is reported apart from the rest.
- The notice on each first page gives the model the reader call to make, which may hide confusion that a bare tool would cause.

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

- One build with a setting that picks the version.
- All three use the same paging code and the same page size, 4,000 characters, for anything they page. A line longer than a page is split.
- That page size is a difference from #1180, where a `limit` the model passes can make a page longer than 4,000 characters. Replaying the model's own calls, #1180 would have shown the answer to task 2 one call earlier and the end of task 4's second section one call earlier. So the token figures for `params` are not figures for #1180.
- The notices differ. A reader version gives the whole next call, such as `less(handle="r1", line=22)`. `params` says `Continue with line=22`, and the model has to repeat the URI and the server. The description of `get_resource` differs to match.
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

### Results by task

Correct of 3, then median input tokens per trial.

| Task | `params` | `less` | `read_result` |
| :-- | :-- | :-- | :-- |
| 1 | 2, 5,472 | 3, 5,379 | 3, 5,647 |
| 2 | 3, 9,476 | 3, 9,666 | 3, 9,663 |
| 3 | 3, 2,657 | 3, 2,750 | 3, 2,737 |
| 4 | 3, 13,220 | 3, 13,258 | 3, 13,414 |
| 5 | 3, 11,476 | 3, 5,651 | 3, 5,621 |
| 6 | 0, 1,374,397 | 3, 14,691 | 3, 14,666 |

The medians hide a wide spread in task 1: 5,154 to 13,945 for `params`, 5,330 to 35,071 for `less` and 5,381 to 14,099 for `read_result`. The highest is a `less` trial that read every page in order.

In task 5, 2 of 3 `params` trials and 1 of 3 in each other version also called `list_deployments`. That result is about 16,000 characters in `params` and about 4,000 in the others. The highest of the nine is a `less` trial, at 14,673.

### What the model did on task 6

In the three `params` trials the model called `list_deployments` 7, 9 and 8 times and got the same cut result. fast-agent's notice on a cut result says to use a narrower query or ask for a smaller result, and this tool takes no arguments.

It then looked for another way in. It asked `get_resource` for 42, 31 and 72 resources that do not exist, such as `workspace://deployments`, and all three trials asked for a `file://` address, such as `file:///etc/hostname`. It called `slash_command` 11, 10 and 15 times, and in one trial attached another MCP server, which did not help it. None of these count as stray calls, whose rule covers tools, arguments and handles. They are the only signs of a model acting as if it had a file system, and they came from the version with no reader tool. No trial of another version or task did any of this.

Cached tokens were 1,208,380 of the 1,374,397 input tokens in the median trial.

### Changes after the plan

All are in the scorer. None changes a question or which answers are correct.

- `Stopped early` on task 4 looked for strings that were not where the answers are. Both were replaced, the first with an earlier line that already names the standard and the second with a later one. The planned check flagged 8 of 9 task 4 trials, all with right answers. The new one flags none.
- A tool that the model attached during a trial was counted as a tool that does not exist. The planned check counted 12 stray calls, all in one `params` trial of task 6. It is now counted only when fast-agent answered that the tool is not available, which leaves 0.
- `Rereads` compared arguments, so it missed the same page asked for with a different `limit`. It now compares the long results returned. `params` went from 0 to 1 on tasks 1 to 5 and from 22 to 21 on task 6.

### What the pilot settled

- A call to a tool that does not exist is saved and counted when scripted. The model made none.
- The scorer agrees with a read of all 54 traces, after the three changes. A second reader with no part in the run checked them.
- Tasks 2 to 5 were right in every version, so at this size they cannot separate the versions on correctness.
- The model could not answer any question without reading.

### Traces

Every trial's full messages are saved. The inputs can all be published, so no text has to be removed for copyright. One task 6 trace holds file names from the test machine and has to be cleaned or left out.

## Limits

- 3 samples, one model and one provider in the pilot.
- Task 6 favours the reader versions by design. It compares a reader with no way to read on, not with paging arguments on the tool or with a clearer notice.
- The server is ours, and how well `get_logs` narrows its output decides much of task 5. If the pilot shows a clear difference, a full run repeats tasks 5 and 6 on the reference filesystem server.
- The server returns plain text only. Many servers also return structured JSON, which fast-agent shows on one line, and a reader that counts lines cannot page that.
- For tool results, `params` shows up to 16,000 bytes from both ends and the other two show a first page of 4,000 characters, so the first view differs in size and in place.
- The notice on each first page teaches the call.
- No shell and no programmatic tool calling. With either one, fast-agent already saves long results where the model can reach them.
- `slash_command` was on in every version, so the agent was less closed in than "no shell" suggests.
- Task 5 gave a rough time, and every trial narrowed by it. A question with no time in it was not tried.
- One handbook, and generated logs and deployments.

## Check

From `progressive-disclosure/`:

```bash
python runs/2026-12-19-reader-tool/score.py runs/2026-12-19-reader-tool/trials.jsonl
```

It prints correct, stray calls, rereads, stopped early and the medians from the saved rows, and calls no model. The calls by tool are in each row. The resources asked for, the arguments of the first calls in task 5 and the cached tokens come from the traces, which are not published.

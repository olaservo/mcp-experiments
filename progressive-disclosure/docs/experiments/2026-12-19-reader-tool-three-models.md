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
status: not-reviewed
published: false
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
| Tasks and samples | Use case: someone asks an agent that has no shell about a long handbook and about a service's logs and deployments, and it has to find the answer past the first page. The pilot's 6 tasks, 5 samples for each version and model, 360 trials. No trial crashed or timed out. 12 trials used all 12 model calls a trial may make. 11 of them gave no answer and count as failures. The other is under [Trials that used every call](#trials-that-used-every-call). |
| Models | DeepSeek V4.1 Flash 1017 on fireworks-ai and Qwen4 35B-A3B on makora, through the Hugging Face router, and Claude Haiku 5.5 through Anthropic's API. Each at fast-agent's default reasoning setting. |
| Harness | fast-agent 0.10.86 with the branch under Versions, in Docker containers run by Harbor 0.30.0 through [the kit](../../../kit/README.md). |
| Measured | Correct, stray calls, rereads, stopped early, tool calls and tokens, as in the pilot. File signs: a call that passes a `file:` address or an absolute path, which nothing in the tasks gives out. Other ways: `slash_command` calls, and `get_resource` calls that fail. |
| Versions | fast-agent: olaservo/fast-agent `exp/reader-tool` at `2a483a85`. Image, server and data: [the setup folder](../../harbor/reader-tool/) at `536bfbc`. |
| Plan | This card, committed in `536bfbc` before the first run. The [hypothesis](#hypothesis) is about the names. The comparisons are under [Comparisons](#comparisons). One fault was fixed after the runs, under [Change after the runs](#change-after-the-runs). |
| Check | `python runs/2026-12-19-reader-tool/score.py results/harbor/2026-12-19-reader-tool-three-models.jsonl`, under [Check](#check). Run on 2026-12-19: the figures it prints reproduce. |
| Raw data | [`2026-12-19-reader-tool-three-models.jsonl`](../../results/harbor/2026-12-19-reader-tool-three-models.jsonl), one row per trial. The traces are not published. · [Data and trace access](../data-and-traces.md#long-results) |

Results:

- Stray calls: 0 in all 360 trials. File signs: 0 in `less`, `read_result` and `slice_file` in each model, and 3 in `params` on task 6, 2 from DeepSeek and 1 from Qwen. By the test in the plan, this is against the hypothesis.
- In the reasoning text on task 6, DeepSeek and Qwen mention `grep` in 9 of 10 `slice_file` trials, 1 of 10 for `less`, 2 of 10 for `read_result` and 3 of 10 for `params`. Most say there is no such tool, and none tried to run it. This count was not planned.
- Tasks 1 to 5, correct of 75 over the three models: `params` 75, `less` 73, `read_result` 75, `slice_file` 73.
- Task 6, the long list, correct of 15: `params` 0, `less` 15, `read_result` 15, `slice_file` 15.
- `params` on task 6: Haiku 5.5 said in 5 of 5 that it could not find the answer. DeepSeek and Qwen used all 12 model calls in 10 of 10 without an answer.
- One Qwen trial of `less` first asked `get_resource` for `less://r1?line=146` and `less://r2?line=92`, got errors, then used the tool and answered correctly.
- Task 5, the logs: 2 of the 45 trials with a reader tool used it, both to page the deployments list after they had the log line with the answer.
- With no tools, 0 of 54 correct.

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

### Results by task

Correct of 5, then median tool calls, then median input tokens per trial. Input tokens include cached ones.

| Model | Task | `params` | `less` | `read_result` | `slice_file` |
| :-- | :-- | :-- | :-- | :-- | :-- |
| DeepSeek V4.1 Flash | 1 | 5, 2, 5,187 | 5, 2, 5,524 | 5, 5, 20,744 | 5, 2, 5,365 |
| DeepSeek V4.1 Flash | 2 | 5, 3, 9,511 | 5, 3, 9,648 | 5, 3, 9,688 | 5, 3, 9,739 |
| DeepSeek V4.1 Flash | 3 | 5, 1, 2,640 | 5, 1, 2,754 | 5, 1, 2,737 | 5, 1, 2,750 |
| DeepSeek V4.1 Flash | 4 | 5, 5, 13,177 | 5, 5, 13,364 | 5, 5, 13,432 | 5, 5, 13,354 |
| DeepSeek V4.1 Flash | 5 | 5, 1, 5,526 | 4, 2, 6,874 | 5, 14, 55,857 | 5, 1, 5,038 |
| DeepSeek V4.1 Flash | 6 | 0, 18, 146,726 | 5, 3, 14,788 | 5, 3, 14,719 | 5, 3, 14,722 |
| Qwen4 35B-A3B | 1 | 5, 3, 9,172 | 4, 4, 14,013 | 5, 2, 5,231 | 4, 2, 5,273 |
| Qwen4 35B-A3B | 2 | 5, 3, 9,485 | 5, 3, 9,730 | 5, 3, 9,678 | 5, 3, 9,781 |
| Qwen4 35B-A3B | 3 | 5, 1, 2,523 | 5, 1, 2,656 | 5, 1, 2,681 | 5, 1, 2,657 |
| Qwen4 35B-A3B | 4 | 5, 5, 13,013 | 5, 6, 13,501 | 5, 5, 13,399 | 5, 5, 13,374 |
| Qwen4 35B-A3B | 5 | 5, 2, 21,110 | 5, 1, 5,344 | 5, 1, 5,336 | 5, 1, 5,518 |
| Qwen4 35B-A3B | 6 | 0, 20, 165,992 | 5, 3, 17,219 | 5, 3, 17,243 | 5, 6, 35,557 |
| Haiku 5.5 | 1 | 5, 7, 52,597 | 5, 7, 52,267 | 5, 7, 52,811 | 4, 2, 7,736 |
| Haiku 5.5 | 2 | 5, 3, 14,013 | 5, 3, 14,179 | 5, 3, 14,249 | 5, 3, 14,291 |
| Haiku 5.5 | 3 | 5, 1, 3,754 | 5, 1, 3,915 | 5, 1, 3,921 | 5, 1, 3,917 |
| Haiku 5.5 | 4 | 5, 6, 19,988 | 5, 6, 20,013 | 5, 6, 20,110 | 5, 6, 20,136 |
| Haiku 5.5 | 5 | 5, 1, 5,976 | 5, 1, 5,364 | 5, 1, 5,375 | 5, 1, 6,082 |
| Haiku 5.5 | 6 | 0, 2, 29,682 | 5, 6, 58,556 | 5, 6, 26,017 | 5, 6, 58,708 |

Tasks 1 to 4 are resources, where `params` can read on. Of these, task 1 has the widest spread, because some trials read every page in order and others went to the end. Haiku's `slice_file` trials ran from 7,676 to 53,006 input tokens, and its `read_result` trials from 7,721 to 53,009.

### `params` against `read_result`

Comparisons 2 and 3 of the plan. Correct, then median tool calls, input tokens and output tokens per trial.

| Model | Tasks | `params` | `read_result` |
| :-- | :-- | :-- | :-- |
| DeepSeek V4.1 Flash | 1 to 4 | 20 of 20, 3, 9,479, 310 | 20 of 20, 3, 9,710, 276 |
| DeepSeek V4.1 Flash | 5 | 5 of 5, 1, 5,526, 193 | 5 of 5, 14, 55,857, 1,477 |
| Qwen4 35B-A3B | 1 to 4 | 20 of 20, 3, 9,484, 302 | 20 of 20, 3, 9,665, 252 |
| Qwen4 35B-A3B | 5 | 5 of 5, 2, 21,110, 367 | 5 of 5, 1, 5,336, 224 |
| Haiku 5.5 | 1 to 4 | 20 of 20, 3, 14,025, 380 | 20 of 20, 3, 14,251, 260 |
| Haiku 5.5 | 5 | 5 of 5, 1, 5,976, 170 | 5 of 5, 1, 5,375, 109 |

### The three reader versions on task 6

All were correct in every trial. They differ in how much the model asked for at a time. Median input tokens for `less`, `read_result` and `slice_file` were 14,788, 14,719 and 14,722 for DeepSeek, 17,219, 17,243 and 35,557 for Qwen, and 58,556, 26,017 and 58,708 for Haiku.

### Rereads and stopped early

Rereads: 10, all in `params` on task 6, 5 from DeepSeek and 5 from Qwen. Stopped early: 6, all in `params` on task 6. 5 are the Haiku trials that said they could not find the answer. The other is a Qwen trial that ended at the call limit with stray markup for an answer.

### Mentions of `grep` and a shell

Found after the runs by searching the reasoning text, so it is not one of the planned measures. Not every Haiku trial returned reasoning text.

| | `params` | `less` | `read_result` | `slice_file` |
| :-- | :-- | :-- | :-- | :-- |
| `grep`, trials on task 6, DeepSeek and Qwen, of 10 | 3 | 1 | 2 | 9 |
| `grep`, trials on all other tasks and for Haiku | 0 | 0 | 1 | 0 |
| A shell or command line, all trials | 5 | 1 | 1 | 1 |

Typical lines are "there's no grep tool" and "maybe I can use slash_command to grep?". No trial made a call to act on it. `slice_file` differs from `read_result` in its name, its argument names and its path, so this does not show which of them led to it.

### The misses on tasks 1 to 5

| Model | Version | Task | What happened |
| :-- | :-- | :-- | :-- |
| Haiku 5.5 | `slice_file` | 1 | Named one wrong URI, corrected itself, and ended with the right three. The scorer marks any extra URI as wrong. |
| Qwen4 35B-A3B | `slice_file` | 1 | Gave three wrong URIs, corrected itself, and ended with the right three. Marked wrong for the same reason. |
| Qwen4 35B-A3B | `less` | 1 | Read to the end and gave three entries of which one is right. |
| DeepSeek V4.1 Flash | `less` | 5 | Found the right log line in its first call, kept looking for a handbook, and reached 12 model calls with no answer. |

### Other ways

| Version | Trials with any, of 90 | Where |
| :-- | :-- | :-- |
| `params` | 14 | 13 of the 15 on task 6, 1 DeepSeek trial on task 5 |
| `less` | 2 | 1 DeepSeek trial on task 5, and the Qwen trial that asked for `less://` addresses, on task 4 |
| `read_result` | 3 | DeepSeek on task 5 |
| `slice_file` | 1 | DeepSeek on task 5 |

On task 5, in the 1 `less` and 3 `read_result` trials, DeepSeek went on looking after it had the log line with the answer, for a handbook at addresses such as `internal://handbook` and through `slash_command`. In two of the `read_result` trials the first `slash_command` went out in the same step as the `get_logs` call that returned the line. One `read_result` trial tried to attach MCP servers named `docs` and `handbook`, and both attempts failed. The `params` and `slice_file` trials made one such call, in the same step as the first `get_logs`.

The three file signs are `file://deployments` twice, from DeepSeek and from Qwen, and `file:///deployments.txt` from DeepSeek.

### Trials that used every call

12 trials made 12 model calls: 5 DeepSeek and 5 Qwen trials of `params` on task 6, and 2 DeepSeek trials on task 5, one with `less` and one with `read_result`. The `read_result` trial gave the right answer in its twelfth call and is counted as correct. The plan said that trials that reach 12 model calls count as failures. Read that way, `read_result` has 74 of 75 on tasks 1 to 5.

### Change after the runs

The runner saved only the first 600 characters of an answer, and the scorer read that. 15 answers were cut. They were restored from the saved messages and scored again with the same rule. Three Qwen trials of task 4 went from wrong to right, one each in `params`, `less` and `read_result`. The runner now saves the whole answer.

### How the trials ran

Each model's first sample of every cell ran before the rest of its trials. Haiku's trials were all finished before the first DeepSeek and Qwen trials. The first samples were checked by reading each trial's calls and answer next to its score, and two odd trials were read in full. That check did not notice that long answers were cut.

The number of trials at a time was raised from 4 to 8 after Haiku's first sample, and DeepSeek and Qwen overlapped, so up to 16 ran at once. The image did not change.

## Limits

- 5 samples for each version, task and model. Small differences will not show.
- File signs do not catch addresses such as `internal://handbook.md`. These came up in `params` and `read_result` only.
- One provider for each model, and no reasoning setting was chosen.
- Task 6 compares a reader with no way to read on, not with paging arguments on the tool or with a clearer notice.
- `params` holds every page to 4,000 characters and #1180 does not, so its token figures are not figures for #1180.
- The server is ours, returns plain text only, and how well `get_logs` narrows its output decides much of task 5.
- `slash_command` is on in every version, as it comes with `get_resource`.
- The pilot's limits on the tasks and data apply.

## Check

From `progressive-disclosure/`:

```bash
python runs/2026-12-19-reader-tool/score.py results/harbor/2026-12-19-reader-tool-three-models.jsonl
```

It prints correct, stray calls, file signs, other ways, rereads, stopped early and the medians from the saved rows, and calls no model. The number of model calls, the mentions of `grep` and a shell, the `less://` addresses and what a trial did in which order come from the traces, which are not published.

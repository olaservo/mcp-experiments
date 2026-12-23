---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/script
  - model/glm-5-3-flash
  - model/deepseek-v4-1-flash
  - model/qwen3-6-35b-a3b
  - model/gemma-4-26b
date: 2026-11-13
status: not-reviewed
published: false
question: How many of arm C's misses came from the loop's strict call_tool wrapper? Does appending tools on open re-read more tokens on the full catalog or in long sessions? Where do the endpoints put tools relative to the system prompt?
---

# Follow-up runs, 2026-11-13

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Replay tool-use scenarios to investigate missed calls and repeated input."]
    setup --> test1["Try strict and tolerant parsers for calls through the fixed wrapper."] --> measure1["Count completed phases."]
    setup --> test2["Change how tools are supplied on a full catalog or across 30 turns with short or padded replies."] --> measure2["Count completed phases and tokens read again."]
    setup --> test3["Probe where the endpoint places tools relative to the system prompt."] --> measure3["Inspect cached-token counts."]
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | How many of arm C's misses came from the loop's strict `call_tool` wrapper? Does appending tools on open re-read more tokens on the full catalog or in long sessions? Where do the endpoints put tools relative to the system prompt? |
| Compared | [Client designs](../terms.md#open-model-runs): arm A sends all schemas up front, arm B appends a group's tools when it opens, and arm C keeps a fixed tool set, reads schemas as text and calls tools through `call_tool`. Arm C's strict wrapper, which rejects a tool name nested inside `arguments`, against the tolerant one, which accepts it. Arms B and C on the full catalog, B also with the group listing moved from the system prompt into the first tool's description. Arms A, B and C in 30-turn sessions with dry-run results (about 100 tokens) and padded results (about 2,000 tokens of filler added). A cache-count probe of tool placement. |
| Catalog | The subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills. Full-catalog cells: the rewritten groups build (`opt2-rec`) of all 3,036 tools in 271 groups, served locally. Tool calls are dry runs that return the API request they would send. |
| Tasks and samples | The open-model run's 5 scenarios of 6 phases, one user turn each, 15 sessions per cell. 30-turn sessions: all 30 phases in one session, 2 per cell. The probe has no tasks. |
| Models | Tolerant wrapper: GLM-5.3 Flash, Qwen3.6, Gemma 4. Otherwise DeepSeek V4.1 Flash and GLM-5.3 Flash. All through the Hugging Face router. |
| Harness | This repo's own loop, `scripts/agent-run.ts` |
| Measured | Phases done, input tokens not from cache, tokens re-read after an open (prompt not read from cache), first-token time |
| Versions | The run files record `4f0a982`. They ran from the working tree that became `6e59282`. |
| Plan | No plan in this repo |
| Check | `npm run agent:score -- results/agent/<file>.jsonl`. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/agent/`](../results-files.md#resultsagent) |

Results:

- The tolerant wrapper took GLM's arm C from 81 to 85 of 90.
- On the full catalog, appending re-read a median 19.2k tokens after an open on DeepSeek and 22.4k on GLM, against 108 and 101 with the fixed tool set, and 2.2k and 6.3k with the listing in the first tool.
- In 30-turn sessions on DeepSeek with padded results, arm B sent 1.04M input tokens not from cache against 347.4k for arm A and 211.5k for arm C.
- Both Baseten endpoints cache as if tools are rendered ahead of the system prompt.

Main limits:

- The 30-turn cells have two sessions each. The padding is filler of a fixed size.
- Render order is inferred from cache counts, and on GLM from one tool-block size.

## Details

The [open-model run](2026-11-12-open-model-agent-run.md) had five weaknesses that could be checked or fixed with the same loop: cache behaviour was inferred, the loop's `call_tool` handling cost sessions, the catalog was the 237-tool subset, sessions were six turns, and dry-run tool results are about 100 tokens. This section checks each against the data and re-runs what it could. Summaries: `results/agent/2026-11-13-agent-summary-followup.md` and `results/agent/2026-11-13-agent-summary-chains.md`.

## What the first run's data confirms

- On DeepSeek the re-read after appending tools is what sits after the old tool block. Of the 59 cold arm B opens after the first that read more than 256 tokens from cache, 47 read exactly the old tool block from cache, to the endpoint's 256-token step. On GLM the 45 such opens re-read a median 3.2k tokens more than that. Both use an estimate of the tool block in provider tokens from the jump in prompt tokens at each open, which no committed script computes.
- The dry-run results are small. A server tool result was a median of about 105 to 112 tokens in o200k, and an arm B conversation ended at about 4.5k. So the first run measured appending at close to its smallest re-read.
- The three samples of a scenario are near repeats. On the Baseten models they agree on which phases were done in 4 or 5 of 5 scenarios per cell, except GLM in arm A at 2 of 5. So a cell holds about five independent samples.
- Of the 77 `call_tool` wrapper errors in arm C, cold and shared runs together, 64 put the tool's name inside `arguments` (54 in one GLM session, 10 in one Gemma session), 9 were GLM passing `arguments` as a string of invalid JSON, which it corrected within the phase, and 4 were Qwen3.6 sending no name.

## Where the endpoints put tools, from cache counts

`scripts/agent-probe-order.ts` warms a request, then changes one thing and reads `cached_tokens` (`results/agent/2026-11-13-agent-probe-order.txt`).

| Model, tool block | Prompt tokens | Repeat | New system prompt, same tools | First tool changed | Last tool changed |
| :-- | --: | --: | --: | --: | --: |
| DeepSeek V4.1 Flash, 13 tools | 5,548 | 5,376 | 4,352 | 256 | 4,352 |
| DeepSeek V4.1 Flash, 87 tools | 33,181 | 33,024 | 32,000 | 256 | 32,000 |
| GLM-5.3 Flash, 13 tools | 5,313 | 5,120 | 0 | 0 | 0 |
| GLM-5.3 Flash, 35 tools | 14,682 | 14,592 | 0 | 0 | 0 |
| GLM-5.3 Flash, 87 tools | 32,198 | 32,000 | 16,384 | 0 | 18,176 |

- Both Baseten endpoints cache as if tools are rendered ahead of the system prompt: a new system prompt still reads the tool block from cache, and a changed first tool reads nothing. On GLM this shows only with the 87-tool block. Render order is inferred from these counts and was not observed. DeepSeek's public chat template puts the system prompt first, which the counts do not match.
- DeepSeek reuses any shared prefix in 256-token steps. GLM reuses a prompt it has seen in full, and a shared part of one only in coarse steps: nothing under a 14.7k prompt, and about 16k of a 32k one.
- GLM read its cache only when the request carried the `x-session-affinity` header, which the agent loop sends per session. Without it the exact repeat read 0. DeepSeek was the same either way.
- Qwen3.6 on DeepInfra gave inconsistent counts across two runs of the probe.

## A tolerant call_tool

The loop now takes a tool name nested inside `arguments` and says what a rejected call was missing. Arm C again, cold, 15 sessions per cell:

| Model | Arm C as first run | Arm C, tolerant wrapper | Arm B |
| :-- | --: | --: | --: |
| GLM-5.3 Flash | 81/90 | 85/90 | 88/90 |
| Qwen3.6 35B-A3B | 84/90 | 85/90 | 85/90 |
| Gemma 4 26B | 64/90 | 64/90 | 49/90 |

The tolerant wrapper recovered the six misses of the one stuck session. Two new misses appeared in one migration session, which had no wrapper error, so the net gain is four. DeepSeek had no wrapper error in its 30 strict-wrapper sessions and was not run again.

## The full catalog

Arms B and C against the rewritten build of the full catalog, served locally: 3,036 tools in 271 groups, whose listing is 16.5k tokens in the system prompt. Arm A was not run here, since the schemas are 1.38M tokens. Cold, 15 sessions per cell.

| Model | Arm | Phases done | Input tokens not from cache per session, subset | Input tokens not from cache per session, full catalog | Median re-read after an open | Median first token ms after an open |
| :-- | :-- | --: | --: | --: | --: | --: |
| DeepSeek V4.1 Flash | B | 89/90 | 58.1k | 164.0k | 19.2k | 1070 |
| DeepSeek V4.1 Flash | B, listing in the first tool | 86/90 | | 77.2k | 2.2k | 545 |
| DeepSeek V4.1 Flash | C | 88/90 | 38.8k | 55.1k | 108 | 611 |
| GLM-5.3 Flash | B | 88/90 | 90.6k | 275.6k | 22.4k | 1549 |
| GLM-5.3 Flash | B, listing in the first tool | 87/90 | | 159.8k | 6.3k | 1061 |
| GLM-5.3 Flash | C | 86/90 | 30.6k | 73.5k | 101 | 736 |

- Choosing among 271 groups did not cost completion: 86 to 89 of 90 in every cell, as on the subset.
- Appending sent 164.0k input tokens not from cache per session on DeepSeek and 275.6k on GLM, against 55.1k and 73.5k for the fixed tool set. GLM's subset figure for arm C in this table is the tolerant-wrapper run. Its first run sent 32.7k. The group listing sits in the system prompt, which these endpoints' caches place after the tool block, so every open re-read it.
- Moving the listing into the description of `list_groups`, the first tool, put it ahead of everything that changes. The re-read fell to 2.2k and 6.3k tokens, and input not from cache to 77.2k and 159.8k per session. This is a client choice that depends on the endpoint caching tools first.

## Thirty-turn sessions and larger results

Each chained session runs all 30 phases, in scenario order or in reverse. The sessions in arms B and C open 15 or 16 distinct groups, 16 in most. Two DeepSeek sessions in scenario order also reopened groups they had open, for 29 opens each, so the scorer's mean opens per session is 22.5 for those cells. `--pad-results 2000` adds about 2,000 tokens of filler to every server tool result. Two sessions per cell, cold. Mean input tokens not read from cache per session over 30 phases:

| Model | Results | Arm A | Arm B | Arm C |
| :-- | :-- | --: | --: | --: |
| DeepSeek V4.1 Flash | dry-run size | 237.1k | 277.5k | 154.7k |
| DeepSeek V4.1 Flash | padded | 347.4k | 1.04M | 211.5k |
| GLM-5.3 Flash | dry-run size | 214.1k | 855.8k | 225.3k |
| GLM-5.3 Flash | padded | 1.36M | 1.10M | 1.11M |

- The re-read after an open grew through the session. On DeepSeek with dry-run results it went from 1.5k tokens at the first open to 20.9k at the sixteenth. With padded results it passed 100k.
- With padded results on DeepSeek, appending sent 1.04M input tokens not from cache over 30 phases, against 347.4k for all schemas up front and 211.5k for the fixed tool set. With dry-run results it sent 277.5k against 237.1k and 154.7k. Arm A started cold in these sessions. The 2026-11-14 sessions below add four sessions to each DeepSeek cell and an arm A whose tool block is already cached.
- By the end of a session arm B had loaded 203 of the 237 tools. An appending client that never unloads ends up sending most of the catalog and re-reading the conversation on the way.
- GLM's cache missed with no tool change in long sessions, 2 to 16 times per roughly 150 requests in every cell but unpadded arm A. Four misses in padded arm A re-read 1.7M tokens. DeepSeek had none in about 790 such requests. The GLM row measures that endpoint's cache more than the client design.
- Completion held at 58 to 60 of 60 phases in every cell.

## Limits

- The GLM cells and DeepSeek's cold arm A with dry-run results have two chained sessions each, one per order. The other DeepSeek cells have six, after the 2026-11-14 runs. The padding is filler of a fixed size, a stand-in for real response bodies and not a measurement of them. The full catalog was served by a local dev server. Arm C in these runs uses the tolerant wrapper.
- The listing-in-the-first-tool variant was tried on the full catalog and arm B only.
- Render order on the Baseten endpoints is inferred from cache counts, and on GLM from one tool-block size.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run agent:score -- results/agent/<file>.jsonl [more files]`, no model called. Files in [`results/agent/`](../results-files.md#resultsagent).

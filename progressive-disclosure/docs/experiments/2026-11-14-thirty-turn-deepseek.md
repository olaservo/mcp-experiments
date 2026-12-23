---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/script
  - model/deepseek-v4-1-flash
date: 2026-11-14
status: not-reviewed
published: false
question: Does the 2026-11-13 30-turn comparison of appending tools against all schemas up front, in input tokens and input tokens not read from cache, hold with more sessions, and with arm A's tool block already cached?
---

# More 30-turn sessions on DeepSeek, 2026-11-14

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["DeepSeek handles 30 turns with short or padded tool replies."]
    setup --> a_cold["All 237 schemas up front, reading nothing another session cached"] --> measure["Track total and uncached input tokens through the turns, and count completed phases."]
    setup --> a_cached["All 237 schemas up front, tool block cached by a warm-up session"] --> measure
    setup --> b["A group's tools appended to tools when it opens"] --> measure
    setup --> c["A fixed tool set, schemas read as tool-result text"] --> measure
    setup --> test1["Repeat each with dry-run results and with about 2,000 tokens of padding"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Does the 2026-11-13 30-turn comparison of appending tools against all schemas up front, in input tokens and input tokens not read from cache, hold with more sessions, and with arm A's tool block already cached? |
| Compared | The client designs of the [open-model runs](../terms.md#open-model-runs). Arm A sends all 237 schemas up front. It ran cold, reading nothing another session cached, and with its tool block cached by a warm-up session. Arm B appends a group's tools to `tools` when it opens. Arm C keeps a fixed tool set and reads schemas as tool-result text. Each with dry-run results (about 100 tokens) and padded results (about 2,000 tokens of filler added). |
| Catalog | The subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills. Tool calls are dry runs that return the API request they would send. |
| Tasks and samples | All 30 phases of the five scenarios in one session, a phase being one user turn. 6 sessions per cell: 3 seeds in scenario order and 3 in reverse. Cold arm A with dry-run results stayed at 2. |
| Models | DeepSeek V4.1 Flash only, on Baseten through the Hugging Face router, thinking off |
| Harness | This repo's own loop, `scripts/agent-run.ts` |
| Measured | Input tokens and input tokens not read from cache per session through each turn, phases done |
| Versions | Results first committed in `41e2e76`. |
| Plan | No plan in this repo |
| Check | `npm run agent:score -- results/agent/<file>.jsonl [more files]`. Rerun on 2026-12-08: the card's figures reproduce. |
| Raw data | [`results/agent/`](../results-files.md#resultsagent) |

Results:

- With padded results, by turn 30 arm B sent 10.94M input tokens against 17.81M for cold arm A and 19.25M for arm A with the block cached, and 1.03M not read from cache against 347.4k and 149.5k.
- With dry-run results, arm B sent 5.95M input tokens against 15.00M and 16.92M, and 274.3k not read from cache against 237.1k and 40.5k.
- Arm C sent 7.00M input tokens with dry-run results and 10.02M with padded results, 146.8k and 231.0k of them not read from cache.
- Phases done: 180 of 180 in arm B with both result sizes. Both padded arm A cells did 179, and padded arm C 177.

Main limits:

- One model. Cold arm A with dry-run results has two sessions, and the GLM cells were not run again.
- Sixteen sessions ended in an HTTP 429 or 503 and were run again with the same seed.

## Details

The 2026-11-13 chained cells were two sessions each, and every arm A session started cold. Samples 2 and 3 were added to the DeepSeek cells, which makes six sessions per cell: three seeds in each order. Arm A was also run with `--shared` after a warm-up session, so its tool block was in the cache before each session's first request. Cold arm A with dry-run results and the GLM cells were not run again. Mean tokens per session through turn 30, over the sessions that ran all 30 phases:

| Results | Tokens | Arm A, cold | Arm A, tool block cached | Arm B | Arm C |
| :-- | :-- | :-- | :-- | :-- | :-- |
| dry-run size | input | 15.00M (two sessions) | 16.92M | 5.95M | 7.00M |
| dry-run size | not read from cache | 237.1k (two sessions) | 40.5k | 274.3k | 146.8k |
| padded | input | 17.81M | 19.25M | 10.94M | 10.02M |
| padded | not read from cache | 347.4k | 149.5k | 1.03M | 231.0k |

- With both result sizes arm B sent fewer input tokens than either arm A by turn 30 and had more not read from cache.
- A cold arm A session's first request carries the 203k-token tool block. Through turn 6, cold arm A had 211.3k input tokens not read from cache with dry-run results and arm A with the block cached 9.5k.
- Arm A with the block cached still reads it on every request, over a median 77 requests: 16.92M input tokens through turn 30 with dry-run results, 40.5k of them not read from cache.
- Arm C sent fewer input tokens than arm A and more than arm B with dry-run results. With padded results it sent the fewest of the four, and had fewer not read from cache than arm B and cold arm A.
- Phases done: 180 of 180 in arm B with both result sizes, and in arm C and cached arm A with dry-run results. Both padded arm A cells did 179, and padded arm C 177.
- Sixteen sessions ended in an HTTP 429 or 503 from the provider, eleven while about 14 sessions ran at once and five at three at a time. Each was run again with the same seed. The files keep the errored sessions, and the scorer leaves one out when its re-run completed. No completed session re-read more than half of its previous prompt outside the request after an open. The five sessions run last are in files dated 2026-11-15, the UTC date.

## Limits

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run agent:score -- results/agent/<file>.jsonl [more files]`, no model called. Files in [`results/agent/`](../results-files.md#resultsagent).

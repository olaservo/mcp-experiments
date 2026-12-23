---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/script
  - model/glm-5-3-flash
  - model/deepseek-v4-1-flash
  - model/gpt-6-1-terra
  - model/gemini-4-hydrogen
  - model/haiku-5-5
date: 2026-11-19
status: not-reviewed
published: false
question: Which endpoints can load a deferred tool, declared with its schema kept out of the prompt, mid-session and still read the earlier prompt from cache? How many input tokens not read from cache does a session take when opening a group loads its tools by reference?
---

# Deferred loading on Baseten direct, 2026-11-19 to 2026-11-21

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["A client needs tool schemas partway through a conversation."]
    setup --> test1["Probe each endpoint’s deferred loading against appending the same tools."] --> measure1["Check whether the tool can be called and the earlier prompt stays cached."]
    setup --> test2["Run tasks with all schemas up front, appended tools, schemas as text or tools loaded by reference."] --> measure2["Count completed phases and input tokens read again after an open."]
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Which endpoints can load a [deferred](../terms.md#deferral-loading-and-search) tool, declared with its schema kept out of the prompt, mid-session and still read the earlier prompt from cache? How many input tokens not read from cache does a session take when opening a group loads its tools by reference? |
| Compared | Probes: each vendor's documented way to load a tool mid-session, such as Baseten's `tool_reference` blocks, against a control that appends the same tools to `tools`. Sessions: four client designs from the [open-model runs](../terms.md#open-model-runs). Arm A sends all 237 schemas up front. Arm B appends a group's tools to `tools` when it opens. Arm C keeps a fixed tool set, reads schemas as tool-result text and calls tools through `call_tool`. Arm D declares all 237 tools deferred, and opening a group returns `tool_reference` blocks that load its tools. |
| Catalog | Probes: the 24 tools of the subset's KV and D1 groups. Sessions: the subset, 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills. Tool calls are dry runs that return the API request they would send. |
| Tasks and samples | Probes: no tasks, one to five runs per request. Sessions: 5 scenarios of 6 phases, a phase being one user turn, 15 sessions per cell, 9 complete in arm A, and 6 thirty-turn sessions per cell for arm D. |
| Models | Probes: GLM-5.3 Flash and DeepSeek V4.1 Flash on Baseten, both on its own endpoint and through the Hugging Face router, GPT-6.1 Terra, Gemini 4 Hydrogen, Haiku 5.5. Sessions: DeepSeek on Baseten's own endpoint (Baseten direct). |
| Harness | This repo's scripts: one probe script per vendor, and its own loop, `scripts/agent-run.ts`, for the sessions |
| Measured | Prompt and cached tokens, tool called, phases done, tokens re-read after an open (prompt not read from cache) |
| Versions | The session files record `73d4f67` in their headers and ran from the working tree that became `433defe`. Probe files committed from `863be72` to `779ba7e`. |
| Plan | No plan in this repo |
| Check | `npm run agent:score -- results/agent/2026-11-20-agent-direct-<file>.jsonl`. The probes are text files. Rerun on 2026-12-08: the card's figures reproduce. |
| Raw data | [`results/agent/`](../results-files.md#resultsagent) |

Results:

- On Baseten direct, a `tool_reference` load read the whole earlier prompt from cache. Appending the same tools read 0 to 4,608 tokens.
- Through the Hugging Face router, after the second open neither model called a D1 tool.
- On Anthropic, OpenAI and Gemini, the append control read 0 from cache at every load.
- Arm D did 87 of 90 phases with 37.4k input tokens not read from cache per session, against 55.7k in arm B and 35.8k in arm C.

Main limits:

- The sessions are one model on one endpoint on one evening. The probe table is one request per row.
- The 30-turn comparison sets arm D on Baseten direct against arms B and C through the router six days earlier.

## Details

The [open-model runs](2026-11-12-open-model-agent-run.md) assumed the Baseten endpoints could not load tools mid-session. That came from one probe, sent through the Hugging Face router in the chat templates' request shape. Baseten documents deferred loading in another shape: `defer_loading` beside `function` on each tool, and a tool result of `tool_reference` blocks keyed by `tool_name`. These runs test that shape. The earlier sections stand as measurements of a client that appends to `tools`.

## Deferred loading probes

`scripts/agent-probe-deferred.ts` sends `open_group` plus the 24 tools of `kv-api` and `d1-api`, with about 7k tokens of filler in the system prompt (`results/agent/2026-11-19-agent-probe-deferred.txt`). One conversation per model and one request per row. Each cell is prompt tokens / cached tokens.

| Request | GLM-5.3 Flash, Baseten direct | DeepSeek V4.1 Flash, Baseten direct | GLM-5.3 Flash, Hugging Face router | DeepSeek V4.1 Flash, Hugging Face router |
| :-- | --: | --: | --: | --: |
| 24 tools deferred, first turn | 7,509 / 0 | 7,013 / 0 | 14,812 / 0 | 14,504 / 0 |
| `open_group` only, first turn | 7,505 / 0 | 7,021 / 0 | 7,507 / 0 | 7,039 / 0 |
| After opening kv, `tool_reference` by `tool_name` | 11,753 / 7,424 | 11,462 / 6,912 | 14,829 / 14,592 | 14,554 / 14,336 |
| After opening d1, `tool_reference` by `tool_name` | 14,918 / 11,520 | 14,813 / 11,264 | 7,917 / 0 | 7,580 / 0 |
| Control, kv appended to `tools` | 11,748 / 0 | 11,406 / 256 | 11,750 / 0 | 11,425 / 256 |
| Control, d1 appended to `tools` | 14,913 / 0 | 14,702 / 4,608 | 14,915 / 0 | 14,724 / 4,608 |

- On Baseten direct the deferred schemas stayed out of the prompt, each reference loaded its group's schemas, and the request read the whole earlier prompt from cache. Both models called the loaded tool.
- Appending the same tools to `tools` on the same endpoint read 0 to 4,608 tokens from cache.
- Through the router the 24 deferred tools were sent in full on the first turn. After the second open the prompt fell to 7.9k and 7.6k tokens and neither model called a D1 tool. Which layer behind the router produced this was not determined.
- The 2026-11-12 probe put `defer_loading` inside `function` and keyed its reference by `name`. On Baseten direct a flag inside `function` is ignored (14,814 and 14,478 prompt tokens on the first turn), and a `name`-keyed reference returns the HTTP 400 that probe got. DeepSeek's template path, `tools` on a later system message, was not tried on Baseten direct.
- `scripts/repro-deferred-loading.mjs` repeats the comparison with one deferred tool on DeepSeek, three runs (`results/agent/2026-11-20-repro-deferred-loading.txt`). After a `tool_reference` result, Baseten direct gave 7,484 to 7,490 prompt tokens with 3,840 cached and the model called the tool, in three of three. OpenRouter pinned to Baseten gave 3,909 to 3,911 prompt tokens and the model called `group_search` again, in three of three.
- Three other vendors' loading shapes were run against the same append control, which read 0 from cache at every load on all three. On Anthropic Messages with Haiku 5.5, a `tool_reference` result and a `tool_addition` system message both read the whole earlier prompt from cache, in three runs direct and three through OpenRouter (`results/agent/2026-11-21-agent-probe-anthropic.txt`). On OpenAI's Responses endpoint with GPT-6.1 Terra, a `tool_search_output` item read the whole earlier prompt at both loads, and an `additional_tools` item read the first 6.8k tokens at both, in five runs (`results/agent/2026-11-20-agent-probe-responses-openai.txt`). On the Gemini Interactions API with Gemini 4 Hydrogen, schemas returned in a `function_result` read the previous request from cache at both loads, in three runs (`results/agent/2026-11-21-agent-probe-gemini.txt`).
- The other `2026-11-20-agent-probe-*` and `2026-11-21-agent-probe-openrouter-*` files hold the same shapes sent through OpenRouter. They are not summarised here.

## Arm D on Baseten direct

`agent-run.ts --arm D` puts all 237 tools in `tools` with `defer_loading` from the first request, and `open_group` answers with `tool_reference` blocks. `--base-url` and `--key-env` send any arm to a provider's own endpoint. DeepSeek V4.1 Flash on `https://inference.baseten.co/v1`, the same five scenarios, three samples, cold, on 2026-11-20 (`results/agent/2026-11-20-agent-summary-direct.md`). Arm C used the tolerant wrapper.

| Arm | Complete sessions | Phases done | Valid arguments | Input tokens not from cache | Median re-read after an open | Requests after an open re-reading over half |
| :-- | --: | --: | --: | --: | --: | --: |
| A, all schemas up front | 9 | 67/67 | 98% | 209.2k | | |
| B, tools appended on open | 15 | 90/90 | 98% | 55.7k | 3.0k | 18 of 75 |
| C, fixed tool set | 15 | 90/90 | 98% | 35.8k | 90 | 0 of 77 |
| D, deferred and loaded by reference | 15 | 87/90 | 98% | 37.4k | 33 | 0 of 74 |

- Arm D kept its cache across opens.
- Arm D's three missed phases are in two sessions. In one the model used an `r2-buckets` tool it already had and never opened `r2-super-slurper`. In the other it sent a URL-encoded key name. Neither is a failed load.
- Six of arm A's 15 sessions ended in HTTP 429, so its token figures are a mean over nine sessions with an uneven mix of scenarios. The scorer leaves out an errored session that finished no phase, so its table shows 13 sessions and 4 errors.
- With the tool block shared between sessions, arm B had 42.0k input tokens not read from cache per session with 9 of 75 requests after an open re-reading over half, and arm D 37.5k with 0 of 75. Each has 14 complete sessions (`results/agent/2026-11-20-agent-summary-direct-shared.md`).
- Arm D in 30-turn sessions, six per cell, completed 178 of 180 phases with both result sizes, with 107.0k input tokens not read from cache per session with dry-run results and 214.6k with padded ones. No request after an open re-read over half, in 118 and 121 such requests (`results/agent/2026-11-20-agent-summary-chain30-d-direct.md`). Through the router on 2026-11-14, arm B had 274.3k and 1.03M and arm C 146.8k and 231.0k ([30-turn sessions](2026-11-14-thirty-turn-deepseek.md)). Those cells differ from arm D's in endpoint and date.
- GLM-5.3 Flash was not run in arm D. Both its smoke sessions ended in HTTP 429.

## Limits

- The sessions are one model, DeepSeek V4.1 Flash, on one endpoint on one evening. GLM-5.3 Flash on Baseten direct is one probe conversation.
- The probe table is one request per row. The repeats are the three reproduction runs and the other vendors' three to five runs.
- The arms ran one after another under rate limiting, and 36% to 95% of requests were retried. First-token times are not compared.
- The 30-turn comparison sets arm D on Baseten direct against arms B and C through the router six days earlier.
- The router's behaviour is as observed on 2026-11-19.
- The run files record `73d4f67` in their headers. Arm D was committed at `433defe`, so they ran from the working tree that became it.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run agent:score -- results/agent/2026-11-20-agent-direct-<file>.jsonl`, no model called. The probes are text files. Files in [`results/agent/`](../results-files.md#resultsagent).

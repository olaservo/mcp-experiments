---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/script
  - model/qwen3-5-9b
  - model/qwen3-14b
  - model/qwen3-6-35b-a3b
  - model/glm-5-3-flash
  - model/deepseek-v4-1-flash
  - model/gemma-4-26b
  - model/opus-5-5
  - model/sonnet-5-5
  - model/haiku-5-5
  - model/gpt-6-astra
  - model/gpt-6-1-sol
  - model/gpt-6-1-terra
  - model/gpt-6-luna
  - model/gemini-4-argon
  - model/gemini-3-8-flash
  - model/kimi-k3-1-pro
  - model/jev
date: 2026-11-10
status: not-reviewed
published: false
question: Does the rewritten groups build still lead on tasks written by models that never saw the groups or tools?
---

# Held-out task set, 2026-11-10

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["20 new requests were written from product names without seeing the catalog."]
    setup --> opt2["139 top-level product groups with generated descriptions"] --> measure["Ask for one pick per task and score it against the answer key."]
    setup --> opt2_rec["One level of 271 groups with task-vocabulary descriptions"] --> measure
    setup --> flat["All 3,036 tool names with first description lines, no groups"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Does the rewritten groups build still lead on tasks written by models that never saw the groups or tools? |
| Compared | Three listings of the full catalog, each shown with the index of the five skills. Groups rewritten (`opt2-rec`): one level of 271 groups with task-vocabulary descriptions. Groups as generated (`opt2`): 139 top-level groups by Cloudflare product, with generated descriptions. Flat names (`flat`): all 3,036 tool names with each tool's first description line, no groups. See [server variants](../terms.md#server-variants). |
| Catalog | The full catalog: all 3,036 tools from 136 products of Cloudflare's API MCP server, plus five Cloudflare skills, served locally. No tool is called. |
| Tasks and samples | 20 held-out tasks (v3), written by Fable 5.2 and Gemini 3.6 Flash from a product name alone. 1 sample each. |
| Models | The 16 models of round two (2026-11-09): six open models with thinking off and ten hosted models at their lowest reasoning setting. Qwen3 14B skipped flat names (40k context). Two list classifiers that generate no text, the OpenAI Decisions API and TypeSafe's Jev, ran on the as-generated groups only. |
| Harness | This repo's `scripts/select.ts`, one API request per pick and no agent loop |
| Measured | Correct picks out of 20. In this [selection trial](../terms.md#selection-trial) the model sees the listing and names one group, skill or tool. The flat arm is scored strictly, counting only tools that do the job, and under a first-call rule decided after the results, which also accepts a lookup the job starts with. |
| Versions | Tasks first committed in `1f9777b`, and results in `c45f226`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/select.ts --replay results/select/2026-11-10-<file>.jsonl` prints a file's summary. Rerun on 2026-12-07: the card's figures reproduce, except the first-call rule, which comes from `scripts/v3-rescore.ts`. |
| Raw data | [`results/select/`](../results-files.md#resultsselect) |

Results:

- On the rewritten build the open models scored 17 to 19 of 20 and the hosted models 18 to 20.
- On the as-generated build the open models scored 3 to 18 and the hosted models 16 to 20. EU processing was missed 14 times across models and classifiers.
- On flat names under the first-call rule the hosted models score 18 to 20. Under strict scoring a lookup first scored a miss, such as `zones_list` on 37 picks.
- The Decisions API scored 17 and Jev 15 on the as-generated listing.

Main limits:

- 20 tasks, 14 from one writer and 6 from the other, one sample each.
- The near neighbours, groups close to the right one that count as misses, were listed after the runs, and the flat first-call rule was decided after seeing the results.
- The task rules forbid the product name, which is the only vocabulary the as-generated build's templated descriptions carry, so the as-generated gap on this set is partly by construction.

## Details

The v2 tasks were written by this demo's author, who had read the group descriptions. The v3 set was written by two models the demo does not test, from a product name alone, and run on the full catalog against the three servers from round two.

## How the tasks were made

- `scripts/write-tasks.ts` gave Fable 5.2 and Gemini 3.6 Flash one product at a time, as `Cloudflare <product> (API directory "<dir>")`, with rules: one or two sentences, no product, Cloudflare or API names, a job done by reading or changing account resources, and SKIP for a product the writer does not know. Neither writer saw a group listing, a tool name or a description. Products were drawn from the 136 forge directories in a seeded order (mulberry32, seed 20261109), and each writer took 3 of the 10 subset products and 7 of the others.
- Six of the first 20 tasks spanned products, missed their product or repeated its name (smartShield, emailAuth, observability, signedUrl, connectorTelemetrySnapshots, diagnostics). Fable redrew them from the next products in the same stratum, with two added rules: the job needs only this product, and no word from its name. It skipped cps and connectorInterrupts in the redraw, and webAssets in the first pass. The final set is 14 Fable tasks and 6 Gemini tasks in `results/tasks/v3/tasks.json`. Every reply, skips included, is in `results/tasks/v3/raw.jsonl`.
- Accepted answers were fixed before any model ran. `scripts/v3-answers.ts` names the tools that do any step of each task, by name prefix from the catalog. It accepts a top-level group when that group or one nested under it returns one of those tools from `groups/get` on the served variant, and writes `tasks/select-v3.json`. Six near neighbours are not among the accepted groups and count as misses: `dls-api` for EU processing, `connector-telemetry-snapshots-api` and `connectors-api` for the appliance events, `network-api` for the private connection, `ai-gateway-logs` for the LLM proxy and `web-assets-labels` for the endpoint inventory. This list was written after the runs, and the accepted answers were not changed. The EU-processing task was written from the product `dls`. The catalog's `dls` tools do not create or list regional hostnames, so `dls-api` is a miss.
- `npm run select -- --tasks v3`, with the same prompts and settings as round two: one sample, the skill index in every prompt. Three arms: 271 rewritten groups (16,538 tokens), 139 as-generated groups (3,856) and 3,036 tool names flat (81,586). Raw answers are in `results/select/2026-11-10-select3-full-*.jsonl`.

## Selection

Correct picks out of 20. The two flat columns are explained below the table.

| Model | Rewritten, 271 groups | As-generated, 139 groups | Flat names, strict | Flat names, first-call rule |
| :-- | --: | --: | --: | --: |
| Qwen 3.5 9B | 17 | 3 | 15 | 15 |
| Qwen3 14B | 17 | 9 | not run (40k context) | |
| GLM-5.3 Flash | 19 | 14 | 20 | 20 |
| DeepSeek V4.1 Flash | 19 | 18 | 20 | 20 |
| Qwen3.6 35B-A3B | 19 | 9 | 17 | 17 |
| Gemma 4 26B | 19 | 16 | 15 | 17 |
| Opus 5.5 | 20 | 19 | 15 | 19 |
| Sonnet 5.5 | 20 | 19 | 18 | 20 |
| Haiku 5.5 | 20 | 19 | 18 | 19 |
| GPT-6 Astra | 20 | 19 | 13 | 19 |
| GPT-6.1 Sol | 20 | 18 | 13 | 19 |
| GPT-6.1 Terra | 20 | 18 | 11 | 18 |
| GPT-6 Luna | 18 | 16 | 19 | 20 |
| Gemini 4 Argon | 20 | 19 | 11 | 19 |
| Gemini 3.8 Flash | 20 | 19 | 15 | 19 |
| Kimi K3.1 Pro | 20 | 20 | 18 | 19 |
| Decisions API (Luna) | over 255 choices | 17 | | |
| Jev | too long | 15 | | |

- On the rewritten build the open models scored 17 to 19 and the hosted models 18 to 20, close to their round-two scores on the v2 tasks. The largest group of misses is one task: 5 of 12 on the private connection (`workers-vpc-api` 3, `network-api` 2). Two went to `connector-telemetry-snapshots-api` for the appliance events and two were on the LLM proxy. Three tasks were missed once each.
- On the as-generated build the open models scored 3 to 18, and five of them lost 3 to 14 tasks against the rewritten build. The hosted models scored 16 to 20. EU processing was missed 14 times across models and classifiers (`zones-api` 7, `dls-api` 5). Its tools sit in `addressing-api`, whose templated description names only the product. This repeats round one's finding on templated descriptions on tasks nobody tuned for, with a wider gap.
- One Haiku answer on the as-generated build gave `queues-api`, the accepted group, twice with a sentence between. The parser of the time rejected it, and this table showed 18 until 2026-11-23, when the answer was parsed again.
- Flat, strict: the prompt asks for the tool a model would call first, and the committed answers list only the tools that do the job. A lookup first therefore scored a miss: `zones_list` on 37 picks, mostly for tasks that name a domain, and `d1_list` on 6 picks before a query. `scripts/v3-rescore.ts` applies a first-call rule decided after the results. It also accepts any tool of a needed tool's product, as v2's product prefixes did, and `zones_list` or `zones_get` when a needed tool's path takes `{zone_id}` (9 tasks, read from the catalog). Under it the hosted models score 18 to 20 flat, against 18 to 20 on the rewritten build. Groups did not measurably change what the hosted models picked. The open models do not move except Gemma, 15 to 17. The committed scoring and `--replay` are unchanged.
- The custom-pages task names a zone, but this catalog's custom-pages tools are account-level, so its 7 `zones_list` picks stay misses under the first-call rule.
- Writers: on the rewritten build the Claude models scored 60 of 60 and the Gemini models 40 of 40, across both writers' tasks. On the as-generated build the Claude models scored 41 of 42 on Fable's tasks and 16 of 18 on Gemini's, and the Gemini models 12 of 12 on Gemini's and 26 of 28 on Fable's. Each family scored higher on its own writer's tasks, which this set is too small to separate from chance. Three of those misses are `dls-api` on the EU-processing task. The rewritten build is at ceiling and shows nothing either way. On flat names under strict scoring the Gemini models scored 10 of 12 on Gemini's tasks and 16 of 28 on Fable's, and the Claude models 16 of 18 and 35 of 42.
- The classifiers ran on the as-generated listing only, for the reasons in round two: the Decisions API scored 17 and Jev 15.

## Limits

- 20 tasks, 14 from one writer and 6 from the other, one sample each. The accepted tools per task are this demo's judgment, fixed before the runs. The list of near neighbours that count as misses was written after them. The flat first-call rule was decided after seeing the results, and both scores are shown. The task rules forbid the product name, which is the only vocabulary the templated descriptions carry, so the as-generated gap on this set is partly by construction.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/select.ts --replay results/select/2026-11-10-<file>.jsonl` prints a file's summary without calling a model. Files in [`results/select/`](../results-files.md#resultsselect).

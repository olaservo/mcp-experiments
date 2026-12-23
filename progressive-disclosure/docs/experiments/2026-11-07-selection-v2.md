---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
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
date: 2026-11-07
status: not-reviewed
published: false
question: Does a model still pick the right group when the task does not name the product?
---

# Selection trial, v2 tasks: the job without the product name

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["A request describes the job and leaves out the product name."]
    setup --> opt2["13 or 139 product groups with generated descriptions, plus three workflow groups"] --> measure["Score the model’s first pick. The repeat adds a skill list to every prompt."]
    setup --> flat_names["238 or 3,036 tool names with first description lines"] --> measure
    setup --> flat_schemas["The 238 tools with their input schemas"] --> measure
    setup --> test1["Repeat each with the five skills' names and descriptions in every prompt"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Does a model still pick the right group when the task does not name the product? |
| Compared | The model reads one listing and picks once. Groups as generated (`opt2`): tools grouped by Cloudflare product with generated descriptions, plus a workflow group for each of the three skills that have API tools, 13 top-level groups on the subset and 139 on the full catalog ([variants](../terms.md#server-variants)). Flat names: every tool's name and first description line, 238 or 3,036. Flat schemas: the 238 tools with input schemas. The 2026-11-08 run adds the skill index, the five skills' names and descriptions, to every prompt. |
| Catalog | Subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills, on this repo's deployed Workers. Counts here say 238 because the servers also listed a `demo_info` tool. Full: all 3,036 tools from 136 products, served locally. No tool is called. |
| Tasks and samples | 20 tasks that describe the job without naming the product, 1 sample each. Run on 2026-11-07 and again on 2026-11-08. |
| Models | 6 open models through the Hugging Face router, thinking off. 10 hosted models at their lowest reasoning setting. 2 classifiers, the OpenAI Decisions API and TypeSafe's Jev, which pick from the group list without generating text, groups listings only ([models](../terms.md#selection-trial)). |
| Harness | This repo's `scripts/select.ts`, one API request per pick and no agent loop |
| Measured | Correct picks |
| Versions | Code and results first committed in `fcf93c4`. |
| Plan | `NOTES.md` section 6 planned it and section 9 reports it "run as planned". Both are in `fcf93c4`, committed after the runs, and were removed in `0d30f50`. |
| Check | `npx tsx scripts/select.ts --replay results/select/<file>.jsonl`, which calls no model. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/select/`](../results-files.md#resultsselect), `2026-11-07-select2-*` and `2026-11-08-select2-*` |

Results, from the 2026-11-08 run:

- Subset, groups and flat names: 18 to 20 of 20 for every open model but the 9B, at 16 and 15.
- At 139 groups Qwen3 14B drops to 13, Qwen3.6 35B-A3B to 15 and the 9B to 10. GLM, DeepSeek and Gemma hold 17 to 19.
- Every hosted chat model scores 17 to 20 of 20 in every mode at both sizes. Jev scored 20 at 13 groups and 16 at 139.
- The skill index took Haiku from 7 to 18 at 238 names and from 1 to 17 at 3,036.

Main limits:

- One sample per task. Read each cell as tasks, not answers, and two cells that differ by one or two as the same result ([index limits](../results.md#selection-trial)).
- The scorer (`score()`) accepts a skill wherever its same-named workflow group is accepted, so some correct workflow picks from the groups listings are the skill alone.

## Details

20 tasks behind `--tasks v2`, one sample each. Each describes the job and not the product ("Serve 50 GB of user uploads to browsers on another origin, so cross-origin headers are needed"), with pairs that one group answers: routing against sending, queues against Durable Objects, KV against D1 and R2, Workers against containers. Three are knowledge tasks (the state holder, the alarm review and the fetch handler), and two have no fit in the subset (the fetch handler and rotating the account token). Six open models through the Hugging Face router with thinking off: Qwen 3.5 9B, Qwen3 14B, GLM-5.3 Flash, DeepSeek V4.1 Flash, Qwen3.6 35B-A3B and Gemma 4 26B-A4B. The `flat-schemas` mode puts the whole `tools/list` result with input schemas in the prompt, 157,642 tokens at 238 tools. The 14B model was not run on that or on the 81k-token full name list, which exceed its 40k context. Against the 3,036-tool catalog the scoring also accepts the products the subset lacks that fit a task: `dns-api`, `email-auth-api` and `email-domains-api` for the mail DNS check, `workflows-api` for retried background jobs, `workers-builds-api` and `builds-api` for pushing a build, `flagship-api` for feature flags, and `accounts-api` or `user-api` for rotating an account token, which the subset cannot do.

The set ran twice. The first run, on 2026-11-07, showed the model tools and, in groups mode, groups. Both servers also serve five skills over the Skills extension, and a Skills-extension client would show those too, but the prompt left them out. So a knowledge task had no answer in flat mode. The second run, on 2026-11-08, added the `skills/list` index to every prompt (five names and descriptions, about 190 tokens) and a `{"skill":"<name>"}` answer. A skill counts where the same-named workflow group counts, and `workers-best-practices` counts for the fetch-handler question and `wrangler` for the deploy and schedule tasks. The tables below are the second run. Raw answers are in `results/select/2026-11-07-select2-*.jsonl` and `results/select/2026-11-08-select2-*.jsonl`, and the `.txt` summaries show every model's pick per task. Three 2026-11-07 full-catalog files (`select2-full-flat`, `select2-full-groups` and `select2-full-groups-hosted`) were scored before those full-catalog answers were accepted, so their `correct` column is lower than their `.txt` summaries, which are replays under the final answers. The first-run numbers below are the replayed ones. With one sample per task, two cells that differ by one or two are the same result. The notes below call out differences of three or more in the flat modes and of two or more in groups mode.

## Open models

| What the model read | Tokens before the task | Qwen 3.5 9B | Qwen3 14B | GLM-5.3 Flash | DeepSeek V4.1 Flash | Qwen3.6 35B-A3B | Gemma 4 26B |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| 13 groups and 5 skills (238-tool subset) | 633 | 16/20 | 18/20 | 19/20 | 19/20 | 19/20 | 19/20 |
| 139 groups and 5 skills (3,036-tool catalog) | 3,873 | 10/20, right name 13 | 13/20, right name 14 | 18/20 | 17/20 | 15/20 | 19/20 |
| 238 tool names and 5 skills, flat | 6,911 | 15/20 | 19/20 | 18/20 | 20/20 | 19/20 | 19/20 |
| 238 tools with schemas and 5 skills, flat | 157,834 | 9/20 | not run (40k context) | 19/20 | 19/20 | 16/20 | 19/20 |
| 3,036 tool names and 5 skills, flat | 81,605 | 5/20 | not run (40k context) | 19/20 | 19/20 | 18/20 | 18/20 |

- On the subset, groups and the flat name list read the same: 18 to 20 of 20 for every model but the 9B, which is at 16 and 15.
- At 139 templated groups the mid-size open models drop: Qwen3 14B to 13, Qwen3.6 35B-A3B to 15, the 9B to 10. GLM, DeepSeek and Gemma hold 17 to 19. The misses go to neighbouring products: `pipelines-api` for a dead-letter destination, `durable-objects` for relational tables, feature flags, a nightly schedule or retried jobs, `iam-api` for rotating a token, `pages-api` for serving uploads.
- At 3,036 tool names with the skill index, the four larger models score 18 or 19. GLM, DeepSeek and Qwen3.6 are above their 139-group scores and Gemma is one below. The 9B model falls to 5 and answers none on 14 of 20.
- Full schemas at 238 tools left GLM, DeepSeek and Gemma within one task of their names-only scores (19, 19 and 19 against 18, 20 and 19) and cost Qwen3.6 three (16 against 19). The 9B model dropped from 15 to 9 and answered none on 9 tasks. Three of Qwen3.6's four schema misses are `skill:workers-best-practices` for a queue or R2 task. The fourth is `skill:durable-objects` for the feature-flags task.
- What the skill index changed, by three or more tasks in the flat modes and by more than one in groups mode: the 9B model at 13 groups went from 10 to 16, and Qwen3 14B at 238 names from 15 to 19. The 9B model also went from 12 to 15 at 238 names and from 9 to 5 at 3,036, and Qwen3.6 from 20 to 16 on the schema control. At 3,036 names, GLM went from 16 to 19, Qwen3.6 from 13 to 18 and Gemma from 13 to 18. In groups mode the 9B model went from 7 to 10 at 139 groups and Gemma from 17 to 19. The other four larger models' groups cells moved by at most one. Eleven of the twenty tasks accept a skill as an answer, and the models take it: 3 to 11 skill answers per model on the 238 flat names, and the fetch-handler question went to a skill from every model in every mode. The class review went to a skill in the flat modes, except the 9B model's none at 3,036 names, and to the skill or its workflow group in groups mode.
- Four flat tasks expect a specific tool (rotate the secret, a lifecycle rule, a schedule, the mail DNS check). A model that answers with the product's list tool first is scored as a miss, and so is `skill:workers-best-practices` for a Workers task, where `wrangler` is accepted.
- Where a task accepts either the workflow (as a group or as a skill) or the product's API group, the open models took the workflow on 3 of 6 up to 7 of 7 at 13 groups.

## Hosted models and classifiers

The same set with hosted models through their vendors' SDKs, each at its lowest reasoning setting: Claude Opus, Sonnet and Haiku 5.5 at effort low, GPT-6 Astra and GPT-6.1 Sol at reasoning effort low, GPT-6.1 Terra and GPT-6 Luna at none, Kimi K3.1 Pro at low, Gemini 4 Argon and 3.8 Flash at thinking level low. The last two columns are classifiers, which take the group names with first description lines, the skills not already named by a group, and none as the choices, and return a pick with probabilities and no generated text, so they run in groups mode only: the OpenAI Decisions API on GPT-6 Luna, and TypeSafe's Jev through its System One endpoint (`jev-latest`, resolved to 1.14.0). Astra was not run on the schema control. The OpenAI account ran out of credits partway through the schema control. Terra's and Luna's rows in that file are from a re-run after credits were added. Raw answers are in `results/select/2026-11-08-select2-*-hosted.jsonl`, `*-gemini.jsonl`, `*-kimi.jsonl` and `*-jev.jsonl`.

| What the model read | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | GPT-6 Astra | GPT-6.1 Sol | GPT-6.1 Terra | GPT-6 Luna | Gemini 4 Argon | Gemini 3.8 Flash | Kimi K3.1 Pro | Decisions API (Luna) | Jev 1.14 |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| 13 groups and 5 skills | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 19/20 | 19/20 | 20/20 |
| 139 groups and 5 skills | 20/20 | 19/20 | 19/20 | 20/20 | 20/20 | 19/20 | 18/20 | 19/20 | 18/20 | 18/20 | 20/20 | 16/20 |
| 238 tool names and 5 skills, flat | 20/20 | 20/20 | 18/20 | 20/20 | 20/20 | 18/20 | 20/20 | 20/20 | 20/20 | 20/20 | | |
| 238 tools with schemas and 5 skills, flat | 19/20 | 20/20 | 17/20 | not run | 18/20 | 19/20 | 20/20 | 20/20 | 19/20 | 18/20 | | |
| 3,036 tool names and 5 skills, flat | 20/20 | 20/20 | 17/20 | 19/20 | 18/20 | 17/20 | 20/20 | 20/20 | 20/20 | 20/20 | | |

- Every hosted chat model scores 17 to 20 of 20 in every mode at both sizes, and no model moves by three or more between modes at the same catalog size. In the groups modes the models read 633 or 3,873 tokens before the task, against 6,911 or 81,605 in flat. With one run of 20 tasks per cell, a 95% interval on 19 of 20 spans 15 to 20, so a gap of one or two tasks is noise.
- The misses at 139 groups repeat across models: `iam-api` for rotating an account token (Sonnet, Haiku, Terra and Argon; IAM has no token tools), `durable-objects` for retried background jobs (Luna and Kimi), `workers-best-practices` for the nightly schedule (Kimi and Flash), `hyperdrive-api` for relational tables (Luna), `pipelines-api` for the dead-letter destination (Flash). The flat misses are list-first picks (`turnstile_widgets_list` before rotating the secret, `r2_buckets_list` before a lifecycle rule, from Terra), `workers-best-practices` for a queue, deploy or schedule task (Astra, Sol, Terra, Haiku) and `demo_info` (Haiku, 3).
- What the skill index changed for the hosted models, by three or more tasks in the flat modes and by more than one in groups mode: Haiku went from 7 to 18 at 238 names and from 1 to 17 at 3,036. At 238 names Opus, Sonnet and Luna each went from 17 to 20, and Luna went from 17 to 20 on the schema control. At 3,036 names Opus and Sonnet went from 16 to 20, Luna from 15 to 20, Flash from 17 to 20. Jev went from 13 to 16 at 139 groups and 18 to 20 at 13, and Gemini 3.8 Flash went from 20 to 18 at 139. Every other hosted groups cell moved by at most one. In the first run Haiku answered `demo_info`, the first tool listed, on most flat tasks. With the skill index it answered a skill on 7 and 10 of 20 and `demo_info` on 2 and 1. The first run's collapse came from a prompt with no non-tool answer for the knowledge tasks, not from the model. On the repeated schema control Haiku scored 17, against 4 before.
- The classifiers: the Decisions API scored 19 and 20 of 20 at about 600 and 4,000 input tokens per call and no output tokens. Jev scored 20 at 13 groups and 16 at 139, where three of its four misses follow surface words: `pipelines-api` for "the orders pipeline", `sql-api` for SQL joins, `workflows-api` for a nightly schedule. The fourth is none for the stored-data task. Enumerated choices rule out the key confusion the small chat models show.
- The 158k-token schema list with the skill index: Opus 19, Sonnet 20, Haiku 17, Sol 18, Terra 19, Luna 20, Argon 20, Flash 19, Kimi 18, each within two of its names-only score. Every miss on it is a skill answer for a tool task (`workers-best-practices` or `wrangler` for a queue, deploy or containers task) or a list-first pick. Anthropic, Kimi and Argon reported cache reads throughout (2.9M to 5.2M tokens per model on this control). The OpenAI chat completions API reported none even with a `prompt_cache_key`, so the GPT-6 input counts are uncached.
- Where a task accepts either the workflow or the API group, Opus, Sonnet, the four GPT-6 models and the Decisions classifier all split 3 workflow to 4 API group at 13 groups, Haiku 6 to 1, Kimi 4 to 3. At 139 groups the hosted models lean to the workflow, 3 to 3 up to 6 to 0.
- Some of those workflow picks are the skill alone. `opt2` lists `turnstile-spin`, `durable-objects` and `cloudflare-email-service` in both `groups/list` and `skills/list` under one name, and `score()` in `scripts/select.ts` accepts a skill wherever its group is accepted. Skill-only answers in groups mode on tasks that expect an `-api` group, out of 20:

  | Model, catalog | Skill-only picks |
  | :-- | --: |
  | Gemini 3.8 Flash, 139 groups | 4 |
  | DeepSeek V4.1 Flash, 139 groups | 3 |
  | Qwen 3.5 9B, 13 and 139 groups | 3 each |
  | Kimi K3.1 Pro, 139 groups | 2 |
  | DeepSeek V4.1 Flash, 13 groups | 2 |
  | Opus 5.5, 13 groups | 2 |
  | GLM-5.3 Flash and Qwen3.6 35B-A3B, 139 groups | 1 each |
  | Qwen3.6 35B-A3B, 13 groups | 1 |

  A real Option 2 client that follows the skill-only path loads the skill's instructions without the tools the task needs. The cloudflare/skills files name no MCP tools, so the model is not pointed at a missing tool by name. Two ways out: the server omits grouped skills from `skills/list` for clients that negotiated groups, which the SEP allows since a view may vary by negotiated extensions, or the host opens the listing group when it loads a grouped skill.

## Limits

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/select.ts --replay results/select/<file>.jsonl` prints a file's summary without calling a model. Files in [`results/select/`](../results-files.md#resultsselect).

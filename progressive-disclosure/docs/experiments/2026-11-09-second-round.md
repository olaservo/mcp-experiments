---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/script
  - harness/claude-code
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
date: 2026-11-09
status: not-reviewed
published: false
question: Does a groups server rebuilt to the guidance in the working group's draft Groups extension (#19) behave differently? How many tokens do groups use without tool search? Does listing a workflow as both group and skill cost anything?
---

# Second round, 2026-11-09: the rewritten build, a client without tool search, and the duplicate listing

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Rebuild the Cloudflare groups and try the product-name-free tasks again."]
    setup --> test1["Show generated groups, rewritten groups or flat names. Vary duplicate skill listings."] --> measure1["Score the first pick and count skill-only answers."]
    setup --> test2["Run Claude Code with groups or a flat list. Vary when schemas enter the prompt."] --> measure2["Score completion and count tokens, searches and group opens."]
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Tests a server rebuilt against the [Groups draft](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19), including the tokens a client reads. |
| Question | Does a groups server rebuilt to the guidance in the working group's draft Groups extension (#19) behave differently? How many tokens do groups use without tool search? Does listing a workflow as both group and skill cost anything? |
| Compared | Selection, one pick: groups as generated (`opt2`): a two-level tree, 13 top-level groups on the subset, 139 on the full catalog. Rewritten groups (`opt2-rec`): one level with task-vocabulary descriptions, 22 and 271 groups, grouped skills left out of the skill list. The same with all 5 skills listed. Flat: tool names and first description lines. Completion, in headless Claude Code with this repo's plugin, the mod ([conditions](../terms.md#claude-code-conditions)). Rewritten, deferred (`groups-rec`): opened tools load through Claude Code's tool search. Resident (`groups-rec-resident`): tool search off, opened tools in the prompt. As generated (`groups`). Flat with and without tool search (`flat-toolsearch`, `flat-all-schemas`). |
| Catalog | Subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills, on this repo's deployed Workers. Full: all 3,036 tools from 136 products, served locally for selection. Completion tool calls are never sent to Cloudflare. |
| Tasks and samples | The 20 v2 tasks, which omit the product name, 1 sample or session each. 300 sessions, no errors. |
| Models | Selection: 6 open, 10 hosted, 2 classifiers ([models](../terms.md#selection-trial)), DeepSeek re-run on 2026-11-12. Completion: Sonnet, Haiku and Opus 5.5. |
| Harness | Selection: this repo's `scripts/select.ts`, one API request per pick. Completion: headless Claude Code with this repo's mod, Claude Code version not recorded in the results. |
| Measured | Tokens, correct picks, skill answers, and completion as round one plus cache writes, tool search calls and group opens |
| Versions | Code first committed in `0da7ec4`, results in `f88fd45`, DeepSeek re-run in `76b89bb`. Mod 0.2.0. |
| Plan | `drafts/rerun-plan.md`, committed in `e7d1843` and revised in `b61fc9e` before the completion sessions, edited after the results, and moved out of the repo in `01937da` |
| Check | `npm run trace:score -- --label traces2-public` and `npx tsx scripts/select.ts --replay results/select/2026-11-09-<file>.jsonl`. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/select/`](../results-files.md#resultsselect), [`results/traces/`](../results-files.md#resultstraces), [`results/tokens/`](../results-files.md#resultstokens) |

Results:

- Upfront listing: 1,221 tokens for `opt2-rec` against 674 for `opt2`.
- Full catalog: the rewritten build took Qwen 3.5 9B from 10 to 17 and Qwen3.6 35B-A3B from 15 to 20. Every hosted model scored 19 or 20 of 20 on it.
- Subset: skill answers on tasks that accept a group fell to 0 with the grouped skills left out, against 8 with every skill listed.
- Completion: 0.95 group opens per session on `groups-rec` against 1.85 to 1.90 on `opt2`. Without tool search, cache writes were 2.6 to 2.9 times the deferred arm's and input tokens 1.4 to 1.8 times.

Main limits:

- The split rule, size cap and hand-written descriptions are this demo's choices. Some reuse wording from the v2 tasks.
- The prompt prefix differs by arm: about 15k, 18k and 26.6k tokens in the deferred groups, `flat-toolsearch` and resident arms.

## Details

The second round tested three questions. A: does a groups server rebuilt to the guidance in #19 behave differently from the as-generated one, and how do both compare with flat behind host tool search? B: how many tokens do groups use in a client without tool search? C: does listing a grouped workflow in both `groups/list` and `skills/list` cost anything?

## What changed

- `opt2-rec`, a new variant, deployed at `https://pd-groups-opt2-rec.olahungerford.workers.dev/mcp`. It is called the rewritten build below, and the `-rec` in its name stands for the two recommendations it follows. It takes the two SHOULDs from #19: descriptions that carry task vocabulary, and a shallow hierarchy. The one-level split, the size cap and leaving grouped skills out of `skills/list` are this demo's choices. Every group is top level. A product stays one group unless it has more than 25 tools or about 15k tokens of schemas. A larger one is split by its second-level directories, and areas under 4 tools join a `-core` group. On the subset that splits `workers` into 8 groups and `r2` into 3, for 22 groups. On the full catalog it gives 271. The subset's 19 product descriptions were written by hand. The full catalog's 249 others were written by Sonnet 5.5 from each group's tool descriptions (`scripts/describe-groups.ts`) and the ones round one's misses landed on were reviewed by hand. Each workflow group's description says when to open it against the product group ("open `turnstile-api` to list or edit existing widgets"). A client that negotiated groups gets only `workers-best-practices` and `wrangler` in `skills/list`. That listing is served with `cacheScope: "private"`. The descriptions were written after round one's results, and some of the hand-written ones reuse wording from the v2 tasks. `describe-groups.ts` gave the writing model four hand-written descriptions as examples. The held-out task set below tests the rewritten build on tasks written after it, by models that did not see it.
- `opt2` is kept as the as-generated baseline. `demo_info` is gone from every variant. Its text is in the server `instructions`. Every selection prompt's "Top-level tools" line changed with it, so the flat-names and as-generated arms were re-run. The flat-schemas control was not. Its 2026-11-08 file still shows `demo_info`.
- The mod (0.2.0) no longer inlines the SKILL.md when a group opens. `open_group` returns the instructions, the tools and the skill's URI. `read_skill` fetches the entry with `skills/get`, reads the file and refuses it unless its SHA-256 matches the published digest. With `dedupGroupedSkills` (default on), a skill that is also a group is listed once, as the group, and `read_skill` on it opens the group first. Group opens are logged to the file `GROUPS_LOG` names.
- The knowledge rubrics (`state-holder`, `review-alarms`, `fetch-handler`) now require a `read_skill` call. Round-one rows, which have no mod version in the index, keep the old rule, so the committed round-one traces re-score unchanged.

## Tokens

`results/tokens/2026-11-09-deployed.txt`. Upfront is 1,221 tokens for `opt2-rec` against 674 for `opt2` (both now without `demo_info`), since the listing has 22 groups with longer descriptions. Task load for the three workflows: Turnstile 8,781, Durable Objects 2,322, email 11,661 with 33 tools (the bundle now includes the sending subdomains' DNS tools and the routing settings). Per group, from `groups/get`:

| Group | Tools | Task-load tokens |
| :-- | --: | --: |
| turnstile-spin | 6 | 2,211 |
| durable-objects | 3 | 953 |
| cloudflare-email-service | 33 | 10,168 |
| turnstile-api | 6 | 2,062 |
| durable-objects-api | 3 | 830 |
| email-sending-api | 21 | 6,127 |
| email-routing-api | 20 | 6,082 |
| workers-core | 20 | 11,351 |
| workers-deployments | 4 | 1,282 |
| workers-domains | 4 | 1,010 |
| workers-legacy | 18 | 36,196 |
| workers-previews | 10 | 24,278 |
| workers-routes | 5 | 868 |
| workers-secrets | 5 | 2,230 |
| workers-versions | 6 | 23,759 |
| d1-api | 11 | 3,240 |
| kv-api | 13 | 4,406 |
| r2-buckets | 35 | 13,360 |
| r2-objects | 5 | 2,462 |
| r2-super-slurper | 12 | 3,334 |
| queues-api | 25 | 6,548 |
| containers-api | 14 | 8,137 |

`workers-legacy`, `workers-previews` and `workers-versions` stay large after the split because their individual schemas are large: six `workers-versions` tools are 24k tokens. A one-level split by directory cannot make those smaller. On the full catalog the rewritten `groups/list` is 16,538 tokens in the selection prompt, against 3,856 for the as-generated 139 groups and 81,586 for 3,036 tool names.

## Selection

The 20 v2 tasks, one sample, the skill index in every prompt, as in the 2026-11-08 run. Four arms: as-generated (`opt2`), rewritten (`opt2-rec`), rewritten with every skill listed (`--list-all-skills`, which reads `skills/list` as a client that declares only the Skills extension), and flat names. The rewritten server's split groups are accepted where they hold the task's tools: `r2-buckets` for CORS and lifecycle, `workers-versions`, `workers-deployments` or `workers-legacy` for pushing a build, `workers-core` for the schedule, and on the full catalog `dns-records`, the four `builds-*` groups and `accounts-tokens` or `user-tokens`. Runs that record the served group names (every 2026-11-09 run) accept only names that exist. Raw answers are in `results/select/2026-11-09-select2-*.jsonl`.

Baseten's DeepSeek V4.1 Flash answered 503 or 429 to most calls on 2026-11-09. Its seven cells were run again in full on 2026-11-12, on Baseten, against the same servers and prompts, and every call was answered. The table shows the 2026-11-12 runs (`results/select/2026-11-12-select2-*-deepseek-baseten.jsonl`). The OpenAI account ran out of credits partway through, and the trials it failed were asked again with `--retry` on 2026-11-09.

| What the model read | Tokens before the task | Qwen 3.5 9B | Qwen3 14B | GLM-5.3 Flash | DeepSeek V4.1 Flash | Qwen3.6 35B-A3B | Gemma 4 26B |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| As-generated, 13 groups and 5 skills (subset) | 616 | 17/20 | 16/20 | 19/20 | 19/20 | 19/20 | 19/20 |
| Rewritten, 22 groups and 2 skills (subset) | 1,112 | 19/20 | 20/20 | 20/20 | 20/20 | 18/20 | 20/20 |
| Rewritten, 22 groups and all 5 skills (subset) | 1,190 | 18/20 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 |
| 237 tool names and 5 skills, flat | 6,892 | 15/20 | 19/20 | 19/20 | 20/20 | 19/20 | 20/20 |
| As-generated, 139 groups and 5 skills (full catalog) | 3,856 | 10/20 | 16/20 | 19/20 | 19/20 | 15/20 | 18/20 |
| Rewritten, 271 groups and 2 skills (full catalog) | 16,538 | 17/20 | 18/20 | 19/20 | 19/20 | 20/20 | 20/20 |
| 3,036 tool names and 5 skills, flat | 81,586 | 6/20 | not run (40k context) | 19/20 | 19/20 | 17/20 | 18/20 |

| What the model read | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | GPT-6 Astra | GPT-6.1 Sol | GPT-6.1 Terra | GPT-6 Luna | Gemini 4 Argon | Gemini 3.8 Flash | Kimi K3.1 Pro | Decisions API (Luna) | Jev |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| As-generated, 13 groups (subset) | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 19/20 | 19/20 | 20/20 | 20/20 | 19/20 | 20/20 |
| Rewritten, 22 groups (subset) | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 19/20 |
| Rewritten, all 5 skills (subset) | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 19/20 |
| 237 tool names, flat | 20/20 | 20/20 | 19/20 | 20/20 | 18/20 | 17/20 | 19/20 | 20/20 | 20/20 | 20/20 | | |
| As-generated, 139 groups (full catalog) | 20/20 | 19/20 | 19/20 | 20/20 | 20/20 | 20/20 | 19/20 | 19/20 | 17/20 | 19/20 | 20/20 | 16/20 |
| Rewritten, 271 groups (full catalog) | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 20/20 | 20/20 | over 255 choices | too long |
| 3,036 tool names, flat | 20/20 | 19/20 | 18/20 | 20/20 | 20/20 | 18/20 | 19/20 | 20/20 | 18/20 | 20/20 | | |

- A: at the full catalog, the rewritten build raised the two open models the as-generated one had cost most: Qwen 3.5 9B from 10 to 17 and Qwen3.6 35B-A3B from 15 to 20. Qwen3 14B (16 to 18) and Gemma (18 to 20) moved by two, which is inside the noise. Every hosted model scored 19 or 20 of 20 on it. The listing is larger: 16,538 tokens against 3,856, about a fifth of the 81,586-token name list.
- A: the largest group of misses at 271 groups is one confusion, `pipelines-api` for the dead-letter destination on "the orders pipeline" (3 models). Retried background jobs was missed by two models, and every other miss is a single model. At 139 as-generated groups the misses spread across `iam-api`, `sql-api`, `durable-objects`, `workers-best-practices` and others, as in round one.
- A: on the subset every model scored 18 to 20 of 20 on the rewritten build, against 16 to 20 as-generated. Most of those gaps are inside one or two tasks, so the subset result is that the rewritten build does no harm.
- C: on the subset, listing every skill as well cost no correct picks: each model is within one task of itself between the two rewritten arms. Skill answers on tasks that accept a group fell to 0 across all models with the grouped skills left out, against 3 open-model and 5 hosted-model answers with them listed (Gemini 3.8 Flash 2, Opus, Haiku, Kimi, GLM, DeepSeek, Qwen3.6 one each). All 8 are `skill:durable-objects` on the two Durable Objects tasks, 6 on the alarm review and 2 on the state holder, and all are scored correct. The completion run's rubric for both tasks requires reading that skill. Neither arm sent a task that needs a group to `wrangler` or `workers-best-practices`. On the as-generated server the same count was 18 for the open models and 17 for the hosted models, plus one from Jev, and 17 of those 36 were `wrangler` or `workers-best-practices`. The arm that still lists every skill has 8, so most of the drop came from the rest of the rewritten build, not from leaving grouped skills out of the listing. Counted as in the round-one table, a grouped skill on a task that accepts an `-api` group, the as-generated server's highest count in this round was 5 (Gemini 3.8 Flash, 139 groups), and the rewritten arm with every skill listed had 2 in total. Leaving grouped skills out of the as-generated server was not run.
- The classifiers cannot take the full rewritten listing. The Decisions API caps a choice list at 255 and the listing has 271 groups plus skills and none. Jev rejects the same list as too long.

## Task completion

Five conditions, three models, 20 tasks, 300 sessions on 2026-11-09, no errors. Every arm was re-run the same day. Jobs for different conditions and models ran side by side. Full table with every call: `results/traces/traces2-public/summary.md`.

| Condition | What the model has |
| :-- | :-- |
| `groups-rec` | The mod against `opt2-rec`, scoped tools deferred behind the host's tool search, grouped skills listed once. |
| `groups-rec-resident` | The same with `ENABLE_TOOL_SEARCH=false` and scoped tools registered resident, as a client without tool search would. |
| `groups` | The mod against `opt2`, scoped tools deferred, every skill listed. |
| `flat-toolsearch` | As in round one. |
| `flat-all-schemas` | As in round one. |

| Condition | Model | Done | Median turns, 12 product tasks | p50 wall s | Input tokens | From cache | Cache writes | ToolSearch calls | Group opens per session |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| groups-rec | Haiku 5.5 | 17/20 | 5 | 19.1 | 1.75M | 85% | 270k | 18 | 0.95 |
| groups-rec | Sonnet 5.5 | 20/20 | 5 | 16.6 | 1.59M | 85% | 244k | 18 | 0.95 |
| groups-rec | Opus 5.5 | 20/20 | 5 | 23.7 | 1.54M | 84% | 243k | 16 | 0.95 |
| groups-rec-resident | Haiku 5.5 | 16/20 | 4 | 18.4 | 2.51M | 71% | 729k | 0 | 0.90 |
| groups-rec-resident | Sonnet 5.5 | 20/20 | 4 | 15.2 | 2.68M | 76% | 643k | 0 | 1.05 |
| groups-rec-resident | Opus 5.5 | 20/20 | 4 | 20.9 | 2.81M | 75% | 695k | 0 | 0.95 |
| groups | Haiku 5.5 | 18/20 | 6 | 20.6 | 1.93M | 85% | 290k | 28 | 1.90 |
| groups | Sonnet 5.5 | 20/20 | 5 | 20.7 | 1.53M | 84% | 241k | 18 | 1.90 |
| groups | Opus 5.5 | 20/20 | 6 | 24.2 | 1.68M | 86% | 241k | 19 | 1.85 |
| flat-toolsearch | Haiku 5.5 | 20/20 | 3 | 19.0 | 1.60M | 76% | 392k | 18 | |
| flat-toolsearch | Sonnet 5.5 | 20/20 | 4 | 15.3 | 1.51M | 76% | 362k | 16 | |
| flat-toolsearch | Opus 5.5 | 19/20 | 4 | 21.5 | 1.54M | 76% | 367k | 18 | |
| flat-all-schemas | Haiku 5.5 | 20/20 | 3 | 17.5 | 15.9M | 97% | 474k | 0 | |
| flat-all-schemas | Sonnet 5.5 | 20/20 | 3 | 15.9 | 16.5M | 97% | 471k | 0 | |
| flat-all-schemas | Opus 5.5 | 20/20 | 3 | 21.1 | 17.4M | 97% | 489k | 0 | |

- A: the rewritten build halved the group opens, 0.95 per session against 1.85 to 1.90, and every other measure moved by less than the noise: the same completion, the same median turns on the 12 product tasks except Haiku and Opus at 5 against 6, and p50 wall 0.5 to 4 seconds lower. The second open in round one came from the two-level tree, and the one-level tree removes it.
- A: the host's tool search still finishes in fewer turns, a median of 3 or 4 on the product tasks against 5. The deferred rewritten arm wrote less to cache, 244k against 362k tokens on Sonnet and 243k against 367k on Opus, with input tokens within 15% of each other.
- B: without tool search, sessions took fewer turns and more tokens. Every model took one fewer median turn on the product tasks (4 against 5), made no ToolSearch calls, and ran 0.7 to 2.8 seconds faster at p50. But each resident open rewrites the cached prefix: cache writes were 2.6 to 2.9 times the deferred arm's and input tokens 1.4 to 1.8 times. On Opus the turn after a resident open read a median of nothing from cache and wrote a median 30k tokens. After a deferred open every model read the whole prefix from cache and wrote a median under 1k. Part of the prefix did come from cache on 8 of 18 resident opens on Sonnet, 7 of 18 on Opus and 3 of 15 on Haiku. The likely source is prefixes other sessions in the batch had written, so a single cold session would read less from cache. This is the case the SEP's prompt-caching section describes for clients that keep tool definitions in the cached prefix. Appending tools after the prefix, which it describes for providers that support it, was not tested in this round, and neither was any open model. Both are in the open-model agent run below. In the smoke run one `r2-buckets` open took the prefix from 25.7k to 48.7k tokens as the provider renders it, 23k for a group that measures 13.4k in o200k.
- Opening a group no longer loads its skill, and Sonnet and Opus read the skill anyway in every session that opened a workflow group, 4 to 6 of the 8 workflow tasks per model and arm. They completed all 8 in both rewritten arms and made 8 to 10 `read_skill` calls per model over the 20 tasks. Haiku answered the two Durable Objects knowledge tasks and the fetch-handler question from its own knowledge in one turn in several groups arms, which the rubric now scores as a miss. In round one the same answers counted, because the group open had already put the SKILL.md in context.
- `read_skill` in mod 0.2.0 has one path, `skills/get` and then a digest check, and none of round two's 139 calls returned an error. The redacted traces do not record the `skills/get` requests.
- Haiku's `nightly` miss in the resident arm planned to use `CronCreate`, a host built-in that `trace-run.ts` does not disallow. Its one call was a Bash `date`, which was refused, and it stopped to ask for a timezone.
- In `flat-toolsearch`, every model called ToolSearch at least once on each of the 16 tasks that need a tool, in both rounds. The sessions with no call are the three knowledge tasks, plus Sonnet on `rotate-token`, the no-fit task, which it answered correctly without a tool. On these tasks no miss came from a model failing to search.

Raw sessions are under `results/traces/traces2/` (gitignored). `results/traces/traces2-public/` is the redacted copy, 300 sessions with each session's group-open log, and re-scores identically.

## Limits

- The rewritten server's split rule, size cap and hand-written descriptions are mine. The 249 full-catalog descriptions were written by a model and spot-checked, as a server author with 136 products would do it. Accepted answers for the split groups are this demo's judgment like the rest.
- The headless sessions still load this machine's user-level plugins. Config isolation was not set up. The base prefix differs by arm: about 15k tokens in the groups arms with tool search on, 18k in `flat-toolsearch`, and 26.6k in the resident arm, where turning tool search off also makes the host's built-in tools resident. Part of the resident arm's extra input tokens is that difference. `CronCreate` is a host built-in the runner does not disallow. Haiku searched for it in two `nightly` sessions and named it in a third, and never called it.
- `read_skill` in the mod checks each file's SHA-256 against the published digest. It does not check the file's size or compare the SKILL.md frontmatter with the `skills/get` entry.
- Completion jobs for all conditions and models ran side by side, so their wall times share the same API load. Gaps of one or two tasks in any cell are noise, as before.
- DeepSeek V4.1 Flash on Baseten failed on most calls on 2026-11-09, so its cells come from a full re-run three days after the other models'. The OpenAI trials that failed on credits were asked again later the same day. The classifiers could not run on the 271-group listing.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

Completion: `npm run trace:score -- --label traces2-public`. Selection: `npx tsx scripts/select.ts --replay results/select/2026-11-09-<file>.jsonl`. Neither calls a model. Files in [`results/traces/`](../results-files.md#resultstraces) and [`results/select/`](../results-files.md#resultsselect).

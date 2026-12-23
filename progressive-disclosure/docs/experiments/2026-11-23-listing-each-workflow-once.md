---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/script
  - model/opus-5-5
  - model/gemini-3-8-flash
  - model/kimi-k3-1-pro
  - model/deepseek-v4-1-flash
  - model/qwen3-6-35b-a3b
  - model/glm-5-3-flash
  - model/qwen3-5-9b
date: 2026-11-23
status: not-reviewed
published: false
question: "The server lists three Cloudflare skills twice: as a workflow group of the skill's tools and as a skill of the same name. What changes when a host shows each once, as the group?"
---

# Listing each workflow once, 2026-11-23

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["A model gets one pick for a task from the same set of 20 requests."]
    setup --> every_skill["Three workflows shown twice, as a group and as a skill of the same name"] --> measure["Count correct picks and cases where the model chose only a skill for a tool task."]
    setup --> dedup_grouped_skills["Each of those workflows shown once, as the group"] --> measure
    setup --> test1["Each on the 237-tool subset and the full 3,036-tool catalog"] --> measure
    class every_skill baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | The server lists three Cloudflare skills twice: as a workflow group of the skill's tools and as a skill of the same name. What changes when a host shows each once, as the group? |
| Compared | Every skill listed: the groups and all five skills. Each workflow listed once (`--dedup-grouped-skills`): the three skills that share a group's name are dropped, leaving `workers-best-practices` and `wrangler`. |
| Catalog | Tools from Cloudflare's API MCP server in the [as-generated Groups build](../terms.md#server-variants) (`opt2`): tools grouped by product with generated descriptions, plus the workflow groups, and five Cloudflare skills. The subset is 237 tools from 10 products in 13 top-level groups. The full catalog is 3,036 tools from 136 products in 139. |
| Tasks and samples | The v2 set: 20 tasks that describe the job without naming the product. Each trial shows the listing a client sees before it opens anything and asks for one pick: a group, a skill, a tool or none ([selection trial](../terms.md#selection-trial)). 5 samples each, 100 trials per model, catalog and listing. |
| Models | Opus 5.5, Gemini 3.8 Flash, Kimi K3.1 Pro, DeepSeek V4.1 Flash. Qwen3.6, GLM-5.3 Flash and Qwen 3.5 9B ran on the subset and are left out of the table. |
| Harness | This repo's `scripts/select.ts`, one API request per pick and no agent loop |
| Measured | Correct picks. Skill-only answers: a skill picked for a task whose answer is a group or tool. Where those answers went when the skill was dropped. |
| Versions | Code and first results committed in `c1008b2`. The hosted-model and full-catalog results in `f89cd04`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/select.ts --replay results/select/<file>-s5.jsonl`, no model called. Rerun on 2026-12-07: the card's figures reproduce, except the same-named counts, which came from a one-off script. |
| Raw data | [`results/select/`](../results-files.md#resultsselect) |

Results:

- On the 28 model and task pairs that had a skill answer sharing a group's name, with the workflow listed once, 129 of 140 answers were the group of the same name and 139 were accepted.
- The correct count stayed level or rose in seven of the eight cells. Gemini on the subset went from 100 to 99.
- Skill-only answers fell in all eight cells, from 8 to 39 per 100 trials with every skill listed to 5 to 10 with each workflow listed once. Same-named skill answers fell to 0.

Main limits:

- One server, the as-generated `opt2`, and one task set. The rewritten build (`opt2-rec`), with one level of groups and task-vocabulary descriptions, was not run.
- The same-named skill count was made by a one-off script that is not in the repository.
- Qwen3.6, GLM-5.3 Flash and Qwen 3.5 9B returned an empty answer at the 200-token cap on 94 of 100, 45 of 100 and 38 of 94 trials with every skill listed.

## Details

Option 2 lists a workflow as a group and again as a skill of the same name. This run asks what changes when a host shows it once. `--dedup-grouped-skills` drops from the prompt every skill that shares a group's name, which leaves `workers-best-practices` and `wrangler` in the skill index. The server is the as-generated `opt2`, unchanged. The tasks are the v2 set, five samples each, so 100 trials per cell.

Each cell is the count with every skill listed, then with each workflow listed once. "Skill only" is the script's column: a skill picked for a task whose answer is a group or tool. "Same-named skill" is the part of that column where the skill shares a group's name and the task accepts an API group.

| Catalog | Model | Correct | Skill only | Same-named skill |
| :-- | :-- | :-- | :-- | :-- |
| Subset, 13 groups | Opus 5.5 | 100, 100 | 19, 5 | 9, 0 |
| Subset | Gemini 3.8 Flash | 100, 99 | 12, 6 | 4, 0 |
| Subset | Kimi K3.1 Pro | 99, 100 | 8, 5 | 0, 0 |
| Subset | DeepSeek V4.1 Flash | 95, 99 (one HTTP 429) | 29, 8 | 14, 0 |
| Full, 139 groups | Opus 5.5 | 99, 100 | 24, 5 | 14, 0 |
| Full | Gemini 3.8 Flash | 88, 89 | 39, 8 | 25, 0 |
| Full | Kimi K3.1 Pro | 94, 97 | 18, 8 | 6, 0 |
| Full | DeepSeek V4.1 Flash | 95, 97 | 31, 10 | 16, 0 |

- The last column's second number is zero because those skills are not in the prompt. Twenty-eight pairs of the table's models and tasks had a same-named skill answer. With the workflow listed once, 129 of their 140 answers were the group of the same name and 139 were accepted. The other one is Kimi on the image-resize task on the full catalog, which picked the `durable-objects` group.
- The correct count stayed level or rose in seven of the eight cells. Gemini on the subset lost one: the nightly-schedule task went to `workers-best-practices` once.
- The scoring accepts the same-named skill on these tasks except image-resize, so the correct column does not count it as a miss. On a real client it loads the skill's instructions without the product's tools.
- Qwen3.6, GLM-5.3 Flash and Qwen 3.5 9B were run on the subset and are in the two 2026-11-23 files. They returned an empty answer at the 200-token cap on 94 of 100, 45 of 100 and 38 of 94 trials with every skill listed. The request turns thinking off with `chat_template_kwargs`, and on 2026-11-08 the same models answered in about ten tokens through the same router. Their rows are not in the table.
- Seven Opus answers on the full catalog, all on the token-rotation task, were first stored as unparsed. Each wrote a URL template such as `accounts/{id}/tokens` before its JSON, and the parser read from the first brace. The parser now falls back to the last flat object, and `--retry` parses stored answers again. Six of the seven were correct. Three rows in earlier files failed the first-brace parse the same way and were parsed again with `--reparse` on 2026-11-23. Haiku's flat-names cell in the second round went from 18 to 19, and its as-generated cell on the held-out set from 18 to 19. Sonnet's answer on the full catalog in `2026-11-09-select2-full-groups-hosted` was `iam-api`, still a miss, so its 19 stands.

## Limits

- One server, the as-generated `opt2`, and one task set. The rewritten build was not run.
- The full-catalog arms ran against a local dev server on the full build. Their files record its address.
- DeepSeek's trials that ended in HTTP 429 were asked again with the same seed until none were left on the full catalog. One is left on the subset with each workflow listed once.
- The same-named skill count was made by a one-off script that is not in the repository. The other two columns are printed by `--replay`.
- The files are dated 2026-11-24 where the run crossed midnight UTC.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/select.ts --replay results/select/<file>-s5.jsonl`, no model called. Files in [`results/select/`](../results-files.md#resultsselect).

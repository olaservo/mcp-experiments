---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - harness/script
  - model/haiku-5-5
date: 2026-11-26
status: not-reviewed
published: false
question: How much does the number of tools a search returns change what it finds?
---

# How many tools a search returns, 2026-11-26

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Replay the queries models wrote for multi-step workflows."]
    setup --> limit_5["5 tools per query, the default, on the Haiku and Opus queries"] --> measure["For each required step, did the returned tools include one that could do it?"]
    setup --> limit_10["10 tools per query, on the Haiku and Opus queries"] --> measure
    setup --> limit_20["20 tools per query, on the Haiku queries only"] --> measure
    setup --> run_limits["The limit each search in the earlier runs is inferred to have used"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | How much does the number of tools a search returns change what it finds? |
| Compared | The limit on how many tools the Messages API's BM25 tool search returns per query: 5 (its default), 10 and 20. Against those, the limits the models chose in the earlier runs, inferred from the tools each trial loaded. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, with no groups, each sent with `defer_loading` so only the search loads it. No tool was called. |
| Tasks and samples | Search queries the models wrote in the [workflow-task runs](2026-11-24-workflow-tasks.md), 18 jobs of three or four calls in 54 trials. The 185 distinct queries of Haiku's third run at limit 20 (5 and 10 were sent in the [previous replay](2026-11-26-descriptions-with-tool-name.md)), and the 176 of the Opus run of 2026-11-24 at 5 and 10. 537 requests, no errors. |
| Models | Each request runs Haiku 5.5, which passes the query to the search word for word. The queries were written by Haiku 5.5 and Opus 5.5 in the earlier runs. |
| Harness | This repo's `scripts/search-rewrite.ts`, which calls the Messages API |
| Measured | Of the 210 required steps (steps a job cannot be done without), how many had a fitting tool, one the answer key counts for the step, among the tools returned for the trial's queries |
| Versions | Code and results first committed in `de14a85`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/search-rewrite.ts <workflow search jsonl> --score <rows jsonl>`, no model called. The scored output is the `.txt` files in `results/search/`. Rerun on 2026-12-07: the card's figures reproduce, except the 911 of 911, which no command prints. |
| Raw data | [`results/search/`](../results-files.md#resultssearch) |

Results:

- Haiku's queries reach a fitting tool for 156, 193 and 202 of 210 steps at limits 5, 10 and 20. Opus's reach 192 and 209 at limits 5 and 10.
- A smaller limit returned the first tools of a larger limit's results for the same query in 911 of 911 comparisons.

Main limits:

- The queries are the ones the models wrote at the limits they chose. A model given more tools per search might search less often or write other queries.
- The inferred number of tools per search is an upper bound.

## Details

The same replay, at more limits and on the Opus run's queries. `scripts/search-rewrite.ts` sent the third Haiku run's 185 queries to the served catalog at limit 20, and the 176 distinct queries of the Opus search run of 2026-11-24 (263 searches in 54 trials) at limits 5 and 10. That is 537 requests, with no errors. One request on the traffic-monitoring task's first query at limit 50 returned 50 tools.

A smaller limit returned the first tools of a larger limit's results for the same query, in 911 of 911 comparisons. So the number of tools a search in a run returned is inferred as the longest prefix of the served catalog's results that the trial loaded. That is an upper bound: another search of the same trial can have loaded the next tools.

| Queries | Limit 5 | Limit 10 | Limit 20 | The run's limits, inferred | The run, as recorded |
| :-- | --: | --: | --: | --: | --: |
| Haiku, third run | 156 of 210 | 193 of 210 | 202 of 210 | 192 of 210 | 192 of 210 |
| Opus, 2026-11-24 | 192 of 210 | 209 of 210 | not sent | 209 of 210 | 209 of 210 |

- The cells count required steps with a fitting tool among the tools returned for the trial's queries. The groups arms had a fitting tool loaded for 210 of 210 in both runs.
- At limit 20, eight steps of the Haiku run still had no fitting tool: the old sending subdomain in two trials, the Durable Object namespace in two, and the container app, the object count, the wipe status and the Zaraz workflow mode in one each.
- Opus's searches are inferred to have returned five tools in 117 of 263, ten in 50, and between one and nine in the other 96. So Opus passed limits other than 5 and 10. Some counts below five may be queries that matched fewer tools. The inferred limits rebuild the tools each Opus trial loaded exactly in 53 of 54 trials.
- For Haiku the inferred counts are 5 or 10 in 168 of 215 searches and other values in 47, where another search of the trial loaded the next tools.
- At limit 5, Opus's queries reach a fitting tool for 192 of 210 steps and Haiku's for 156. The difference is in the queries.
- The limit-20 requests used 8.2 million input tokens and the Opus replay 5.4 million.

## Limits

- The queries are the ones the models wrote at the limits they chose. A model given more tools per search might search less often or write other queries.
- The inferred counts are upper bounds, and a query that matches fewer tools than the limit returns fewer.
- Limit 20 was sent for the Haiku run's queries only. Limits above 20 were sent once, at 50.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/search-rewrite.ts results/workflow/2026-11-25-workflow-haiku-search-v3.jsonl --score results/search/2026-11-26-search-rewrite.jsonl results/search/2026-11-26-search-rewrite-10.jsonl results/search/2026-11-26-search-rewrite-20.jsonl` scores the Haiku queries, and `npx tsx scripts/search-rewrite.ts results/workflow/2026-11-24-workflow-opus-search.jsonl --score results/search/2026-11-26-search-replay-opus.jsonl` the Opus ones. Neither calls a model. They print the `.txt` files beside the `.jsonl` in [`results/search/`](../results-files.md#resultssearch).

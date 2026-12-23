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
question: Would starting every tool description with the tool's name in words let the Messages API's tool search return the list tools it missed in the workflow runs?
---

# Descriptions that start with the tool's name, 2026-11-26

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Replay saved workflow queries against the same tool catalog."]
    setup --> as_served["The original tool descriptions"] --> measure["At matched search limits, count required steps for which a suitable tool was returned."]
    setup --> rewritten["Each description starts with the tool name split into words"] --> measure
    setup --> test1["Each at search limits 5 and 10, and at the run's inferred limits"] --> measure
    class as_served baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Would starting every tool description with the tool's name in words let the Messages API's tool search return the list tools it missed in the workflow runs? |
| Compared | The catalog as served against one rewritten so each description starts with the tool's name split into words: `emailSending_subdomains_list` gets "email sending subdomains list. " first. Each at search limits 5 and 10, the number of tools a search returns. 5 is the default when the model passes no `limit`. Also each at the run's limits, the limit each search in the workflow run is inferred to have used. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, searched by the API's BM25 tool search tool. The model was not run on the tasks. |
| Tasks and samples | The 185 distinct queries from the search arm of the third Haiku run on the [workflow tasks](2026-11-24-workflow-tasks.md): 215 searches in 54 trials of 18 jobs. Each query is one request. 740 requests, no errors. |
| Models | Haiku 5.5 passes each query word for word. The queries were written by Haiku 5.5 in the earlier run. |
| Harness | This repo's `scripts/search-rewrite.ts`, which calls the Messages API |
| Measured | Required steps, of 210, with a fitting tool among the tools returned for the trial's queries. A required step is one the job cannot be done without, from the workflow runs' [key](../terms.md#messages-api-runs). |
| Versions | Code and results first committed in `0654de5`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/search-rewrite.ts <workflow search jsonl> --score <rows jsonl>`, no model called. The scored output is the `.txt` files in `results/search/`. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/search/`](../results-files.md#resultssearch) |

Results:

- At limit 5, 156 of 210 steps as served and 168 rewritten. At limit 10, 193 and 197.
- At the run's limits, 192 of 210 on both catalogs. The rewrite gained seven steps and lost seven.
- The groups arm of that run, where the model opens groups from a listing and does not search, had a fitting tool loaded for 210 of 210 steps.

Main limits:

- The queries are the ones Haiku wrote against the served catalog. The workflow tasks were not run on the rewritten catalog.
- One rule on one catalog, with one run's queries and one sample per request.
- The limit each search in the run used is inferred from the tools its trial loaded.

## Details

The [run on how the search splits and ranks](2026-11-26-search-splits-and-ranks.md) suggests some list tools are missed because their descriptions lack the words in their names. This tests one rule a server author could apply to every tool: start the description with the tool's name split into words at underscores and capitals. `emailSending_subdomains_list` gets "email sending subdomains list. " before its description.

`scripts/search-rewrite.ts` sends the 185 distinct queries of the third Haiku run's search arm, 215 searches in 54 trials, to the API's search again. Each query is one request on Haiku 5.5, with the catalog as served and rewritten, at `limit` 5 and 10. That is 740 requests, with no errors. Haiku passed every query word for word, and sent one query twice in its request. The limit-5 rows were sent with no limit and each search returned five tools. The limit-10 rows asked for 10 and each returned ten. A required step counts when a tool that fits it is among the tools returned for its trial's queries. The model was not run on the tasks, so each trial keeps the queries it wrote against the served catalog.

The search returns five tools unless the model passes `limit`. In one request on the traffic-monitoring task, Haiku passed `limit: 10` on both its searches and got ten tools back from each. The workflow runner recorded the query and not the limit. A search in the run is taken to have used limit 10 when all ten tools the served catalog returns at 10 are among the tools its trial loaded. That holds for 118 of the 215 searches. With those limits the served rows give exactly the tools each trial loaded, in 54 of 54 trials. The scorer now infers each search's count as in the next section, which gives the same counts in the table below.

| Tools returned by | Required steps with a fitting tool returned |
| :-- | --: |
| The run, as recorded | 192 of 210 |
| Served, limit 5 | 156 of 210 |
| Served, limit 10 | 193 of 210 |
| Rewritten, limit 5 | 168 of 210 |
| Rewritten, limit 10 | 197 of 210 |
| Served, the run's limits | 192 of 210 |
| Rewritten, the run's limits | 192 of 210 |

- At the run's limits the rewrite gained seven steps and lost seven. It gained the old sending subdomain in two trials and its DNS records in a third, the alert policy in one, and the container app, the namespace and the object count in one container trial. It lost four zone lookups, attaching the domain to a script, replacing a DNS record and adding a binding. Why each was lost was not traced.
- Eleven of the 18 steps with no fitting tool in the run still had none under the rewrite. In one trial of the cache task the queries never mention Cache Reserve, the product of the three steps that trial missed.
- The groups arm of that run had a fitting tool loaded for 210 of 210 steps. On this catalog and these queries, the rewrite does not narrow that gap.
- A one-request check sent before the run, which showed the `limit`, is not kept. The limit-10 batch on the rewritten catalog was sent twice, because its first rows were overwritten. The kept rows hold 10.5 million input tokens.

## Limits

- The queries are the ones Haiku wrote against the served catalog. A model reading the rewritten catalog's results would write other queries, and might search more or less often. The workflow tasks were not run on the rewritten catalog.
- One rule on one catalog, with one run's queries and one sample per request. Prose written by hand, or a rule applied to list tools only, was not tested.
- The limit each search in the run used is inferred from the tools its trial loaded.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/search-rewrite.ts results/workflow/2026-11-25-workflow-haiku-search-v3.jsonl --score results/search/2026-11-26-search-rewrite.jsonl results/search/2026-11-26-search-rewrite-10.jsonl results/search/2026-11-26-search-rewrite-20.jsonl` scores the kept rows without calling a model, and prints `results/search/2026-11-26-search-rewrite.txt`. Files in [`results/search/`](../results-files.md#resultssearch).

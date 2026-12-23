---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - harness/script
  - model/haiku-5-5
  - model/opus-5-5
date: 2026-11-23
status: not-reviewed
published: false
question: Does a vendor's tool search find the tool on the full Cloudflare catalog with no groups? How much do the queries rest on product names in the tool text?
---

# Tool search on the held-out tasks, 2026-11-23

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Use 20 held-out requests with a flat catalog of 3,036 deferred tools."]
    setup --> test1["Let the model search, then stop at its first catalog tool call."] --> measure1["Did search return a suitable tool, and did the model call one?"]
    setup --> test2["Replay the saved queries against original and renamed catalog text in a local search."] --> measure2["Does a suitable tool appear in the first five or ten results?"]
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Does a vendor's tool search find the tool on the full Cloudflare catalog with no groups? How much do the queries rest on product names in the tool text? |
| Compared | One arm: every tool sent to the Messages API with `defer_loading`, so its schema stays out of the prompt, and the API's BM25 tool search tool finds and loads tools. The model sees nothing about the tools first. No groups arm. Then the run's 215 queries replayed with no model on a local BM25 over the catalog as served and under three renamings: `prefix` replaces each tool name's product prefix with an invented word, `label` also replaces the product's label in the description and argument text and removes "Cloudflare", and `brand` replaces "Cloudflare" and 28 coined product names such as R2 and Workers. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, each listed on its own with no groups (`flat`). Nothing is executed. |
| Tasks and samples | The v3 set: 20 held-out tasks written by two models the trials do not test. 3 samples each, 120 trials. A trial ends at the model's first call to a catalog tool. |
| Models | Haiku 5.5 and Opus 5.5 at effort low. None for the replay. |
| Harness | This repo's `scripts/search-run.ts`, which calls the Messages API |
| Measured | Search returned a tool for the task, tool called, input tokens. Replay: a tool for the task in the top 5 and top 10. |
| Versions | Run code and results first committed in `3c68e6d`, the replay in `9de4e19`, the `brand` renaming in `37fe29c`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/search-run.ts --replay results/search/2026-11-24-search-v3-full.jsonl` and `npx tsx scripts/search-replay.ts results/search/2026-11-24-search-v3-full.jsonl`, no model called. Rerun on 2026-12-07: the card's figures reproduce, except the 47 of 48, which needs `search-overlap.ts`. |
| Raw data | [`results/search/`](../results-files.md#resultssearch) |

Results:

- The search returned a tool for the task in 57 of 60 Haiku trials and 60 of 60 Opus trials. Haiku called one in 53 and Opus in 57.
- On the eight tasks where a local BM25, with the task text as the query, puts the best match below rank 50, the API's search returned a needed tool in 47 of 48 trials.
- In the replay, a tool for the task was in the top 10 for 113 of 120 trials as served, 112 under `prefix`, 96 under `label` and 109 under `brand`.

Main limits:

- Two models from one vendor, on that vendor's search. No groups arm was run on these tasks on the Messages API.
- The replay uses queries written for the catalog as served. Its BM25 gives the API's verdict in 110 of 120 trials.

## Details

A first run of the flat catalog behind a vendor's tool search, on the Messages API. `scripts/search-run.ts` sends all 3,036 tools with `defer_loading` beside the BM25 tool search tool and gives the model one held-out task. The system prompt gives an account ID and a zone ID, both invented, and tells the model not to ask for identifiers. A trial ends at the model's first call to a catalog tool, or when it stops without one. Nothing is executed. Haiku 5.5 and Opus 5.5 at effort low, three samples per task, 120 trials, no errors.

| Model | Search returned a tool for the task | Called one | Called another tool | Called nothing | Median input tokens |
| :-- | --: | --: | --: | --: | --: |
| Haiku 5.5 | 57 of 60 | 53 | 4 | 3 | 16,933 |
| Opus 5.5 | 60 of 60 | 57 | 3 | 0 | 8,478 |

- Six of the seven calls to another tool are `d1_get` before `d1_query` on the task that names a database, a lookup first. The seventh is Haiku's `connectors_list` on the appliance task.
- Haiku called nothing three times and said no tool existed: twice on the edge IP ranges task and once on the LLM proxy task. On the IP ranges task its first sample did get `ips_list` back, with queries close to those of the two that did not, and Opus's queries returned it every time.
- `scripts/search-overlap.ts` ranks the catalog against each task with a local BM25 and the task text as the query, with no model. Nine of the 20 tasks have a needed tool in the top 10, and eight have their best match below rank 50. On those eight the API's search returned a needed tool in 47 of 48 trials. The models wrote queries with product words the task does not use: "web3" for the IPFS gateway, "tunnel" and "cloudflared" for the private connection, "page rules" for the URL overrides, "spectrum application" for the game server.
- A trial made 1.8 searches on average and at most 5.
- On the same tasks in the selection trial of 2026-11-10, one sample each, Haiku and Opus picked an accepted group on 19 of 20 on the as-generated build and 20 of 20 on the rewritten one.

## The same queries on a renamed catalog, no model

`scripts/search-replay.ts` replays the run's 215 queries against a local BM25 over the 3,036 tools, as served and with product names replaced. A tool's text is its name, description, argument names and argument descriptions. `prefix` replaces the product prefix of each tool name with an invented word. `label` also replaces the product's label with that word in the tool's description and argument text, drops the API path line and URLs, and removes "Cloudflare". `brand` replaces the vendor and the 28 coined product names listed in `scripts/rename.ts` (R2, Spectrum, Workers, Zero Trust) wherever they appear, and keeps names that describe the product (Email Routing, Queues, AI Gateway). A trial counts when any of its queries brings back a tool that does the task.

| Catalog | In the top 5 | In the top 10 | Same verdict as the API, top 10 | API-returned tools also in the top 10 |
| :-- | --: | --: | --: | --: |
| As served | 101 of 120 | 113 | 110 | 711 of 1,092 |
| Prefix | 101 | 112 | 109 | 707 |
| Label | 81 | 96 | 97 | 622 |
| Brand | 98 | 109 | 108 | 663 |

- 167 of the 215 queries hold the product label of a tool that does the task.
- Replacing the prefix alone changes one trial in the top 10, on the origin protocols task.
- Under `label`, 12 of the 20 tasks have the same count in the top 10 as on the catalog as served. Seven lose trials: the Google Tag Gateway task from 6 to 0, the edge IP ranges task from 6 to 1, the container task from 6 to 3, the account task from 2 to 0, the game server task from 6 to 4, and the URL overrides and origin protocols tasks from 6 to 5. The IPFS gateway task goes from 3 to 6.
- The `label` rule takes every prefix as a product name. `ips` replaces "IP" and `accounts` replaces "account", so `ips_list` reads "Get mulosktan used on the /JD Cloud network" and `accounts_update` reads "Update an existing vekpelzor".
- Under `brand`, 18 of the 20 tasks have the same count as on the catalog as served. The game server task goes from 6 to 4 and the edge IP ranges task from 6 to 4.


## Probe before the run, 2026-11-23

`scripts/agent-probe-toolsearch.ts` lists every tool on a flat server and sends them all to the Messages API with `defer_loading`, beside the BM25 tool search tool. It was run on Haiku 5.5 against the full catalog, three runs of two requests.

- The API accepted 3,036 deferred tools in a 5.5 MiB request. Six requests took 7.4 to 9.1 seconds and billed 6.4k to 18.3k input tokens each, with no HTTP 400 or 429.
- The task was to remove every `session:` key from the key-value store. Every request searched for key-value terms, and the search returned `kv_` tools in the two requests whose results were printed.
- The model called no tool. In the two requests whose text was printed, it asked for the account and namespace IDs.
- The requests set no cache breakpoint, so the probe says nothing about caching.

## Limits

- Two models from one vendor, on that vendor's search. No open model and no other vendor's search was run.
- The catalog is Cloudflare's, and the models put its product names into their queries. The run does not show how search does on a catalog whose names a model has not seen.
- The groups numbers beside it are a different measure: one sample, and a pick of a group with no call. No groups arm was run on these tasks on the Messages API.
- A lookup first counts as a call to another tool here. The first-call rule in `scripts/v3-rescore.ts` is not applied.
- The local ranking is a proxy. It indexes names and descriptions, and the API's search also indexes argument names and descriptions.
- The file is dated 2026-11-24, the UTC date.
- The replay uses queries the models wrote for the catalog as served. A model given a renamed catalog would write other queries, so the replay does not measure search on one.
- The replay's BM25 is not the API's. On the catalog as served it gives the API's verdict in 110 of 120 trials and holds 711 of the 1,092 tools the API returned. The API returned 5 or 10 tools per query and the run did not record which was asked for.
- `label` renames a product's label only in that product's own tools. Another product's tool that mentions it keeps the name.
- `brand` matches prose by its capital letter and leaves argument names alone. "the worker" in lower case and arguments such as `r2` keep the name.
- `brand` also renames ordinary uses that start with a capital, such as "Pages use descending revision IDs" and "Robots Access Control License". A reviewer counted 39 tools outside Zero Trust.
- No run on the API used a renamed catalog. The replay moved two of the 20 tasks, and 27 of the 136 name prefixes are on the list, so that run was not made.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/search-run.ts --replay results/search/2026-11-24-search-v3-full.jsonl` scores the run. `npx tsx scripts/search-replay.ts results/search/2026-11-24-search-v3-full.jsonl` replays its queries on a local BM25. Neither calls a model. The second fetches the catalog from the deployed Worker. Files in [`results/search/`](../results-files.md#resultssearch).

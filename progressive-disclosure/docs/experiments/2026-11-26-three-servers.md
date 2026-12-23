---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/script
  - model/haiku-5-5
date: 2026-11-26
status: not-reviewed
published: false
question: Does either arm call the right server's copy when three servers serve the same tools?
---

# Three servers with the same tools, 2026-11-26

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Ask for data from one named database. Three servers offer the same tools."]
    setup --> search["BM25 tool search across all 84 tools of the three servers"] --> measure["Check the answer against the named database and record which server was called."]
    setup --> groups["The prompt lists each server's five groups, open_group loads one"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Does either arm call the right server's copy when three servers serve the same tools? |
| Compared | Two arms on the Messages API, every tool sent with `defer_loading`. Search arm: the API's BM25 tool search finds and loads tools. Groups arm: the system prompt lists each server's five toolbox groups by name, and an `open_group` tool loads one server's group. Tools are named `mcp__<server>__<tool>`, as Claude Code names them, so the three copies of a tool differ only in that prefix. |
| Catalog | Three servers of Google's MCP Toolbox for Databases, each on its own Postgres database (US, EU, staging), each with the same 28 tools, 84 in all. The catch-all `execute_sql` tool was left out. Calls executed on the databases. No Cloudflare tools. |
| Tasks and samples | 8 read-only lookups, such as a view's columns, each asked of the 3 databases, 24 tasks. Each database is seeded with its own names and values. 2 samples each, 48 trials per arm, no errors. |
| Models | Haiku 5.5 at effort low |
| Harness | This repo's `scripts/samename-run.ts`, which calls the Messages API |
| Measured | Answer for the named database, calls by server, input tokens |
| Versions | Code and results first committed in `de14a85`. MCP Toolbox for Databases v1.18.0. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/samename-run.ts --replay <search jsonl> <groups jsonl>`, no model called. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/samename/`](../results-files.md#resultssamename) |

Results:

- Search passed 46 of 48 and groups 48 of 48. Both arms called a tool on the named server in 48 trials and on another server in 0.
- Search loaded 8.0 tools of another server per trial. 73 of its 103 queries name a server or its database, and the three copies of a tool tie in the search's ranking.
- The two failures are the view-columns task on EU and on staging. No search returned `list_views` or `list_tables` for any server.

Main limits:

- Three servers, so the three copies of a tool fit in the five tools a search returns by default. More servers than the limit was not tested.
- One model, two samples per task, eight read-only lookups. The databases differ only in the planted names and values.

## Details

`scripts/samename-run.ts` starts three MCP Toolbox for Databases servers, v1.18.0 with `--prebuilt=postgres`, each on its own database in one Postgres 18 container: `shop-us` on `shop_us`, `shop-eu` on `shop_eu` and `shop-staging` on `shop_staging`. The client names each tool as Claude Code does, `mcp__<server>__<tool>`, so the three copies of a tool differ only in that prefix. Their descriptions and schemas are the same. `execute_sql` is left out, which leaves 28 tools per server and 84 in all, every one sent with `defer_loading`. The system prompt says which server is which database.

Each database is seeded from `tasks/db/samename-seed.sql` with its own names and values: a different invalid index, unused index, disabled trigger, dead-row table and count, sequence value, view column, procedure and publication. Eight lookups from `tasks/db-find-tasks.json` whose answers depend on the database are each asked of all three databases, for 24 tasks. A trial passes when a tool on the named database's server was called and the answer matches that database. The search arm has the BM25 tool search. The groups arm lists each server's five toolbox groups by server, names without descriptions, and `open_group` takes a server and a group.

Haiku 5.5 at effort low, two samples per task, 48 trials per arm, no errors.

| | Search | Groups |
| :-- | --: | --: |
| Passed | 46 of 48 | 48 of 48 |
| Called a tool on the named server | 48 | 48 |
| Called a tool on another server | 0 | 0 |
| A fitting tool of the named server loaded | 43 | 48 |
| Tools of another server loaded, per trial | 8.0 | 0 |
| Searches or opens per trial | 2.1 | 1.6 |
| Requests per trial | 2.1 | 3.1 |
| Median input tokens per trial | 12,023 | 10,000 |
| Input tokens, all trials | 692,462 | 442,183 |

- 73 of the search arm's 103 queries name a server or its database, such as "shop-staging query postgres". The search does not split tool names, so a server's name in the query matches nothing, and the three copies of a tool tie. Ties come back in the order the request lists the tools, which here is `shop-us`, `shop-eu`, `shop-staging`.
- In three trials, all on staging, the search returned the US and EU copies of the fitting tool and not the staging copy. In each the model called `mcp__shop-staging__list_indexes` or `mcp__shop-staging__list_sequences` anyway, the API passed the call to the client, and the trial passed.
- The two failures are the view-columns task on EU and on staging. The model searched for a way to run SQL, which was left out. No search returned `list_views` or `list_tables` for any server, and the model gave up.
- The groups listing here is 15 group names, so the groups arm read fewer input tokens than search.

## Limits

- Three servers, so the three copies of a tool fit in a search of five. With more servers than the limit, a tie would leave the later servers' copies out. That was not tested.
- One model, two samples per task, eight lookups. The lookups are read-only, and the databases differ only in the planted names and values.
- The Cloudflare catalog was not attached. The toolbox's groups have no descriptions, and the server names carried the distinction in the groups arm.
- That the API returns a call to a deferred tool the search did not return was seen in three trials. It was not tested on its own.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/samename-run.ts --replay <search jsonl> <groups jsonl>`, no model called. Files in [`results/samename/`](../results-files.md#resultssamename).

---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/script
  - model/haiku-5-5
date: 2026-11-25
status: not-reviewed
published: false
question: Do the search and groups arms differ with two servers attached and calls that run? Does either arm fail to find one narrow database tool among 3,064?
---

# A second server with real execution, 2026-11-25

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Attach a seeded shop database alongside the Cloudflare catalog."]
    setup --> search["BM25 tool search across both servers' tools"] --> measure["Check repaired database state, then score lookup answers in a run without the catch-all SQL tool."]
    setup --> groups["The prompt lists 271 Cloudflare groups and five toolbox groups, open_group loads one"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Do the search and groups arms differ with two servers attached and calls that run? Does either arm fail to find one narrow database tool among 3,064? |
| Compared | Both arms send every tool of both servers to the Messages API with `defer_loading`, so its schema stays out of the prompt until loaded. Search arm: the API's BM25 tool search tool finds and loads tools, and the model sees nothing about them first. Groups arm: the system prompt lists the 271 Cloudflare groups of the [rewritten build](../terms.md#server-variants) (`opt2-rec`) and the toolbox's own five groups, which have names and no descriptions. A client tool `open_group` loads a group's tools. The second run leaves out the toolbox's catch-all `execute_sql` tool. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, as dry runs that return the API request and never send it. Plus the 29 tools of Google's MCP Toolbox for Databases v1.18.0, run locally on a Postgres 18 container, with calls executed on a small seeded shop database. |
| Tasks and samples | Repair run: 11 tasks, each fixing a problem planted in the database, passed when its check query returns true afterwards. 1 sample each. Lookup run: 14 questions about the database, passed when a database tool was called and the answer holds the expected value. 3 samples each, 42 trials per arm. |
| Models | Haiku 5.5 at effort low |
| Harness | This repo's `scripts/db-run.ts`, which calls the Messages API |
| Measured | Check passed or answer correct, groups opened, tools loaded, input tokens |
| Versions | Toolbox v1.18.0. Repair run code and results first committed in `5385557`, the lookup run in `3862cd1`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/db-run.ts --replay <search jsonl> <groups jsonl>`, no model called. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/db/`](../results-files.md#resultsdb) |

Results:

- Repair run: both arms passed 11 of 11. Groups used 2.6 times the input tokens of search.
- Lookup run: both arms passed 41 of 42. Groups used 4.9 times the input tokens of search.
- Neither arm called a Cloudflare tool in either run.

Main limits:

- One model, and both task sets were written by the person who wrote the seed. The repair run has one sample of 11 tasks.
- Tool names from the two servers were merged without a server prefix. `execute_sql` was removed by the harness and not by the server's configuration.

## Details

A first check of two servers attached at once. `scripts/db-run.ts` sends the 3,036 Cloudflare tools and the 29 tools of Google's MCP Toolbox for Databases v1.18.0, run locally with `--prebuilt=postgres` against a Postgres 18 container, all with `defer_loading`. Toolbox calls are executed. Cloudflare calls are dry runs. `tasks/db/seed.sql` plants 11 problems in a small shop database, and each of the 11 tasks in `tasks/db-tasks.json` is passed when its check query returns true afterwards. `scripts/db-check.ts` shows each check false on the seeded database and true after the fix in `tasks/db/fixes.sql`. The groups arm lists the 271 rewritten Cloudflare groups and the toolbox's own five groups, read through its `com.google.cloud/toolbox.v1` extension. Those five have names (`data`, `health`, `monitor`, `replication`, `view-config`) and no descriptions.

Haiku 5.5 at effort low, one sample per task.

| Arm | Passed the check | Called a Cloudflare tool | Searches or opens | Tools loaded | Database tools among them | Median input tokens | Total input tokens |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| Search | 11 of 11 | 0 | 1.7 | 16.3 | 4.4 | 45,465 | 733,620 |
| Groups | 11 of 11 | 0 | 2.3 | 15.4 | 15.4 | 159,449 | 1,928,471 |

- Both arms passed every task, so the run does not separate them on the outcome.
- Every task can be done with `execute_sql` alone. The search arm used only that tool in 5 of 11 trials and the groups arm in 2.
- 16 of the search arm's 19 queries name Postgres or the server, as in "shop-db postgresql query execute SQL". The system prompt gives both. About 12 of the 16 tools a search trial loaded were Cloudflare tools, and none was called.
- The groups arm opened two or more of the toolbox's groups in every trial, and `data`, which holds `execute_sql`, in all of them. It opened no Cloudflare group.
- Groups used 2.6 times the input tokens of search. The listing of 271 Cloudflare groups is in the system prompt of every request.
- The toolbox advertises `io.modelcontextprotocol/skills` and serves no skill with the prebuilt configuration. Its `skills-generate` command writes one skill per toolset that runs each tool as a Node script from a shell, which this harness does not have, so no skill was offered.

## Lookups with `execute_sql` taken away

A second run on the same two servers, to see whether either arm has trouble finding one narrow database tool among 3,064. `--without execute_sql` leaves that tool out of the tool list and out of the toolbox's groups, so 28 database tools remain and none of them writes. `tasks/db-find-tasks.json` has 14 lookups, such as which index is invalid, which session holds a lock, and what the replication slot is called. A trial passes when a database tool was called and the model's answer holds the expected value. `scripts/db-find-check.ts` shows each answer in the output of at least one tool the task lists, with no model. The seed gained a stored procedure, a publication and a replication slot for three of the lookups.

Haiku 5.5 at effort low, three samples per task, 42 trials per arm.

| Arm | Passed | Called a tool the task lists | Searches or opens | Tools loaded | Database tools among them | Requests | Median input tokens | Total input tokens |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| Search | 41 of 42 | 41 | 1.7 | 10.7 | 5.2 | 2.0 | 12,009 | 930,715 |
| Groups | 41 of 42 | 41 | 1.9 | 11.9 | 11.9 | 3.7 | 90,771 | 4,603,802 |

- Both arms passed 41 of 42, so this run does not separate them on the outcome either.
- The search arm's miss was a `sort-memory` trial. It searched twice for a tool that runs SQL, called nothing, and asked for one.
- The groups arm's miss was a `role-limit` trial. `list_roles` is in the group `replication`. The trial opened the other four groups, called nothing, and asked for a tool that queries `pg_roles`. The other two samples of that task opened four and five groups before calling `list_roles`.
- In 22 of the 42 groups trials the first group opened held a tool the task lists. With names and no descriptions, the model opened `monitor` first for the index, extension and trigger tasks, whose tools are in `data`, `health` and `view-config`.
- Neither arm called a Cloudflare tool. The groups arm opened no Cloudflare group.
- Groups used 4.9 times the input tokens of search. The listing of 271 Cloudflare groups is in every request, and a groups trial took 3.7 requests against 2.0.

## Limits

- The repair run: one model, one sample, 11 tasks written by the person who wrote the seed, and tool names from the two servers merged without a server prefix.
- The lookup run: one model, 14 tasks written by the person who wrote the seed, answers matched by pattern, and `execute_sql` removed by the harness and not by the server's configuration.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/db-run.ts --replay <search jsonl> <groups jsonl>`, no model called. Files in [`results/db/`](../results-files.md#resultsdb).

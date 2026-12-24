---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - mode/ptc
date: 2026-12-23
status: planned
published: false
question: When a request is in English and a server's tool names and descriptions are in another language, does a client's tool search still find the tools needed, and does an agent that opens groups?
---

# A tool catalog in another language, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md) · follows [Open requests with tool search and with groups](2026-12-23-open-requests-search-and-groups.md)

## What was tested

```mermaid
flowchart TD
    setup["Someone asks in English for a change in a service whose vendor writes its tool names and descriptions in another language."]
    setup --> search["The client's tool search, which matches words"] --> measure["Is the needed tool in the results or the opened group? Is the change made on the account? Requests and input tokens."]
    setup --> groups["The server's tools in groups, with names and descriptions in the same language as the tools"] --> measure
    class search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs what the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) offers a client that already has tool search. |
| Question | When a request is in English and a server's tool names and descriptions are in another language, does a client's tool search still find the tools needed, and does an agent that opens groups? |
| Compared | `search`: fast-agent's own tool search. `groups`: the draft Groups extension. Each with three catalogs that differ only in the language of names and descriptions: `english`, one widely used language, and one rare language. |
| Catalog | The Cloudflare server of the open requests run, with the same tools and the same real calls. How much of the catalog is translated is not decided. |
| Tasks and samples | The use case is a person who asks in their own language for something in a product documented in another. Part 1 sends fixed queries to the tool search with no model. Part 2 gives an agent tasks from the open requests run. Number of tasks and samples not decided. |
| Models | None in part 1. Part 2 not decided. |
| Harness | fast-agent with the draft Groups client from our fork. Part 2 in the container kit. |
| Measured | Part 1: whether a tool that lists or reads the thing asked for is in the first five results. Part 2: the account's end state, as in the open requests run, tools found, requests and input tokens. |
| Versions | fast-agent `a85045e46`. The rest are fixed before the first run. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The translations are ours. No vendor publishes this server in another language, and a speaker has to check the rare one.
- The model may know the product, so it can guess at a tool from what it knows. Part 1 has no model and is not affected.
- fast-agent's search matches words. A client whose search compares meaning may do better.

## Details

### Why a rare language as well

A widely used language shows whether search can match words across languages while the model can still read the catalog. A rare one shows what happens when the model may not be able to read it either.

A made-up language is left out, because no user has that problem.

### Steps

1. Repeat the search probe of the open requests run on the English catalog, and check that it gives the same result: 14 of 15 queries that name the product, and 3 of 9 that do not.
2. Translate names and descriptions, have them checked, and repeat the probe.
3. Decide on part 2 from the result. It is paid.

### Analysis

1. In part 1, the same queries on each catalog, paired by query.
2. In part 2, the change from `english` to each other language, compared between `search` and `groups`, paired by task.

### Not decided

- The two languages, and who checks them.
- Whether the model may translate its own query before it searches. It can do that in any arm, and each trial records it.

## Limits

- The main limits above.
- One server and one client.

## Check

None yet.

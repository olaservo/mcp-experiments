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
question: What does the Messages API's BM25 tool search index, how does it split words, and how does it break ties?
---

# How the search splits and ranks, 2026-11-26

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Send targeted word and tie-breaking queries to controlled tool catalogs."]
    setup --> api_search["The tools the Messages API's BM25 tool search returned"] --> measure["Compare which tools are returned and in what order as text or catalog order changes."]
    setup --> local_bm25["A BM25 word-match ranking run locally on the same tools"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | What does the Messages API's BM25 tool search index, how does it split words, and how does it break ties? |
| Compared | The tools the API's search returned, against a BM25 word-match ranking run locally on the same tools (a local BM25) |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, sent in served, reversed and shuffled order. Small made-up catalogs that each test one case, such as eight tools with the same text under different names. Every tool sent with `defer_loading`, and none called. |
| Tasks and samples | 44 requests, each with one query, such as a made-up word planted in one tool. One query sent twice. No request failed. |
| Models | Each request runs Haiku 5.5, which passes the query to the search word for word |
| Harness | This repo's `scripts/search-mechanics.ts`, which calls the Messages API |
| Measured | Tools returned, and their order |
| Versions | Code and results first committed in `50bcfb0`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/search-mechanics.ts --dump catalog.json`, then `python scripts/search-fit.py` over the catalog and two files in `results/search/`. Needs `bm25s` and `PyStemmer`. Not rerun: `search-fit.py` needs `bm25s`, which was not installed. |
| Raw data | [`results/search/`](../results-files.md#resultssearch) |

Results:

- A made-up word was found in a description, argument name or description, enum value, `$defs`, `title` or `default`. It was not found as part of a tool's name, or as either half of a hyphenated or underscored word.
- Tools that tie are returned in the order the request lists them, and the first five in that order are kept.
- A local BM25 with k1 1.2 and b 0.75 held 108 of the 160 tools the API returned in its top five, and the same set in 9 of the 32 requests compared.

Main limits:

- One model, one sample per request, on one day. Every request used the default limit of five.
- The made-up catalogs test one case each. Splitting was tested on hyphens, underscores and camel case only.
- The local model was chosen after seeing the API's results, and was not checked on queries held out from that choice.

## Details

`scripts/search-mechanics.ts` sends 44 requests to the Messages API's BM25 tool search on Haiku 5.5, each with one tool list sent with `defer_loading` and one query that Haiku passed word for word. Some use the full catalog in served, reversed and shuffled order, or a single word as the query. Others use small made-up catalogs: a made-up word placed in one part of one tool, eight tools with the same text under different names, and one word repeated in tools of different lengths. `scripts/search-fit.py` compares the results with a local BM25. No request failed. The run used 138,923 input tokens.

Where a word was found. Each made-up word was in one place in one tool, and the query was that word.

| Where the word was | Found |
| :-- | :-- |
| Description, argument name, argument description, nested argument description | yes |
| Enum value, a description inside `$defs`, `title`, `default` | yes |
| Part of the tool's name, between underscores (`place_namepart_frobule`) or in camel case (`place_camelCaseWimbrel`) | no |
| Either half of a hyphenated word in the description (`dorvin-kelp`) | no |
| Either half of an underscored word in the description (`yarrow_plinth`) | no |
| The whole tool name as the query | yes, that tool alone |

- The query "Plimbat" and the query "plimbats" both found the tool whose description says "plimbat". On the full catalog "zone" and "zones" returned the same five tools, as did "subdomain" and "subdomains", and "listing zones" returned what "list zones" did.
- Anthropic's documentation says the search covers tool names, descriptions, argument names and argument descriptions. Enum values, `$defs`, titles and defaults were searched as well.

Ties. The eight tools had the same description and schema, and names from `aa_widget_list` to `zz_widget_list`. The query was "widget inventory".

| Order sent | Returned |
| :-- | :-- |
| aa to zz | aa, bb, cc, dd, ww |
| zz to aa | zz, yy, xx, ww, dd |
| aa, xx, bb, yy, zz, dd, cc, ww | aa, xx, bb, yy, zz |

- Tools that tie are returned in the order the request lists them, and the first five in that order are kept. The order of the names did not matter.
- On the full catalog, "zones list account get zone id name", "list zones" and "list email sending subdomains" returned the same five tools in served, reversed and shuffled order. For the first two, the order within the five changed between catalog orders. A repeat of the first query and the 2026-11-25 probe gave the same list as this run.

Length. "gadget" was sent to eight tools holding it 1 to 16 times, padded with 0 to 200 words that are in neither the query nor the eight filler tools beside them. The API returned the tool with 8 occurrences and 40 padding words (8-in-40), then 16-in-200, 4-in-40, 1-in-0 and 8-in-200, in either catalog order. Under BM25 that order holds for b from about 0.65 to 0.87, depending on how the schema's words are counted in a tool's length, and for k1 from 0.1 to 10. The common defaults, k1 1.2 and b 0.75, give it.

A local BM25 that splits on whitespace, strips punctuation at the ends of a word, lowercases, drops English stop words, stems with Snowball, and reads every property name and string value in the schema, with k1 1.2 and b 0.75, was compared with the 32 requests on the full catalog in served order whose query is not a tool name: 28 distinct queries, from this run and the 2026-11-25 probe.

- Its top five held 108 of the 160 tools the API returned, and the same set in 9 requests.
- The API returned the same five tools for "zones list account get" and for "zones list account get zone id name". The local BM25 gave the API's five for the first. Adding "zone" or "id" alone kept them, and adding "name" changed four of the five. So the local BM25 and the API differ on "name", for a reason not known.
- Under the local BM25, the query words in the tools behind two of the misses on 2026-11-25:

| Tool | Words | Query words held |
| :-- | --: | :-- |
| `emailSending_subdomains_list` | 14 | list 1, email 0, sending 0, subdomain 1 |
| `emailSending_subdomains_delete` | 42 | list 0, email 1, sending 5, subdomain 4 |
| `alerting_policies_list` | 15 | list 1, notification 1, policies 1, alerting 0 |
| `alerting_policies_test` | 83 | list 0, notification 3, policies 2, alerting 5 |

- `emailSending_subdomains_list` says "sending-enabled subdomains", and its other "email" and "sending" are in the path line, `GET /zones/{zone_id}/email/sending/subdomains`. `alerting_policies_list` has "alerting" only in its path line. The hyphenated word is one word in the API, from the test above. The path line is one word in the local BM25, and was not tested. Under the local BM25 these list tools lack query words their siblings repeat in prose. Both take only path IDs, so they have little other text.
- Parts of a made-up tool's name were not found on their own. If that holds on the catalog, the "zones" and "list" in `zones_list` count for nothing, and the tool is found through its description and schema.
- Every request in this run used the search's default limit of five tools. The [next run](2026-11-26-descriptions-with-tool-name.md) shows the model can ask for more.

## Limits

- One model, one sample per request, on one day. The search's results did not vary between repeats where a query was sent more than once, but its behaviour could change without notice.
- The made-up catalogs test one case each. Splitting was tested on hyphens, underscores and camel case only, not on slashes, dots or other punctuation. That a path line is one word comes from the local model, not from a test.
- Stemming is inferred from plurals and "listing" matching. The stemmer, the stop words and how a tool's length is counted are not known.
- Exact ties went to the earlier tool in eight identical tools. On the full catalog, order changed no returned set in three queries. It was not tested on more.
- The local model was chosen after seeing the API's results, and was not checked on queries held out from that choice.
- Every request used the default limit of five.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/search-mechanics.ts --dump catalog.json`, then `python scripts/search-fit.py catalog.json results/search/2026-11-25-search-probe.jsonl results/search/2026-11-26-search-mechanics.jsonl`. Needs Python with `bm25s` and `PyStemmer`. No model called. Files in [`results/search/`](../results-files.md#resultssearch).

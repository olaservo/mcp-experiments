# How many tools a search returns, 2026-11-26

[All experiments](../results.md) · [Terms](../terms.md)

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
- The limit-20 requests used 8.2 million input tokens and the Opus replay 5.4 million. With the [three-server runs](2026-11-26-three-servers.md), they raised the Cost page's 30-day total from $74.97 to $76.38, read as of 9:54 PM UTC, which may not hold the last requests. The promotional credit on the billing page fell from $149.29 to $145.37 over the same requests.

## Limits

- The queries are the ones the models wrote at the limits they chose. A model given more tools per search might search less often or write other queries.
- The inferred counts are upper bounds, and a query that matches fewer tools than the limit returns fewer.
- Limit 20 was sent for the Haiku run's queries only. Limits above 20 were sent once, at 50.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

No offline scorer. The scored output is in the `.txt` files beside the `.jsonl` in [`results/search/`](../results-files.md#resultssearch).

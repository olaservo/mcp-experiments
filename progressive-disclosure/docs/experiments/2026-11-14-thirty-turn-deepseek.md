# More 30-turn sessions on DeepSeek, 2026-11-14

[All experiments](../results.md) · [Terms](../terms.md)

## Card

| | |
| :-- | :-- |
| Question | Does the 2026-11-13 30-turn result, where appending tools cost more than all schemas up front from turn 12 or 13 with padded results, hold with more sessions, and with arm A's tool block already cached? |
| Compared | The client designs of the [open-model runs](../terms.md#open-model-runs). Arm A sends all 237 schemas up front. It ran cold, reading nothing another session cached, and with its tool block cached by a warm-up session. Arm B appends a group's tools to `tools` when it opens. Arm C keeps a fixed tool set and reads schemas as tool-result text. Each with dry-run results (about 100 tokens) and padded results (about 2,000 tokens of filler added). |
| Catalog | The subset: 237 tools from 10 products of Cloudflare's API MCP server, plus five Cloudflare skills. Tool calls are dry runs that return the API request they would send. |
| Tasks and samples | All 30 phases of the five scenarios in one session, a phase being one user turn. 6 sessions per cell: 3 seeds in scenario order and 3 in reverse. Cold arm A with dry-run results stayed at 2. |
| Models | DeepSeek V4.1 Flash only, on Baseten through the Hugging Face router, thinking off |
| Measured | Cost per session with range, turn at which arm B's cumulative cost passes arm A's, phases done |
| Versions | Results first committed in `41e2e76`. |
| Plan | No plan in this repo |
| Check | `npm run agent:score -- results/agent/<file>.jsonl [more files]`. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/agent/`](../results-files.md#resultsagent) |

Results:

- With padded results, arm B passed cold arm A between turns 10 and 13 and cost 1.6 times arm A by turn 30. Against arm A with the block cached it was above by turn 3 in every same-seed pair and cost 2.0 times as much.
- With dry-run results, arm B cost 0.71 times cold arm A at turn 30, and its mean ended at 0.91 times arm A with the block cached.
- Arm C cost 0.38 times arm B with padded results and 0.78 times with dry-run results.
- Phases done: 180 of 180 in arm B with both result sizes. Both padded arm A cells did 179, and padded arm C 177.

Main limits:

- One model. Cold arm A with dry-run results has two sessions, and the GLM cells were not run again.
- Arm A's cost with the block cached depends on DeepSeek's cached price, about 2% of its input price.
- Sixteen sessions ended in an HTTP 429 or 503 and were run again with the same seed.

## Details

The 2026-11-13 chained cells were two sessions each, and every arm A session started cold. Samples 2 and 3 were added to the DeepSeek cells, which makes six sessions per cell: three seeds in each order. Arm A was also run with `--shared` after a warm-up session, so its tool block was in the cache before each session's first request. Cold arm A with dry-run results and the GLM cells were not run again. Mean cost per session in USD, with the range over the sessions:

| Results | Arm A, cold | Arm A, tool block cached | Arm B | Arm C |
| :-- | :-- | :-- | :-- | :-- |
| dry-run size | 0.188 (0.179 to 0.197, two sessions) | 0.146 (0.134 to 0.164) | 0.133 (0.117 to 0.154) | 0.104 (0.075 to 0.144) |
| padded | 0.244 (0.231 to 0.264) | 0.198 (0.182 to 0.218) | 0.394 (0.377 to 0.411) | 0.150 (0.133 to 0.215) |

- With padded results, arm B's cumulative cost passed cold arm A's between turns 10 and 13: at turn 10 in two of the six same-seed pairs, turn 12 in three and turn 13 in one. Arm B cost 1.6 times arm A by turn 30, as on 2026-11-13.
- Where arm B passes arm A depends on arm A's cold start. A cold arm A session's first request cost 0.061 USD for the 203k-token tool block. With the block cached it cost 0.0017 USD. Arm B with padded results was then above arm A by turn 3 in every pair and cost 2.0 times as much by turn 30.
- With dry-run results arm B stayed below cold arm A at every turn and cost 0.71 times as much at turn 30. Against arm A with the block cached, arm B's mean ended at 0.91 times arm A's. In two of the six pairs arm B was above arm A from turn 18 or 19.
- Arm A with the block cached still reads it on every request. At DeepSeek's cached price that is 0.0014 USD per request, 0.11 of the 0.146 USD over a median 77 requests. The cached price is about 2% of DeepSeek's input price, and arm A's cost here depends on it.
- Arm C cost 0.38 times arm B with padded results and 0.78 times with dry-run results. It cost 0.76 and 0.71 times arm A with the block cached.
- Phases done: 180 of 180 in arm B with both result sizes, and in arm C and cached arm A with dry-run results. Both padded arm A cells did 179, and padded arm C 177.
- Sixteen sessions ended in an HTTP 429 or 503 from the provider, eleven while about 14 sessions ran at once and five at three at a time. Each was run again with the same seed. The files keep the errored sessions, and the scorer leaves one out when its re-run completed. No completed session re-read more than half of its previous prompt outside the request after an open. The five sessions run last are in files dated 2026-11-15, the UTC date.

## Limits

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npm run agent:score -- results/agent/<file>.jsonl [more files]`, no model called. Files in [`results/agent/`](../results-files.md#resultsagent).

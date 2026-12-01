# Selection trial, v1 tasks

[All experiments](../results.md) · [Terms](../terms.md)

`scripts/select.ts` shows a model what a client sees before `groups/get`: the top-level tools and `groups/list`, as names and first description lines. It then gives the model a task and asks for one JSON answer: a group to load, a top-level tool to call, or none. The flat control shows every tool's name and first line instead, and asks for a tool. There are 14 tasks: 12 tool tasks across the 10 products and 2 knowledge tasks (review a Durable Object class, explain a Worker's fetch handler). Nothing in the listing fits the fetch-handler question, and its expected answer is none. Each task gets 5 samples, or 2 on the 3,036-tool control. The models are Qwen 3.5 9B and Qwen3 14B through the Hugging Face router on deepinfra (thinking off, temperature 0.2, one seed per sample) and Claude Opus 5.5 through the Anthropic SDK at effort low. Claude reads the catalog from a cached block, so its input-token count excludes the cache read. "Right name" counts an answer whose value is correct under either JSON key. The 9B model often returns a group name as `{"tool": ...}`, which a real client would send to `tools/call`. Run on 2026-11-07. Raw answers are in `results/select/2026-11-07-select-*.jsonl`.

| What the model read | Tokens before the task | Qwen 3.5 9B | Qwen3 14B | Claude Opus 5.5 |
| :-- | --: | --: | --: | --: |
| 13 groups (238-tool subset) | 442 | 45/70, right name 65/70 | 70/70 | 70/70 |
| 139 groups (3,036-tool catalog) | 3,682 | 33/70, right name 65/70 | 65/70 | 70/70 |
| 238 tool names, flat control | 6,720 | 61/70 | 70/70 | 64/70 |
| 3,036 tool names, flat control | 81,414 | 22/28 | not run (40k context) | 25/28 |

- Going from 13 to 139 groups did not change whether the models picked an accepted group. In three cells a Qwen model moved between the workflow group and the API group, both accepted. The 14B model's five misses at 139 groups are all on the no-fit task, where it chose the server's `demo_info` tool instead of none. The 9B model's five name-level misses are on that same task at both sizes. Every other sample picked the right group.
- The flat control agrees with the data point the SEP cites: a model that can read the whole list already selects well, and the 14B model was perfect on 238 names. Groups did not improve selection. They cut what the model reads before the task from 6,720 tokens to 442 at 238 tools and from 81,414 to 3,682 at 3,036 tools. At 3,036 tools the full schemas, 1.38M tokens, cannot be read at all.
- Claude's flat-control misses are on the two knowledge tasks, where it picked `demo_info`. The 9B model answered none on the Durable Object review, on the Turnstile setup task (4 of 5 at 238 names, 2 of 2 at 3,036) and on the queue-consumer task (2 of 2 at 3,036). The v1 set ran before the prompt carried the skill index (see the v2 set), so flat mode had no skill to answer with while groups mode had the `durable-objects` workflow group. Five of Claude's six misses on 238 names are that one task. Read the flat control here as at least as good as groups.
- The 9B model's weak point is the answer format. 20 of 70 answers at 13 groups and 32 of 70 at 139 named the right group under the `tool` key. A host that routes on the key would issue a `tools/call` for a group name. Group and tool names share vocabulary in this catalog (`kv-api`, `kv_bulk_get`), which may contribute.
- Where a task accepted either the skill's workflow group or the product's API group, the Qwen models chose the workflow group on 24 to 29 of 35 answers and Claude chose the API group on 20 of 35. Claude's split followed the task: the setup task went to `turnstile-spin`, rotating a leaked secret went to `turnstile-api`.

## Limits

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/select.ts --replay results/select/<file>.jsonl` prints a file's summary without calling a model. Files in [`results/select/`](../results-files.md#resultsselect).

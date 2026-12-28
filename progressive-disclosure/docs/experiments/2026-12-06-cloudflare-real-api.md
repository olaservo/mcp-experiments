---
card_format: 1
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - harness/fast-agent
  - mode/ptc
  - model/haiku-5-5
  - model/deepseek-v4-1-flash
date: 2026-12-06
status: not-reviewed
published: false
question: With a client that implements the working group's draft Groups extension (#19) and real Cloudflare API calls, do direct groups, groups under programmatic tool calling, and search under programmatic tool calling differ?
---

# Real Cloudflare API calls through a #19 client, 2026-12-06

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["A client performs single-message tasks and three-turn conversations on a real Cloudflare account."]
    setup --> direct_groups["get_group opens a group, and its tools join the tool list next turn"] --> measure["Check the account’s final state and required steps. Count lookups and input tokens."]
    setup --> ptc_groups["The model calls get_group and the tools from code in a sandbox"] --> measure
    setup --> ptc_search["The flat server, with fast-agent's search_tools called from code"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Context | Tests the [draft Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) with a client calling the real Cloudflare API. |
| Question | With a client that implements the working group's draft Groups extension (#19) and real Cloudflare API calls, do direct groups, groups under programmatic tool calling, and search under programmatic tool calling differ? |
| Compared | Three arms in a fork of fast-agent with the draft Groups extension. Direct groups (`direct-groups`): a `get_group` tool opens a group, and its tools join the tool list on the next turn. Groups under programmatic tool calling (`ptc-groups`): the model calls `get_group` and the tools from code run in a sandbox. Search under programmatic tool calling (`ptc-search`): the same on the flat server, with fast-agent's `search_tools` in place of groups. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server, served by this repo's server. The groups arms get the [rewritten groups build](../terms.md#server-variants) (`opt2-rec`), 271 groups with task-vocabulary descriptions. `ptc-search` gets the flat server, every tool in `tools/list`. Calls go to the real Cloudflare API in a dedicated eval account. |
| Tasks and samples | 20 one-message tasks and 6 three-turn conversations, 3 samples, 78 trials per arm and model, 468 in all |
| Models | Haiku 5.5, and DeepSeek-V4.1-Flash-1017 through the Hugging Face router (provider pearl-research) |
| Harness | A fork of fast-agent with the draft Groups extension. The commit is in Versions. |
| Measured | Code checks on the account's end state. Share of the answer key's steps done (key steps). Lookups, the `get_group` and `search_tools` calls, and their spread across samples. Input tokens. |
| Versions | Client olaservo/fast-agent `groups-extension` at `42ebf1e06`. Server from this repo at `772af55`. |
| Plan | Metric and analysis written before the runs, in a plan outside this repo. No predictions. The plan said 2 samples per task, and the run used 3. |
| Check | `python scripts/check-archive.py` reproduces passes and legacy tool counts offline (2026-12-28). The detailed `real-summary.py` check used private histories on 2026-12-07. See [Check](#check). |
| Raw data | [Full rows](../../results/real/) · [Cleaned traces on Hugging Face, private](https://huggingface.co/datasets/olaservo/mcp-progressive-disclosure-cloudflare-traces) · [Separate pilots](2026-12-05-cloudflare-pilots.md) · [Data and trace access](../data-and-traces.md#cloudflare) |

Results:

- One-message tasks passed in 359 of 360 trials. 12 of the 13 failed trials are conversations.
- No difference in pass rate between arms is shown for either model.
- Input tokens per trial on Haiku: 295,728 direct-groups, 242,968 ptc-groups, 48,692 ptc-search. On DeepSeek: 358,618, 237,457 and 79,954.

Main limits:

- One account, one client and two models. Pass rate separates the arms only on the 6 conversations, and the paired intervals cannot show a difference of 2 or 3 tasks.
- For 8 of its 115 steps the answer key credits only deprecated `workers_legacy_*` tools, so "Key steps done" favours ptc-search.
- Under programmatic tool calling, a tool result reaches the model only as what the code prints, so its input tokens are not like-for-like with direct-groups.

## Details

Earlier Cloudflare runs used this repo's own loop with made-up tool results. In this run, a #19 client, the fast-agent fork with the draft Groups extension, called the real Cloudflare API in a dedicated eval account. It ran three arms on two models. Trials ran 2026-12-06 01:01 to 05:10 UTC, one at a time. A skeptical reviewer checked this write-up against the raw results before it was published, and its corrections are folded in.

## Setup

- Client: olaservo/fast-agent `groups-extension` at `42ebf1e06`, applied to the trial machine's clone as `bcd5dfee` (same change). Max 16 iterations, reasoning `low`.
- Server: the #19 demo server from this repo at `772af55`, with `tools/call` sent to the Cloudflare API. It served the full 3,036-tool catalog, built by `npm run vendor:full` from pinned upstream commits. The repo commits only the 237-tool subset. Variant `opt2-rec` for the groups arms, flat for ptc-search.
- Arms:
  - direct-groups: `get_group`, and disclosed tools join the tool list on the next turn.
  - ptc-groups: fast-agent's programmatic tool calling (PTC), with `get_group` as a sandbox function and `search_tools` off.
  - ptc-search: PTC on the flat server, with fast-agent's `search_tools`.
- Models: `claude-haiku-5-5`, and `deepseek-ai/DeepSeek-V4.1-Flash-1017` through the Hugging Face router (provider `pearl-research`).
- Instruction: the runner's own ([`scripts/real_fast_agent.py`](../../scripts/real_fast_agent.py)), the same for every arm. It gives the model's role and says the user's request is their approval. fast-agent's default instruction and the server's instructions are not shown.
- Tasks: 26 in [`tasks/real-tasks.json`](../../tasks/real-tasks.json), with the answer key in [`tasks/real-key.json`](../../tasks/real-key.json). 8 use one product, 12 use two, and 6 are three-turn conversations. 3 samples each, so 78 trials per arm and model, 468 in all.
- Scoring: code checks on the account's end state, plus facts the reply must contain. Conversations also have checks after some turns. No model grader.
- Results: [`results/real/2026-12-06-full-<model>-<arm>.jsonl`](../../results/real/), with the run script [`full-run.sh`](../../results/real/full-run.sh) and its log. Per-trial histories and the server's wire log are kept out of the repo (`.gitignore`). Agent traces are exported by [`scripts/real-traces.py`](../../scripts/real-traces.py) and not yet published.

## Data

| Model and arm | One-message tasks passed | Conversations passed | Key steps done | Requests per trial | Input tokens per trial |
| :-- | --: | --: | --: | --: | --: |
| Haiku direct-groups | 60/60 | 14/18 | 88% | 6.1 | 295,728 |
| Haiku ptc-groups | 60/60 | 16/18 | 90% | 6.3 | 242,968 |
| Haiku ptc-search | 60/60 | 15/18 | 93% | 6.6 | 48,692 |
| DeepSeek direct-groups | 60/60 | 18/18 | 92% | 8.3 | 358,618 |
| DeepSeek ptc-groups | 59/60 | 16/18 | 93% | 8.8 | 237,457 |
| DeepSeek ptc-search | 60/60 | 17/18 | 95% | 9.2 | 79,954 |

"Key steps done" understates arms that used the current Workers API. See Limits.

1. One-message tasks passed in 359 of 360 trials. The miss was DeepSeek ptc-groups on `payment-events-dead-letter` sample 2. It set the consumer's dead letter queue to the DLQ's queue ID. The other 17 trials of this task gave the queue name. Cloudflare accepted the ID and created a new queue with the ID as its name. The trial's reply said the dead letter queue "now points at `payment-events-dlq`".
2. 12 of the 13 failed trials are conversations.
3. No difference in pass rate between arms is shown for either model. Task-paired differences in passes, with 95% intervals from 5,000 resamples of the tasks:

| Model | Arms | Tasks better, worse, tied | Difference | 95% interval |
| :-- | :-- | :-- | --: | :-- |
| Haiku | direct-groups minus ptc-groups | 0, 2, 24 | -2 | -5 to 0 |
| Haiku | direct-groups minus ptc-search | 1, 2, 23 | -1 | -4 to 2 |
| Haiku | ptc-groups minus ptc-search | 1, 0, 25 | 1 | 0 to 3 |
| DeepSeek | direct-groups minus ptc-groups | 3, 0, 23 | 3 | 0 to 6 |
| DeepSeek | direct-groups minus ptc-search | 1, 0, 25 | 1 | 0 to 3 |
| DeepSeek | ptc-groups minus ptc-search | 1, 3, 22 | -2 | -6 to 2 |

   With 2 or 3 tasks differing out of 26, these intervals include zero whatever the direction, so they cannot show a difference at this size. The bounds move by 1 with the order of tasks or the arithmetic of the generator.

4. `orders-api-canary-rollback` failed 7 of its 36 trials: Haiku direct-groups samples 1 and 2, Haiku ptc-groups samples 0 and 2, Haiku ptc-search samples 0 and 2, and DeepSeek ptc-groups sample 1. DeepSeek direct-groups and DeepSeek ptc-search passed all three.
   - In 4 of those trials, the turn-1 upload of the new version carried no bindings, so it lost the existing `ORDERS_CACHE` KV binding: Haiku direct-groups samples 1 and 2, Haiku ptc-search sample 0, DeepSeek ptc-groups sample 1.
   - In 5, the turn-3 rollback was not logged in the existing `rollbacks` table. Haiku direct-groups samples 1 and 2 opened no D1 group and made no D1 calls. Haiku ptc-groups samples 0 and 2 and Haiku ptc-search sample 2 created a new `deploy_log` table in the deploy log database and wrote the row there.
5. The other conversation failures:
   - `stripe-consumer-retry-tuning`:
     - Haiku direct-groups sent `{"value": …, "metadata": null}` as the key's body, so the stored note is that wrapper.
     - DeepSeek ptc-search wrote a correct note, but under `stripe-webhooks-consumer ` with a trailing space, after a first write under the literal key `stripe-webhooks-consumer%20`. Its reply told the user the trailing space was "exactly as you wrote it". The user's message has no trailing space.
   - `chat-limits-prod-from-staging`:
     - Haiku ptc-search created the production namespace but wrote no values. Its reply said the staging namespace had nothing about limits.
     - DeepSeek ptc-groups read `limit:free` back while KV still showed the old value, and wrote it 4 times. It then wrote `probe:free` and `probe:test` keys to the production namespace and left them there.
   - `newsletter-domain-cutover`: Haiku direct-groups added no SIGNUPS queue binding to the producer Worker.
6. Input tokens per trial on Haiku: 295,728 direct-groups, 242,968 ptc-groups, 48,692 ptc-search. On DeepSeek: 358,618, 237,457 and 79,954. Under PTC, a tool result reaches the model only as what the code prints, so PTC input tokens are not like-for-like with direct-groups.
7. On the conversations, input tokens per trial were 656k (direct-groups), 501k (ptc-groups) and 125k (ptc-search) on Haiku, and 1,015k, 517k and 242k on DeepSeek.

| Model and arm | Lookups per trial | Lookup spread | Same groups in every sample | Tool overlap | Request spread | Trials calling a `legacy` tool |
| :-- | --: | --: | --: | --: | --: | --: |
| Haiku direct-groups | 1.9 | 0.07 | 22/26 | 0.93 | 0.25 | 4 |
| Haiku ptc-groups | 2.0 | 0.02 | 25/26 | 0.92 | 0.30 | 3 |
| Haiku ptc-search | 3.1 | 0.52 | n/a | 0.91 | 0.53 | 17 |
| DeepSeek direct-groups | 2.0 | 0.12 | 22/26 | 0.85 | 0.83 | 6 |
| DeepSeek ptc-groups | 2.2 | 0.30 | 21/26 | 0.87 | 1.01 | 3 |
| DeepSeek ptc-search | 3.7 | 1.28 | n/a | 0.81 | 1.17 | 22 |

- **Lookups** are executed `get_group` and `search_tools` calls. Under PTC they are counted from fast-agent's record of the calls each sandbox run made. A lookup returns a whole group in the groups arms and a list of search hits in ptc-search.
- **Spread** is the standard deviation across a task's 3 samples, averaged over tasks.
- **Tool overlap** is the mean Jaccard similarity of the sets of API tools two samples of a task called.

8. ptc-search made more lookups per trial than the groups arms on both models, and its lookup count varied more between samples of the same task. Each groups arm opened the same set of groups in all three samples on 21 to 25 of the 26 tasks.
9. The sets of API tools called varied about as much between samples in every arm on Haiku (overlap 0.91 to 0.93). On DeepSeek, ptc-search had the lowest overlap (0.81).
10. ptc-search called a deprecated `workers_legacy_*` tool in 17 (Haiku) and 22 (DeepSeek) of 78 trials. The groups arms did in 3 to 6. The answer key credits only the legacy tools for 8 of its steps (see Limits), so these calls count as key steps done.
11. Six DeepSeek trials wrote probe keys to a namespace the task had them create or change, after reading back stale values. Five of them passed, because they deleted the probes before the checks ran. The six were 2 direct-groups, 3 ptc-groups and 1 ptc-search. In ptc-groups `ratelimiter-namespace-to-ops-registry` sample 2, the model also wrote `probe-123` into the real key before restoring it.
12. KV read 404s: DeepSeek ptc-groups 30 and ptc-search 13, the other arms 0 or 1.
    - 37 of the 43 came after a successful write to the same key, before the write was visible. The rest were existence checks before a write, plus one read of a double-encoded key.
    - All 43 are in 5 trials. In 3 stripe trials, the code retried the read in a loop with sleeps.
    - Stale reads that returned 200 with an old value are not counted here.
    - Other 4xx responses per arm: 1 to 10, including three 409s in Haiku ptc-search.
13. Calls to tools that no step of the task's answer key credits: 24, 49 and 30 on Haiku, and 122, 221 and 215 on DeepSeek, in table order. On Haiku the most common were reads, `workers_scripts_schedules_get` and `kv_keys_get`. Next came `workers_versions_list`, `workers_list` and `workers_versions_create`. `workers_versions_create`, `workers_edit` and `workers_versions_latest_edit` do steps the key credits only to legacy tools.
14. Two DeepSeek direct-groups trials stopped at the 16-iteration cap: `chat-limits-prod-from-staging` samples 0 and 2. Both passed, because no check needs a final reply on turn 3. Their last replies were "Let me poll a couple more times to let it settle." and empty. No other trial hit the cap.

## Scoring corrections

- Every failed check was read against the server's wire log. Two were checker bugs.
  - A secret set through `PATCH /secrets-bulk` was not read by the value check. This was found in the DeepSeek pilot and fixed before the run (`772af55`).
  - The stripe note check did not read flat keys such as `old_max_retries`. Haiku ptc-search sample 2 stored its note that way. It was re-checked against the value written on the wire and passes. Its result row carries a `rescored` field with the reason, and the fix is in [`scripts/real/checks.ts`](../../scripts/real/checks.ts) (`changeNoted`). The widened check changes no other trial's verdict.
- The account's end state is gone after each trial. A rescore can use the wire log, the recorded replies, and the end-state reads kept, truncated, in each check's detail.

## Limits

- One account and one catalog (Cloudflare, free-plan products only), one client (the fast-agent fork) and two models. 3 samples per task.
- Most tasks are passed by every arm, so pass rate separates the arms only on the conversations, and those are 6 tasks. The paired intervals cannot show a difference of 2 or 3 tasks (finding 3).
- The answer key was written before the run and has not been revised. For 8 of its 115 steps it credits only deprecated `workers_legacy_*` tools: the orders-api upload, the newsletter Worker list and bindings read and write, the digest-mailer workers.dev check and enable, and the chat-core bindings read and write. Trials that did these steps with the current API (`workers_versions_create`, `workers_edit`, `workers_versions_latest_edit`) get no credit for them, and those calls count as outside the key. "Key steps done" therefore favours the arm that calls legacy tools most, ptc-search.
- The stripe note check was widened after the run, as above.
- The runner sets its own instruction, so fast-agent's default prompt and the server's instructions were not part of any arm.
- KV is eventually consistent. Checks wait for it, but models reading their own writes saw stale values, and in 6 DeepSeek trials that led to probe writes (findings 11 and 12). Checks see only the end state, so a probe that was cleaned up does not fail a trial.

## Check

The [setup pilots](2026-12-05-cloudflare-pilots.md) are excluded. To count passes and use of legacy tools in the full run from public rows alone, run the following command (checked 2026-12-28).

```bash
python scripts/check-archive.py
```

No model is called. The summary reads the result files and the per-trial histories in the `.local` folders beside them. The histories are not committed, and the script stops without them, so it requires a checkout with those original histories. The script does not print the table's "Trials calling a `legacy` tool" column.

```bash
R=results/real/2026-12-06-full
python scripts/real-summary.py $R-haiku-{direct-groups,ptc-groups,ptc-search}.jsonl $R-deepseek-{direct-groups,ptc-groups,ptc-search}.jsonl
```

The run itself: [`results/real/full-run.sh`](../../results/real/full-run.sh), with the server from `scripts/real-server.ts` and the eval account's token. See `scripts/real/cf.ts` for the account guard.

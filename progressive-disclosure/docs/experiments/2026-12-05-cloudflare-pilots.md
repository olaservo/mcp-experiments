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
date: 2026-12-05
status: not-reviewed
published: false
question: Could fast-agent use the real Cloudflare API through Groups and programmatic tool calling before the full comparison?
---

# Cloudflare API pilots, 2026-12-05

[All experiments](../results.md) · [Terms](../terms.md) · [Full comparison](2026-12-06-cloudflare-real-api.md)

## What was tested

```mermaid
flowchart TD
    setup["An operator asks an agent to change account settings and verify the result."]
    setup --> direct_groups["Call tools directly after opening a group."] --> measure["Check the resulting account state and record requests and input tokens."]
    setup --> ptc_groups["Open a group from code and use the tools in a later cell."] --> measure
    setup --> ptc_search["Search for individual tools from code."] --> measure
    setup --> ptc_all["Expose every function stub to the code environment."] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | Could fast-agent use the real Cloudflare API through Groups and programmatic tool calling before the full comparison? |
| Compared | `direct-groups`, `ptc-groups`, `ptc-search` and one `ptc-all` attempt. PTC means programmatic tool calling. |
| Catalog | Cloudflare API tools on an evaluation account |
| Tasks and samples | Changes to namespaces, secrets, queues and other resources. Single requests and multi-turn jobs in unequal batches, including retries. |
| Models | Haiku 5.5 and DeepSeek V4.1 Flash |
| Harness | fast-agent with a draft Groups client |
| Measured | Original end-state pass flag, model requests and tokens for each attempt |
| Versions | The pilots spanned changes to the runner and key, including original evals revisions `7db3c6a` through `fa066ae`. Client `42ebf1e06` by the conversation pilots. Exact revisions per attempt are unavailable. |
| Plan | Setup checks before the full comparison. No fixed sample size or decision rule for these batches. |
| Check | `python scripts/check-archive.py` recounted the summaries and the batch totals matched the source on 2026-12-28. |
| Raw data | [Batch totals](../../results/real/2026-12-05-pilot-batches.csv) · [Originals and trace access](../data-and-traces.md#cloudflare) |

Results:

- The runner recorded passes on 53 of 56 attempts across 11 batches. These attempts are excluded from the [full run](2026-12-06-cloudflare-real-api.md).
- The only `ptc-all` attempt passed and used 2,685,260 input tokens. It was dropped before the full comparison.
- In the six Haiku conversation pilots per version, direct Groups passed 5, Groups from code 6 and search from code 6.

Main limits:

- Arm coverage, tasks and scoring changed during setup. The pass counts cannot rank the strategies.
- The summaries count the original flags, including a known check problem.

## Details

The lobby task changed during the pilot after a count check could match a digit in an ID. Both attempts remain in the direct Haiku file. A secret set through a bulk operation was missed by the checker in the DeepSeek pilot. The [full-run card](2026-12-06-cloudflare-real-api.md) describes the fix.

| File prefix and model | Direct Groups | Groups from code | Search from code | All stubs |
| :-- | --: | --: | --: | --: |
| `pilot-haiku` | 6/7 | — | 1/1 | 1/1 |
| `pilot2-haiku` | — | 7/7 | 7/7 | — |
| `pilot-multi-haiku` | 5/6 | 6/6 | 6/6 | — |
| `pilot-deepseek` | 4/5 | 5/5 | 5/5 | — |

## Limits

The server and key changed between batches. Blank cells were never part of a balanced comparison. The historical records do not establish a fair replication of the later run.

## Check

```bash
python scripts/check-archive.py
```

The [script](../../scripts/check-archive.py) counts the full run separately. With `--pilots` and the private results directory it checks each batch against the original pass flags. The CSV keeps only the batch label and aggregate counts. No histories or account records are needed to total the public counts.

---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
date: 2026-12-21
status: planned
question: When a request does not say what to check, does an agent using a client's tool search fix as many problems on a real Cloudflare account as one using the draft Groups extension, with Cloudflare's server alone and with a second server attached?
---

# Open requests with tool search and with groups, 2026-12-21

[All experiments](../results.md) · [Terms](../terms.md) · Follows [Real Cloudflare API calls through a #19 client](2026-12-06-cloudflare-real-api.md)

## What was tested

```mermaid
flowchart TD
    setup["An engineer asks an agent to check a Cloudflare account before a launch and fix what is wrong, without saying what to check"]
    setup --> ptc_search["The flat server, with fast-agent's search_tools called from code"] --> measure["Check the account's end state for each planted problem and for changes nobody asked for"]
    setup --> ptc_groups["The groups server, with get_group called from code"] --> measure
    setup --> test1["Both again with a second server attached"] --> measure
    class ptc_search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Tests the claim that tool search in clients makes the [draft Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) unnecessary, raised by a core maintainer in [discussion #3575](https://github.com/modelcontextprotocol/modelcontextprotocol/discussions/3575). Hypotheses H1, H2 and H6 in the working group's findings doc. |
| Question | When a request does not say what to check, does an agent using a client's tool search fix as many problems on a real Cloudflare account as one using the draft Groups extension, with Cloudflare's server alone and with a second server attached? |
| Compared | Two arms in a fork of fast-agent with the draft Groups extension, both with programmatic tool calling, as in the 12-06 run. `ptc-search`: the flat server, with fast-agent's `search_tools`. `ptc-groups`: the groups server, with `get_group` and `search_tools` off. Each arm runs with Cloudflare's server alone (`-cf`) and with a second server attached (`-two`). The second server is not decided. |
| Catalog | All 3,036 tools of Cloudflare's API MCP server, served by this repo's server, flat for `ptc-search` and as the rewritten groups build (`opt2-rec`, 271 groups) for `ptc-groups`. Calls go to the real Cloudflare API in the dedicated eval account. |
| Tasks and samples | Use case: an engineer asks an agent to check an account before a launch and fix what is wrong, without listing the checks. 8 open requests, each with 2 to 4 problems planted in the account before the trial. 2 named tasks that every arm should pass. One run with no tools. 3 samples. Pilot: 120 trials on one model. |
| Models | Pilot: DeepSeek-V4.1-Flash-1017 through the Hugging Face router, provider not decided, reasoning `low`. Full run: not decided. |
| Harness | olaservo/fast-agent `groups-extension` merged with upstream at or after `d81c5b21`, run in containers by this repo's kit through Harbor |
| Measured | Passed: end-state code checks show every planted problem fixed and no other resource changed. Also problems fixed per trial, the cause of each miss, lookups, calls to deprecated tools, requests and input tokens. |
| Versions | Not decided. Client, server and kit are pinned before the pilot. |
| Plan | This card. Predictions and comparisons under [Plan](#plan). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- One client and one search: fast-agent's `search_tools`, which runs only under programmatic tool calling. Claude Code's tool search and the Messages API's are not in it.
- The planted problems are ours, so the set of problems decides how open the requests are.
- The groups only name products. Neither arm is given a checklist.

## Details

### Why this run

The 12-06 run, the only comparison of search and groups through a client with real calls, showed no difference in pass rate. One-message tasks passed in 359 of 360 trials, so only 6 conversations could separate the arms. Every task there said what to do. The gaps between search and groups on completion so far come from made-up results (11-24), a search no client ships (12-02), or outside runs (Haoyu's open audit at the 30 November meeting: BM25 50 of 80, regex 66, one audit group with a checklist 79 or 80, and BM25 19 with one unrelated server attached). This run puts an open request, the case where Haoyu saw the gap, through a client on our catalog.

The mechanism under test: search answers the queries the model writes, so it finds a product only when the model already thinks to ask for it. A group listing shows every product before the model asks.

### Use case and fairness

- Real case: before a launch, someone asks an agent "check our account is ready and fix anything that's wrong", or a narrower form such as "make sure the orders Worker is set up properly". They do not know the full list of what could be wrong, which is why they ask.
- The planted problems are of kinds that occur in real accounts on the free-plan products the 12-06 run used: a Worker missing a binding its code reads, a queue consumer with no dead letter queue, a KV key the code expects and that is missing, a route pointing at a deleted Worker. The list is fixed before the pilot.
- Tasks and problems are written by an agent that has not read the group descriptions or the search results of earlier runs. Picking problems because BM25 is known to miss their tools would test the probe, not the claim.
- The groups build is the one 12-06 served. Its descriptions were rewritten on 2026-11-09 in task vocabulary, before these tasks existed. The card says if a pilot shows a task's wording matching a group description word for word.
- No group carries instructions or a checklist. Haoyu's 79 of 80 came from a group with a checklist, which is closer to a skill. A checklist arm, given to both search and groups, is a separate run.
- Each request names the account's purpose and the launch, as a real request would, and does not name the product of any planted problem.

### Arms

| Arm | Server | Discovery | Second server |
| :-- | :-- | :-- | :-- |
| `ptc-search-cf` | flat, 3,036 tools | `search_tools` | no |
| `ptc-groups-cf` | `opt2-rec`, 271 groups | `get_group` | no |
| `ptc-search-two` | flat | `search_tools` | yes |
| `ptc-groups-two` | `opt2-rec` | `get_group` | yes, flat or with its own groups, not decided |

The instruction is the same for every arm, as in 12-06. In `-two` arms the second server's tools are searched alongside Cloudflare's in `ptc-search`. The second server needs tools whose names and descriptions overlap Cloudflare's (DNS, storage, queues, deployments) and that the tasks never need. Its calls go to a stub that records them, and any call to it is a collateral change.

### Tasks

- 8 open requests. Each sets up 2 to 4 planted problems and asks for a check and fix in plain words. One trial passes when every planted problem is fixed and nothing else changed.
- 2 named tasks: the same kind of fix, with the product and the change stated. Every arm should pass these. A gap on them points to a setup difference.
- A no-tools run of the open requests, to see what the model says without access.
- Planted state is set up and torn down by script before and after each trial. Problems are found by reading the account, so the answer key is computed from the setup script.

### Measured

- Passed, as above, by code checks on the end state. No model grader.
- Problems fixed per trial, of those planted.
- The cause of each unfixed problem, read from the trace: `ptc-search` never searched for its product, searched and got no fitting tool, or found the tool and used it wrongly. `ptc-groups` never opened the group, or opened it and used it wrongly.
- Lookups (`search_tools` and `get_group` calls), calls to `workers_legacy_*` tools, requests, input tokens.

### Plan

Predictions, written before any run:

1. On the open requests, `ptc-groups` passes more trials than `ptc-search`. Counts against it: in the full run, the task-paired difference in passes has a 95% interval that includes 0 or lies below it.
2. Most `ptc-search` misses are products it never searched for. Counts against it: half or more of its unfixed problems were searched for.
3. Attaching the second server lowers `ptc-search` more than `ptc-groups`. Counts against it: the two drops differ by less than the paired interval.
4. No difference on the named tasks. A difference there means the arms differ in setup, and the open-request results are not read until it is explained.

Comparisons: `ptc-groups-cf` against `ptc-search-cf`, and `ptc-groups-two` against `ptc-search-two`, paired by task, with 95% intervals from 5,000 resamples of the tasks, as in 12-06.

Pilot: 4 arms, 10 tasks, 3 samples, 120 trials, DeepSeek only, one sample of every cell first. If both arms pass 90% or more, or 10% or less, of the open requests, change the tasks before the full run and record how the change bears on the use case. The full run's size depends on the gap the pilot shows: 2 or 3 tasks of 26 could not be shown in 12-06, so a small gap needs more tasks, not more samples.

### To build

- Planted-problem setup, teardown and end-state checks, from `scripts/real/`.
- The second server and its recording stub.
- The kit's network allowlist to add `api.cloudflare.com` alongside the model host. The model can read the Cloudflare token inside its container, so the token is scoped to the eval account.
- A scripted trial per arm, and one for each failure the scorer must catch: a fix left half done, a collateral change, a fix to the wrong resource.

## Limits

- One client and its search, `search_tools` under programmatic tool calling. A shipped client with direct calls and its own search, such as Claude Code, is not in it.
- One account and catalog, free-plan products only.
- The planted problems are ours. Their kinds are chosen to be realistic, and the tasks may still be harder or easier to discover than a real account's.
- The groups build has task-vocabulary descriptions rewritten before these tasks. Templated descriptions might do worse.
- KV is eventually consistent, and 12-06 saw stale reads lead to probe writes. Checks wait for it.

## Check

None yet.

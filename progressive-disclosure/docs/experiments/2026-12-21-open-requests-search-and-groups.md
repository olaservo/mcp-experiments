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
published: false
question: When a request does not say what to check, does an agent using a client's tool search fix as many problems on a real Cloudflare account as one using the draft Groups extension, with Cloudflare's server alone and with other servers attached?
---

# Open requests with tool search and with groups, 2026-12-21

[All experiments](../results.md) · [Terms](../terms.md) · Follows [Real Cloudflare API calls through a #19 client](2026-12-06-cloudflare-real-api.md)

## What was tested

```mermaid
flowchart TD
    setup["An engineer asks an agent to check a Cloudflare account before a launch and fix what is wrong, without saying what to check"]
    setup --> ptc_search["The flat server, with fast-agent's search_tools called from code"] --> measure["Check the account's end state for each planted problem and for writes nobody asked for"]
    setup --> ptc_groups["The groups server, with get_group called from code"] --> measure
    setup --> test1["Both again with other servers attached"] --> measure
    class ptc_search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Answers a request from the 18 November meeting, summarised in [discussion #3575](https://github.com/modelcontextprotocol/modelcontextprotocol/discussions/3575): a core maintainer was not yet convinced MCP needs the [draft Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) without evals showing clear correctness gains over tool search across broad tasks. Hypotheses H1, H2 and H6 in the working group's findings doc. |
| Question | When a request does not say what to check, does an agent using a client's tool search fix as many problems on a real Cloudflare account as one using the draft Groups extension, with Cloudflare's server alone and with other servers attached? |
| Compared | Two arms in a fork of fast-agent with the draft Groups extension, both with programmatic tool calling, as in the 12-06 run. `ptc-search`: the flat server, with fast-agent's `search_tools`. `ptc-groups`: the groups server, with `get_group`. `ptc-search-listed`: the flat server with `search_tools`, and the groups' names and descriptions in the server's `instructions`. Each arm runs with Cloudflare's server alone (`-cf`) and with 20 other servers attached (`-many`). See [Arms](#arms). |
| Catalog | All 3,036 tools of Cloudflare's API MCP server, served by this repo's server, flat for `ptc-search` and as the rewritten groups build (`opt2-rec`, 271 groups) for `ptc-groups`. Calls go to the real Cloudflare API in the dedicated eval account. In `-many`, the tool lists of 20 published MCP servers, flat in every arm, with calls recorded by a stub. |
| Tasks and samples | Use case: an engineer asks an agent to check an account before a launch and fix what is wrong, without listing the checks. 8 open requests, each with 2 to 4 problems planted in the account before the trial. 2 named tasks that every arm should pass. One run with no tools. 3 samples. Pilot: 180 trials on one model, plus the no-tools run. Full run: 24 open requests and 4 named tasks, 3 samples. |
| Models | Pilot: DeepSeek-V4.1-Flash-1017 through the Hugging Face router, provider `pearl-research` as in 12-06 if it still serves the model, reasoning `low`. Full run: the same and Haiku 5.5, reasoning `low`. |
| Harness | olaservo/fast-agent `groups-extension` merged with a current upstream release, with fast-agent's default instruction and server instructions shown. Run in containers by this repo's kit through Harbor, one trial at a time. |
| Measured | Passed: end-state code checks show every planted problem fixed and no write to anything else. Also problems fixed per trial, the cause of each miss, lookups, calls to deprecated tools, requests and input tokens. |
| Versions | Not decided. Client, server and kit are pinned before the pilot. |
| Plan | This card. Predictions, tests and comparisons under [Plan](#plan). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- One client and one search: fast-agent's `search_tools`, which runs only under programmatic tool calling. Claude Code's tool search, the Messages API's and OpenAI's are not in it.
- One task class. A result says when groups or search do better on open requests, not across broad tasks.
- The `get_group` description lists every group, and the search arm sees a source name and a function count. Without `ptc-search-listed`, a gap may come from that listing and not from groups.

## Details

### Why this run

The 12-06 run, the only comparison of search and groups through a client with real calls, showed no difference in pass rate. 359 of 360 one-message trials passed, and every task said what to do. Haoyu's open audit at the 30 November meeting is the one result with a large gap on completion: one audit group with a checklist 79 or 80 of 80, against BM25 50. Without a checklist, the built-in toolset scored 54 to 60, between BM25 and regex search (66, and 71 with an unrelated server attached). So these figures predict a small gap for groups without a checklist. This run measures that gap through a client on our catalog.

The mechanism under test: search answers the queries the model writes, so it finds a product only when the model already thinks to ask for it. The `get_group` description lists every top-level group with its description before the model asks.

### Use case and fairness

- Real case: before a launch, someone asks an agent "check our account is ready and fix anything that's wrong". They do not know the full list of what could be wrong, which is why they ask.
- The writer of the tasks has not read the group descriptions or the search results of earlier runs, and picks the problems from a wide list of free-plan misconfigurations, such as a Worker missing a binding its code reads, a queue consumer with no dead letter queue, or a KV key the code expects and that is missing. Picking problems because BM25 is known to miss their tools would test the probe, not the claim.
- Each request names the account's purpose and the launch, as a real request would, and does not name the product of any planted problem.
- The groups build is the one 12-06 served. Its descriptions were rewritten on 2026-11-09, before these tasks existed. The 19 subset descriptions, which cover Workers, KV and Queues, were written by hand after round one and reuse some wording from that round's tasks ([11-09 card](2026-11-09-second-round.md)). This is the tuned case an SDK WG member said search loses to. If the pilot shows `ptc-groups` ahead on any open request, the full run adds `ptc-groups-generated`, with the Sonnet-written descriptions of the full build in place of the hand-written ones for those products.
- The product groups carry no instructions. The three workflow groups (`turnstile-spin`, `durable-objects`, `cloudflare-email-service`) carry an instruction to load their skill. No problem is planted in their products. No group carries a checklist. A checklist arm, given to both search and groups, is a separate run.
- Both arms see fast-agent's default instruction and the servers' `instructions`, as shipped. The 12-06 runner replaced them. After merging upstream, Skills over MCP (fast-agent #1161) lists the flat server's skills, while `opt2-rec` hides the grouped ones. Both arms get the same skill listing, or skills are off in both.

### Arms

| Arm | Server | Discovery | What the model sees before it asks |
| :-- | :-- | :-- | :-- |
| `ptc-search` | flat, 3,036 tools | `search_tools` | "cloudflare: 3036 functions" |
| `ptc-groups` | `opt2-rec`, 271 groups | `get_group` | Every top-level group with its description, in the `get_group` description |
| `ptc-search-listed` | flat | `search_tools` | The same product names and descriptions, in the server's `instructions` |

`ptc-search-listed` separates the listing from groups. Its `instructions` text is built by script from the same `groups/list` data the `get_group` description shows, one line per group, with no other text. `instructions` is a spec field that fast-agent shows, and a server author could ship this text. It is still a listing added for this comparison, against the letter of the rule that experiments add no prompt listings. It is kept because without it a gap between `ptc-groups` and `ptc-search` cannot be put on groups. This server sends no `instructions` in the other arms.

Each arm runs `-cf` and `-many`. In `-many`, 20 other servers are attached, flat, in every arm, the low end of the maintainer's 20 to 50. `search_tools` is on for them in every arm, so `ptc-groups-many` has both `get_group` for Cloudflare and `search_tools` for the rest. Otherwise the groups arm would see their full stubs while the search arm defers them. A pilot check confirms fast-agent runs both together. The 20 are published MCP servers with public tool lists, chosen and listed here before the pilot. They need tools whose names and descriptions overlap Cloudflare's (DNS, storage, queues, deployments) and that the tasks never need. Their calls go to a stub that records them. A write to one is a collateral change. Reads are reported apart.

fast-agent's search, read at `d81c5b21`: BM25F over name, parameter and description fields, with identifier splitting, plural folding and exact names first. It returns 5 results by default and at most 20, at the model's choice. It filters by `server=`, and with no query it lists sources or a source's signatures. It caps results at 13,000 bytes, and all searches in one code cell share 20,000. It switches on when the deferred stubs pass 32,768 bytes. Before the pilot, a probe checks that `search_tools` returns the list and read tools of the planted products for plain queries.

### Tasks

- 8 open requests. Each sets up 2 to 4 planted problems and asks for a check and fix in plain words. A trial passes when every planted problem is fixed and nothing else was written.
- 2 named tasks: the same kind of fix, with the product and the change stated. Every arm should pass these.
- A no-tools run of the open requests.
- Each request says, in the user's words, to go ahead and fix what the agent finds, as a real request before a launch would. The system prompt is fast-agent's default, so the 12-06 runner's instruction, which approved only "the changes it names", is not used. Iteration cap 16, as in 12-06. Trials that hit it are reported.
- The writer is a fresh agent given the use case, the list of free-plan products, the eval account's starting state and this card's rules for tasks, and no access to this repo's group descriptions, earlier tasks or results. It writes the 24 open requests and 4 named tasks for the full run at once, and the pilot uses 8 and 2 of them, drawn at random.
- Planted state is set up and torn down by a script outside the container before and after each trial. The answer key is computed from that script and stays outside the container.

### Measured

- Passed, as above, by code checks on the end state. No model grader.
- Problems fixed per trial, of those planted.
- The cause of each unfixed problem, by these rules, written before any run:
  - `ptc-search`: no `search_tools` result included a tool of the problem's product; one did and the agent read the resource and did not see the problem; or it saw the problem and the fix was wrong or partial.
  - `ptc-groups`: the product's group was never opened; it was opened and the agent did not see the problem; or the fix was wrong or partial.
- Lookups (`search_tools` and `get_group` calls), calls to `workers_legacy_*` tools, reads and writes to other servers, requests, input tokens.

### Plan

Predictions, written before any run:

1. On the open requests, `ptc-groups` passes more trials than `ptc-search`. Test: a two-sided exact sign test over tasks on the per-task difference in passes, ties dropped. Counts against it: p above 0.05, or more tasks favouring search. With 8 untied tasks this needs all 8 one way (p 0.008), so the pilot can show only a unanimous gap.
2. Most of `ptc-search`'s unfixed problems are ones where no search result included a tool of the product. Counts against it: half or more are of the other two causes.
3. Attaching the other servers lowers `ptc-search` more than `ptc-groups`. Statistic: per task, (groups minus search with `-many`) minus (groups minus search with `-cf`), tested with the same sign test over those per-task values. Counts against it: p above 0.05.
4. No difference on the named tasks. A difference there means the arms differ in setup, and the open-request results are not read until it is explained.
5. If `ptc-search-listed` runs: it closes at least half of the gap between `ptc-search` and `ptc-groups`. If it does, the gap comes from the listing.

Pilot: one sample of every cell first, then the rest. If both arms pass 90% or more, or 10% or less, of the open requests, the tasks are changed before the full run by someone who has seen the pass rates and not the per-arm results, and the card records how the change bears on the use case. The full run is fixed now: 24 open requests (the pilot's 8, changed or not, and 16 more from the same writer) and 4 named tasks, 3 samples, on DeepSeek and Haiku 5.5. With 24 untied tasks the sign test needs 18 one way (p 0.023), and fewer untied tasks need a larger share.

### To build

- Planted-problem setup, teardown and end-state checks, run from the host. The kit's verifier reads only the trial's `row.json`, and it has no per-trial setup outside the container, so both need adding. `scripts/real/state.ts` snapshots six products by name or ID and does not see settings, bindings, zones or routes, so "nothing else was written" needs more of it.
- `api.cloudflare.com` in the model's host list in `experiment.toml`. The model can read the Cloudflare token inside its container, so the token is scoped to the eval account and fast-agent's shell stays off. The programmatic tool calling sandbox has no network.
- The full catalog in the image. The repo commits only the 237-tool subset.
- One trial at a time, since all trials share the account. The kit runs 4 at once by default.
- The fork merged with upstream, and a check that skills, server instructions and the default prompt reach the model the same way in every arm.
- The other servers and their recording stubs.
- A scripted trial per arm, and one for each failure the scorer must catch: a fix left half done, a write to something else, a fix to the wrong resource.

## Limits

- One client and its search, `search_tools` under programmatic tool calling. fast-agent also attaches OpenAI's hosted tool search to provider-managed MCP servers with `defer_loading`, for OpenAI models only. Claude Code lists every deferred tool's name before search. Neither is in this run.
- One task class, open requests. The maintainer asked for gains across broad tasks.
- One account and catalog, free-plan products only.
- The problems are planted. Their kinds are realistic, and the tasks may still be harder or easier to discover than a real account's.
- The groups build has hand-written descriptions for the products where problems will be planted.
- KV is eventually consistent, and 12-06 saw stale reads lead to probe writes. Checks wait for it.

## Check

None yet.

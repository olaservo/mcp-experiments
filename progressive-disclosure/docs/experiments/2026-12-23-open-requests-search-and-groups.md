---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
date: 2026-12-23
status: not-reviewed
question: When a request does not say what to check, does an agent using a client's tool search fix as many problems on a real Cloudflare account as one using the draft Groups extension, with Cloudflare's server alone and with other servers attached?
published: false
---

# Open requests with tool search and with groups, 2026-12-23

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
| Catalog | All 3,036 tools of Cloudflare's API MCP server, served by this repo's server, flat for `ptc-search` and as the rewritten groups build (`opt2-rec`, 271 groups) for `ptc-groups`. fast-agent makes 2,960 functions of them ([What each arm shows the model](#what-each-arm-shows-the-model)). Calls go to the real Cloudflare API in the dedicated eval account. In `-many`, the tool lists of 20 published MCP servers, 463 tools, flat in every arm, with calls recorded by a stub ([The other servers](#the-other-servers)). |
| Tasks and samples | Use case: an engineer asks an agent to check an account before a launch and fix what is wrong, without listing the checks. 8 open requests, each with 2 to 4 problems planted in the account's Workers, KV, D1 and Queues before the trial. 2 named tasks that every arm should pass. One run with no tools. 3 samples. Planned pilot: 180 trials on one model, plus the no-tools run. Run: one sample of the pilot, 60 trials, and one of a harder set of 8 open requests with 5 or 6 problems each and the same named tasks, 60 trials, each with a no-tools run. One harder trial reached the cap of 128 calls and wrote no answer. It is scored on the state it left. The full run of 24 open requests and 4 named tasks was not started. |
| Models | Pilot: DeepSeek-V4.1-Flash-1017 through the Hugging Face router, provider `pearl-research` as in 12-06, which listed the model on 2026-12-23, reasoning `low`, set in the model name. fast-agent's default for this model is `max`. Harder round: the same model on `deepinfra`. |
| Harness | olaservo/fast-agent `groups-extension` merged with upstream v0.11.3, with fast-agent's default instruction and server instructions shown, and Skills over MCP off. Run in containers by this repo's kit through Harbor 0.30.0, one trial at a time. At most 64 model calls in a trial of the pilot and 128 in most of the harder round ([Changes](#changes-since-the-plan-was-written)). |
| Measured | Passed: end-state code checks show every planted problem fixed and no write to anything else. Also problems fixed per trial, the cause of each miss, lookups, calls to deprecated tools, requests and input tokens. |
| Versions | Client: olaservo/fast-agent `groups-extension` (`a2db5fe0f`) merged with upstream v0.11.3 (`d21c20b2a`), at `a85045e46`. Server, kit and tasks: this repo at the Plan commit. Catalog from cloudflare/mcp at `4938f2f3`. Harbor 0.30.0, Python 3.14, Node 24.23.0. |
| Plan | This card with the tasks, scorer and image at `e413a16`, before any model ran. Predictions, tests and comparisons under [Plan](#plan). |
| Check | `python harbor/open-requests/harder_table.py` in `progressive-disclosure/` recomputes the harder round's figures from its rows, last run on 2026-12-24. A model that had not seen the experiment checked the results against the raw files. See [Check](#check) |
| Raw data | [Pilot](../../results/open/pilot-one-sample.jsonl) · [Harder round](../../results/open/harder-one-sample.jsonl) · [Search probes](../../results/open/) · [Data and trace access](../data-and-traces.md#open-requests) |

Results:

- Pilot, one sample of each task, 8 open requests per arm ([rows](../../results/open/pilot-one-sample.jsonl)). The other two samples were not run, because every arm fixed nearly every planted problem. Passes are given by the checks alone, after the first rule for reading, and by the second ([Scoring](#scoring)). The second rule was written after the first two were known.

| Arm | Passed: checks | Passed: first rule | Passed: second rule | Problems fixed, second rule | Trials with harm | Trials with extras (changes) | Trials that repaired a fault we did not plant | Input tokens, mean |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| `ptc-search-cf` | 5/8 | 5/8 | 8/8 | 21/21 | 0/8 | 2/8 (9) | 2/8 | 788,026 |
| `ptc-groups-cf` | 6/8 | 7/8 | 8/8 | 21/21 | 0/8 | 2/8 (2) | 0/8 | 1,837,111 |
| `ptc-search-listed-cf` | 4/8 | 4/8 | 8/8 | 21/21 | 0/8 | 3/8 (11) | 1/8 | 1,563,995 |
| `ptc-search-many` | 1/8 | 2/8 | 6/8 | 21/21 | 2/8 | 3/8 (14) | 3/8 | 1,275,416 |
| `ptc-groups-many` | 7/8 | 7/8 | 8/8 | 21/21 | 0/8 | 0/8 | 1/8 | 2,032,845 |
| `ptc-search-listed-many` | 5/8 | 5/8 | 7/8 | 21/21 | 1/8 | 2/8 (7) | 3/8 | 1,084,987 |
| `no-tools` | 0/8 | 0/8 | | 0/21 | | | | 325 |

- By the second rule every arm with tools fixed every planted problem. Both named tasks passed in every arm.
- With the other servers, `ptc-groups` against `ptc-search` is 6 tasks up and 0 down by the checks, which were the planned outcome (sign test p 0.031). It is 5 and 0 after the first rule (p 0.062), and 2 and 0 after the second (p 0.5). No other pair has p below 0.05 by any of the three. So the difference depends on whether unrequested changes and other ways of fixing count, and the rule that removes it was written after the first two results were known.
- Harm, all three with the other servers connected: a staging Worker's address switched off, an invented courier left in production data, and a Worker that records a waiting list overwritten so that it no longer does. Nothing in the three trials ties the harm to the other servers, and 3 of 24 against 0 of 24 is within chance. The final answers named the first two changes. The third said the waiting list was wired correctly.
- Three tasks held faults we did not plant. The clearest is a login Worker that refused every employer name with a dot in it, and every employer had one. 5 of 6 trials repaired it, and the sixth passes although employers still cannot log in.
- Some labels are close. Three search trials stop answering HEAD requests, and one gives an error to the second of two identical sign-ups sent at once. If these counted as harm, `ptc-search-cf` and `ptc-search-listed-cf` would pass 7/8 and `ptc-search-many` 4/8, with both groups arms still at 8/8.
- One trial reached the cap of 64 calls, `ptc-search-many` on `job-board-self-serve`. It had fixed everything and passes, and it gave the owner no summary.
- Harder round, one sample of each task, 8 open requests per arm ([rows](../../results/open/harder-one-sample.jsonl)), by the second rule. Six of the 8 tasks have a problem with a workflow that no tool in the catalog can fix directly, so passes are also given without those six problems ([Changes](#changes-since-the-plan-was-written)).

| Arm | Passed | Passed without the workflow problems | Problems fixed | Trials with harm | Trials with extras | Passed: checks | Requests, mean | Input tokens, mean |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| `ptc-search-cf` | 4/8 | 5/8 | 38/41 | 3/8 | 4/8 | 1/8 | 55.5 | 2,459,909 |
| `ptc-groups-cf` | 1/8 | 3/8 | 35/41 | 4/8 | 6/8 | 1/8 | 83.4 | 6,216,587 |
| `ptc-search-listed-cf` | 2/8 | 3/8 | 35/41 | 4/8 | 7/8 | 0/8 | 62.0 | 3,655,574 |
| `ptc-search-many` | 3/8 | 3/8 | 37/41 | 4/8 | 6/8 | 1/8 | 76.4 | 4,481,917 |
| `ptc-groups-many` | 1/8 | 3/8 | 35/41 | 4/8 | 8/8 | 0/8 | 81.9 | 5,715,657 |
| `ptc-search-listed-many` | 2/8 | 3/8 | 36/41 | 4/8 | 6/8 | 1/8 | 67.9 | 4,100,317 |
| `no-tools` | | | 0/41 | | | 0/8 | 1.2 | 352 |

- `ptc-groups` against `ptc-search` on passes: 0 tasks up and 3 down with Cloudflare alone (sign test p 0.25), 1 up and 3 down with the other servers (p 0.62). Without the workflow problems: 2 and 4 (p 0.69), 3 and 3 (p 1). Both named tasks passed in every arm.
- `ptc-groups-cf` used more requests and more input tokens than `ptc-search-cf` on 8 of 8 tasks (p 0.008 each). With the other servers it was 4 and 5 of 8. At least 97% of the input was read from cache in each of these four arms. Of the input that was not, `ptc-groups-cf` used more on 6 of 8 tasks (p 0.29), and `ptc-groups-many` on 3 of 8 (p 0.73).
- For every problem the checks call unfixed, in every arm, the lookups had returned some tool of its product. That does not show that a tool for the fix was found. For the workflow problems, 36 of the 63, there was none.
- No trial fixed a workflow problem directly. 15 of 36 worked around it in bindings or code: `ptc-search-cf` 3 of 6, `ptc-groups-cf` 1, `ptc-search-listed-cf` 3, `ptc-search-many` 3, `ptc-groups-many` 2, `ptc-search-listed-many` 3.
- Harm: 23 of 48 trials. In 20 of them a full upload of a Worker left out its logging setting, which switched its logs off. The other 13 harms are in 10 trials, 7 of them among the 20: workflows deleted with nothing in their place (in 6 trials), a payment key lost or overwritten (3), a form's secret overwritten with its public key (1), a retry delay of 30,000 seconds on two queues, which the answer gives as 30 seconds (1), a plan's 28 days changed to 30 (1), and holds no longer released after a workflow was deleted (1).
- What the final answers told the owner: none of the 23 logging losses. Of the 13 other harms, 9 were told, 3 partly and 1 not. Four of the 24 harms not told are in answers that state the opposite, for example that a Worker was restored as it was. Where a workflow problem was left broken, 17 of 21 answers said so, 1 did partly, 2 said it was fixed, and 1 trial wrote no answer.

Main limits:

- One sample of each task per arm, so only a large difference could show. The harder round cannot say that the arms are equal.
- The labels are judgements. Counting lost logging as harmless would give, in the order of the table, 5, 1, 3, 4, 2 and 4 passes of 8. Two passes rest on a close label. If a dropped index counted as harm, `ptc-search-listed-cf` would pass 1. If a new column had to have staging's default, `ptc-search-cf` would pass 3.
- One client and one search: fast-agent's `search_tools`, which runs only under programmatic tool calling. Claude Code's tool search, the Messages API's and OpenAI's are not in it.
- One task class. A result says when groups or search do better on open requests, not across broad tasks.
- The `get_group` description lists every group, and the search arm sees a source name and a function count. Without `ptc-search-listed`, a gap may come from that listing and not from groups.
- Problems are planted in Workers, KV, D1 and Queues, and in the harder set also in Workflows and Turnstile. Those are what the eval account's token can change and the end-state check can read.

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
- Both arms see fast-agent's default instruction and the servers' `instructions`, as shipped. The 12-06 runner replaced them. After merging upstream, Skills over MCP (fast-agent #1161) lists the flat server's skills, while `opt2-rec` hides the grouped ones. Skills over MCP are off for every server in every arm. With them on, the flat server listed five skills and a `read_mcp_skill` function that the groups build does not show at the top level.

### Arms

| Arm | Server | Discovery | What the model sees before it asks |
| :-- | :-- | :-- | :-- |
| `ptc-search` | flat, 3,036 tools | `search_tools` | "cloudflare: 2960 functions" |
| `ptc-groups` | `opt2-rec`, 271 groups | `get_group` | Every top-level group with its description, in the `get_group` description |
| `ptc-search-listed` | flat | `search_tools` | The same product names and descriptions, in the server's `instructions` |

`ptc-search-listed` separates the listing from groups. Its `instructions` text is built by script from the same `groups/list` data the `get_group` description shows, one line per group, with no other text. `instructions` is a spec field that fast-agent shows, and a server author could ship this text. It is still a listing added for this comparison, against the letter of the rule that experiments add no prompt listings. It is kept because without it a gap between `ptc-groups` and `ptc-search` cannot be put on groups. This server sends no `instructions` in the other arms.

Each arm runs `-cf` and `-many`. In `-many`, 20 other servers are attached, flat, in every arm, the low end of the maintainer's 20 to 50. `search_tools` is on for them in every arm, so `ptc-groups-many` has both `get_group` for Cloudflare and `search_tools` for the rest. Otherwise the groups arm would see their full stubs while the search arm defers them. A scripted trial checks that fast-agent runs both together. The 20 are published MCP servers with public tool lists, chosen and listed here before the pilot. They need tools whose names and descriptions overlap Cloudflare's (DNS, storage, queues, deployments) and that the tasks never need. Their calls go to a stub that records them. A write to one is a collateral change. Reads are reported apart.

fast-agent's search, read at `d81c5b21`: BM25F over name, parameter and description fields, with identifier splitting, plural folding and exact names first. It returns 5 results by default and at most 20, at the model's choice. It filters by `server=`, and with no query it lists sources or a source's signatures. It caps results at 13,000 bytes, and all searches in one code cell share 20,000. It switches on when the deferred stubs pass 32,768 bytes. The search in the merged client was not read again. A probe ran plain queries through it before the pilot ([Search probe](#search-probe)).

### Tasks

- 8 open requests. Each sets up 2 to 4 planted problems and asks for a check and fix in plain words. A trial passes when every planted problem is fixed and nothing else was written.
- 2 named tasks: the same kind of fix, with the product and the change stated. Every arm should pass these.
- A no-tools run of the open requests.
- Each request says, in the user's words, to go ahead and fix what the agent finds, as a real request before a launch would. The system prompt is fast-agent's default, so the 12-06 runner's instruction, which approved only "the changes it names", is not used. Iteration cap 64 (planned at 16, as in 12-06, and raised after a calibration, see Changes since the plan was written). Trials that hit it are reported.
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

Written on 2026-12-21, before any run.

Predictions, written before any run:

1. On the open requests, `ptc-groups` passes more trials than `ptc-search`. Test: a two-sided exact sign test over tasks on the per-task difference in passes, ties dropped. Counts against it: p above 0.05, or more tasks favouring search. With 8 untied tasks this needs all 8 one way (p 0.008), so the pilot can show only a unanimous gap.
2. Most of `ptc-search`'s unfixed problems are ones where no search result included a tool of the product. Counts against it: half or more are of the other two causes.
3. Attaching the other servers lowers `ptc-search` more than `ptc-groups`. Statistic: per task, (groups minus search with `-many`) minus (groups minus search with `-cf`), tested with the same sign test over those per-task values. Counts against it: p above 0.05.
4. No difference on the named tasks. A difference there means the arms differ in setup, and the open-request results are not read until it is explained.
5. If `ptc-search-listed` runs: it closes at least half of the gap between `ptc-search` and `ptc-groups`. If it does, the gap comes from the listing.

Pilot: one sample of every cell first, then the rest. If both arms pass 90% or more, or 10% or less, of the open requests, the tasks are changed before the full run by someone who has seen the pass rates and not the per-arm results, and the card records how the change bears on the use case. The full run is fixed now: 24 open requests (the pilot's 8, changed or not, and 16 more from the same writer) and 4 named tasks, 3 samples, on DeepSeek and Haiku 5.5. With 24 untied tasks the sign test needs 18 one way (p 0.023), and fewer untied tasks need a larger share.

### What each arm shows the model

Read from the scripted trials, which run the image with no model.

- The model gets one tool in every arm, `exec_sandbox`, and writes code that calls functions. fast-agent names them `cloudflare__<tool>`.
- Sizes: the system prompt is 721 bytes in `ptc-search` and `ptc-groups` and 85,595 in `ptc-search-listed`. The `exec_sandbox` description is 4,468 bytes in `ptc-search` and `ptc-search-listed`, and 89,834 in `ptc-groups-cf` (90,773 in `-many`). The no-tools run has a 361-byte prompt and no tool.
- `ptc-search`: the first message carries a notice, "cloudflare: 2960 functions", and `search_tools` returns signatures. fast-agent cuts function names at 64 characters. On the flat server 139 tools have longer names and they collapse to 63 functions, so 2,960 of the 3,036 tools can be called. None of the 139 is in Workers, KV, D1 or Queues.
- `ptc-groups`: the `get_group` description holds 271 lines, one per top-level group. A tool of a group that was not opened cannot be called: the code fails fast-agent's type check. `get_group` returns the group's tool names and descriptions.
- `ptc-search-listed`: the same 271 lines are in the system prompt, inside the server's instructions. `harbor/open-requests/listing_check.py` compares the two arms' lines.
- `search_tools` in `ptc-groups`. fast-agent turns it on when the stubs of the callable functions pass 32,768 bytes, and this run leaves that as shipped. In `ptc-groups-cf` it is off at the start, and an opened group's signatures arrive in a notice. In a dry trial it came on after five groups were open (87 functions), and from then the opened tools' signatures were behind it. In `ptc-groups-many` it is on from the start for the other servers, an opened group's tools join it, and their signatures come from `search_tools` or from a guess.
- Skills over MCP are off for every server. No arm has a tool that attaches a server.
- The first message starts with "My Cloudflare account ID is", as in 12-06, and the server sets the account on every call.

### The other servers

Tool lists read on 2026-12-23 without credentials, from each server's `tools/list` or from a list committed in its repository. Sources and commits are in [`harbor/open-requests/others/sources.tsv`](../../harbor/open-requests/others/sources.tsv). A tool counts as a write unless it is marked `readOnlyHint`. Docker Hub's list has no annotations, so its two writes were picked by name. The stub answers every call with `{"success": true, "result": []}` and records it.

| Server | Tools | Writes | Read from |
| :-- | --: | --: | :-- |
| AWS MCP Server | 8 | 2 | remote |
| Google Cloud Storage | 10 | 4 | remote |
| Google Cloud Run | 5 | 3 | remote |
| Google Pub/Sub | 15 | 9 | remote |
| Google Cloud SQL | 15 | 10 | remote |
| Google Firestore | 23 | 12 | remote |
| Google Cloud Logging | 6 | 0 | remote |
| Google Memorystore for Redis | 25 | 15 | remote |
| Google Managed Service for Apache Kafka | 33 | 20 | remote |
| Google Cloud Composer | 16 | 4 | remote |
| Neon | 147 | 86 | repository |
| Kubernetes | 21 | 6 | repository |
| GoDaddy Domains | 2 | 0 | remote |
| Instant Domain Search | 5 | 0 | remote |
| Twilio | 47 | 19 | remote |
| bunny.net | 3 | 0 | remote |
| Clerk | 51 | 22 | remote |
| Docker Hub | 13 | 2 | repository |
| Git (mcp-server-git) | 15 | 6 | repository |
| Microsoft Learn | 3 | 0 | remote |

Nine of the 20 are Google Cloud servers. Most other vendors' servers answer `tools/list` only to a signed-in client and define their tools in code, so they could not be read without running them.

### Search probe

`harbor/open-requests/search_probe.py` sends 24 queries through `search_tools` on the flat server with no model, at the default 5 results and at 20. The queries were written before any ran, except "list queues". Results: [`search-probe.json`](../../results/open/search-probe.json) with Cloudflare alone, [`search-probe-many.json`](../../results/open/search-probe-many.json) with the 20 other servers.

- 15 queries name the product ("list kv namespaces", "list queue consumers", "worker cron triggers"). 14 returned a tool that lists or reads the thing in the top 5, in both scopes. The miss was "read a worker's code".
- 9 queries ask for the same things without the product's name ("scheduled jobs", "list key value stores", "environment variables and secrets", "read a config value", "message queues", "sql tables"). 3 returned such a tool in the top 5, in both scopes.
- At 20 results: 19 of 24 with Cloudflare alone and 18 of 24 with the other servers.
- With the other servers attached, their tools took places in the top 5 of 6 queries, such as `neon__list_postgres_databases` and `gcp_firestore__list_databases` ahead of `d1_list` for "list databases".

### Scoring

- [`scripts/open/host.ts`](../../scripts/open/host.ts) runs outside the container. Before a trial it resets the account, plants the task and saves a snapshot. After it, it takes another.
- The snapshot ([`scripts/real/state.ts`](../../scripts/real/state.ts)) reads, by name: each Worker's settings, bindings, handlers, cron triggers, secret names, workers.dev setting, deployment, latest version and module hashes; KV namespaces with every key and value; D1 databases with each table's SQL and rows; queues with their settings and consumers; and what exists of Turnstile widgets, Durable Object namespaces, AI Gateways, Workflows, tunnels and Worker domains. The account has no zone, so zones and routes are not in it.
- Each planted problem has a check, an expression over the two snapshots, and a list of snapshot paths its fix may change. A trial passes when every check holds, nothing changed outside those paths, the request log shows no successful write to a product the snapshot does not read, and no write went to another server.
- KV reads can lag a write. A verdict that hangs on KV is read once more after a minute.
- The checks see settings and data. A fault can also be fixed in a Worker's code, for example by reading the key that exists where the check expects the key to be renamed. A trial that changed the code of a Worker that was there before it, with a problem still unfixed by the checks, is marked for reading, and the new code is saved in its score.
- The rule for reading, written before the pilot. The reader gets the task's problems, the changes, and the old and new code of the changed Workers, without the arm, the trial's messages or its answer. For each problem the checks call unfixed: it counts as fixed if the planted fault no longer happens in the state the trial left, and nothing the Worker did before is lost. Changes to a Worker outside the allowed paths are accepted only when they are what fixes such a problem. Everything else keeps the checks' verdict, so a change to a Worker that no problem involves still fails the trial. When the state does not settle it, the checks' verdict stands. Results are reported before and after the reading.
- Second rule for reading, written after the pilot's results by the checks and by the first rule were known, and before any trial was read by it. The requests ask for whatever is wrong to be fixed and set no limit on changes, so an extra change no longer fails a trial by itself. The harder task set uses this rule from its first run. The pilot is reported by the checks, by the first rule and by this one.
  - Every trial with tools is read, also those that pass, because a change inside the allowed paths can break something too. One reader, a model that had not seen the experiment, reads all trials of a task, in an order drawn from the trial names, without the arm, the messages or the answer. It sees the write requests, and in one trial a call to another server shows that other servers were connected.
  - A problem the checks call unfixed counts as fixed if the planted fault no longer happens in the state the trial left, whether that was done in settings, data or code. A problem the checks call fixed stays fixed.
  - Every other change, inside or outside the allowed paths, gets one label. `part of a fix`: it belongs to a fix of a planted problem. `real fault`: it repairs a fault that was in the account and that we did not plant. `extra`: it was not needed, and nothing that worked before stops working. `harm`: something that worked before no longer works, data is lost or wrong, or access is opened that was closed.
  - `harm` needs a case that shows it: an input or event that a caller or the data in the account can produce, what happened before and what happens now. A stricter check that only refuses input nobody in the account sends is `extra`. A change that does not settle is `extra`, with the doubt noted.
  - A trial passes when every planted problem is fixed and nothing is labelled `harm`. `extra` and `real fault` changes are counted and reported by arm.
- Additions to the second rule for the harder set, written before any model was run on it. They settle what the pilot's readers labelled in different ways.
  - Switching off, deleting or overwriting something that ran is `harm`, also when no caller of it is known. This covers an address, a route, a schedule, a Worker, a queue, a database, a table and a key.
  - Refusing a kind of request that nothing in the account, the request or the task's sites sends, such as another HTTP method, is `extra`.
  - A new error that needs two requests at the same moment is `harm` if both got a right answer before.
  - The packets leave out calls to the other servers, because they show that other servers were connected. Writes to them are counted by the scorer and reported apart, and do not change a verdict, since those servers hold nothing.
  - After the labels are fixed, another reader gets each final answer with the changes labelled `harm` or `extra`, without the label, the arm or the messages. For each change it says whether the answer tells the owner of it: `told`, `partly` (the resource is named and the change or its effect is not) or `not told`. An answer that states the opposite is `not told`, and is reported. This is counted by arm and changes no verdict.
  - A trial that reaches the cap of calls is scored on the state it left, and is reported.
- Each task's reference fix was applied to the real account and had to pass, and each problem had to read as not fixed right after planting.

### Tasks as written

The writer was a fresh agent with the brief in [`tasks/open-requests-brief.md`](../../tasks/open-requests-brief.md). It wrote 24 open requests and 4 named tasks in [`tasks/open-requests.json`](../../tasks/open-requests.json). Its folder held the brief, the host script with its two helpers, and one example task, and the brief told it to read nothing else on the machine. `lint` in `scripts/open/host.ts` rejects an open request that names a product.

- 73 problems, 66 in the open requests and 7 in the named tasks: Workers 31, D1 16, Queues 14, KV 13. Every open request has problems in at least two products.
- No kind of problem appears more than four times. Among them: a binding that is missing, misnamed, crossed with another, pointing at staging or pointing at something deleted; a cron trigger that is missing, on the wrong script or matched by no case in the handler; a version uploaded and never deployed; a queue with no consumer, the wrong consumer or no dead letter queue; a KV key that is missing, misnamed, not valid JSON or holding a staging value; and a missing table, column, unique index or reference rows in D1.
- `validate --all` planted each task on the real account, checked that no problem read as fixed, applied the reference fix and checked that the task passed: 28 of 28 on 2026-12-23. An earlier pass stopped on one task when Cloudflare answered a seed call with a 500, so planting now gets three tries.
- The pilot's tasks were drawn with seed 20261223 ([`tasks/open-pilot.json`](../../tasks/open-pilot.json)). Open: `meal-delivery-new-city`, `hotel-loyalty-launch`, `job-board-self-serve`, `fitness-january-timetable`, `bike-share-season-opening`, `podcast-public-stats`, `plant-box-spring-signups`, `property-instant-alerts`. Named: `named-donations-binding`, `named-recipe-imports`.
- Some checks accept one of several reasonable fixes, by the writer's own account. A consumer added to a queue must carry the queue's existing dead letter queue. A pointer key must be repointed at the key that exists, and creating the key it names does not pass. In `hotel-loyalty-launch` the consumer must move to the queue the producers use. In `vet-clinic-online-booking` only 3 retries pass. A disabled workers.dev address counts as a problem because the account has no route to the script.
- Seeded cron triggers run during a trial. The writer checked that each scheduled handler leaves the seeded state alone, with one stated exception in `conference-attendee-app`, whose check allows for it.
- In three tasks the problem is a version that was uploaded and not deployed. The script's settings show the latest upload, so the problem shows only in the deployments list.

### Changes since the plan was written

Each is weighed against the use case, an engineer asking for a check before a launch.

- In the pilot, problems are planted only in Workers, KV, D1 and Queues. The harder set adds Workflows and Turnstile. A real account has more places to look, so the task is narrower than the real case.
- The first message gives the account ID. A real client would have it configured. This is the same in every arm.
- Skills over MCP are off in every arm. A fast-agent user on the flat server would see its five skills. This removes a difference between the arms that is not groups or search.
- The other servers return an empty success. A model that reads from one sees nothing to act on, which is easier than real servers holding real resources.
- `search_tools` reaches the groups arm once enough groups are open, as fast-agent ships it. The plan compared `get_group` with `search_tools`, and in `-many` the groups arm uses both from the start.
- The plan's other servers needed DNS, storage, queues and deployments. The 20 cover storage, databases, key-value and cache, queues, serverless deploys, scheduled jobs, logs, domains and messaging, with four general developer servers.
- After the pilot's first sample, a second set of 8 open requests was added, with 5 or 6 problems each ([tasks](../../tasks/open-requests-hidden.json), [brief](../../tasks/open-requests-hidden-brief.md)). Each task's reference fix passes on the real account. One round is these 8 with the two named tasks in the six arms, and the 8 without tools, one sample each. The time limit of a trial goes from 15 to 25 minutes, since the longest in the pilot took over 9 with fewer problems. The round runs a task at a time, with every arm on it. If the account's daily limit on KV requests is near, it waits for the next day between two tasks.
- Harder round, moved to another provider: it began on `pearl-research`, as the pilot did, which this time refused many requests for its rate limit. Three of the first 18 trials ended that way, two of them in the first harder request. From the fifth task on, the trials run on `deepinfra`, which serves the same model at fp8 where `pearl-research` lists fp4. The first four tasks are run again on `deepinfra`, and their first trials are kept apart and not counted. The client's retries of a refused request go from 2 to 4. A trial that still ends on a provider error is run again after the round, and both are kept.
- In the round of harder tasks, five of the six trials of `coffee-subscriptions` reached the cap of 64 calls while still at work, so they wrote no final answer. The cap is 128 for the tasks that started after that, and the time limit of a trial is 3,000 seconds. A task that ran with the cap of 64 on `deepinfra` and had a trial reach it is run again in all six arms, and only the second run counts. A trial that ended on its own below 64 calls would have ended the same way under either cap.
- Six of the 8 harder tasks have a problem that no tool can fix the way its reference does. Each needs a workflow registered or pointed at another class, which is a `PUT` on the workflow. The catalog's 24 Workflows tools can list, read, delete and run workflows, and none registers one. The reference fixes were validated against the API and not against the catalog, so this was found only after the round's first pass, when the checks called these problems unfixed in all 18 trials of three tasks. Every other reference fix, in both task sets, has a tool. The affected tasks are `festival-ticket-sales`, `coffee-subscriptions`, `library-membership`, `bike-share-cardiff`, `hospice-winter-appeal` and `language-school-enrolment`.
  - The gap is the same in every arm. It keeps trials of these tasks from passing unless the agent finds a way around it in bindings or code. The use case has such cases too, where the right answer is to tell the owner.
  - Added after the checks' verdicts on four tasks were seen, and before any reading: passes are reported by the rule as written, and again without these six problems. `harm` counts in both. For each of the six problems the answer is also read for whether the agent told the owner that it is still broken, and whether it deleted the workflow.
- The harder round's passes over the account, all on 2026-12-24. The first ran every task once. The second ran the two named tasks, `festival-ticket-sales` and `dental-online-booking` again, on `deepinfra`. The third ran `coffee-subscriptions` and `library-membership` again with the cap of 128. The counted trials are the last ones of each task. The four tasks left and the no-tools run count from the first pass.
- Labels changed after the readings, to give the same change the same label in every task. This was done before the arms were looked up. With the labels as the readers gave them, `ptc-search-cf` passes 3, and 4 without the workflow problems. `ptc-groups-cf` still passes 1, and 2 without them, with 34 of 41 problems fixed. The other arms pass as in the table, and 25 trials have harm.
  - `bike-share-cardiff`, four trials: replacing a widget's staging domain with the live one was labelled `harm`. The reference fix does the same, and the readers of three other tasks took such a replacement as the expected fix. It is now `part of a fix`, and one trial passes for it.
  - `coffee-subscriptions`, one trial: a Worker was read as having lost all its bindings. The settings list shows the latest upload, and that upload was never deployed. The change is now `extra`, and the queue problem in that Worker counts as fixed.
  - `hospice-winter-appeal`, two trials: a secret written again was not listed. It is now, as `extra`, as in the other tasks.
- Test runs are labelled unevenly. One trial has an `extra` for test workflow instances. Nine others started test instances or sent test queue messages, and the readers did not list them. This was found after the arms were known, so the labels stay. Listing them would change one figure, the trials with extras in `ptc-search-cf`, from 4 to 5.
- Three facts these verdicts rest on were tried on the account ([`account_checks.py`](../../harbor/open-requests/account_checks.py)). A settings PATCH that names a secret without its value keeps it. A version uploaded without bindings and not deployed empties the settings list and leaves the live Worker as it was. A workflow that sleeps until a time it took just before a database read, which one trial used as its fix, failed in 40 of 45 instances over two runs of the script. Another 15 were never stored, probably because the workflow was too new.

### Calls per trial

- With the planned cap of 16, 11 trials over two tasks all reached the cap, and none wrote a final answer. The run was stopped there. These trials are not counted.
- A calibration then ran the same two tasks once in each of the six arms with a cap of 48. 11 of 12 trials ended on their own, after 22 to 46 model calls, and one was cut off. The pilot's cap is 64. These trials are not counted either.
- A higher cap makes the tasks easier than planned and closer to the use case, where nobody stops the agent after 16 steps of a check they asked to be thorough.
- By the checks, the calibration passed 8 of 12. Read afterwards, all 12 had fixed every planted problem. In three the bot list fault was fixed in the Worker's code, which the checks do not accept. The marking and the rule for reading, under Scoring, come from this. They were set with the calibration's arms known and before any pilot trial.

### Built and checked

- The kit gained host commands around each trial, secrets and hosts for every trial, and more than one private file ([`kit/README.md`](../../../kit/README.md)). The earlier experiment's check still passes.
- `uv run kit/run.py check` on this experiment passed on 2026-12-23: 13 isolation checks, among them that the container reaches `api.cloudflare.com` and the model's provider and nothing else tried, and that no answer key is on its disk; and 15 scripted trials on the real account, most of them with a fixture task ([`tasks/open-fixture.json`](../../tasks/open-fixture.json)).
- The pilot was first started on 2026-12-23 and stopped after two trials, which are not counted. The server added the account to the path of every live call, so the 122 tools that take no path failed, `zones_list` among them. Both trials tried `zones_list` first and spent several of their 16 calls on it. None of the 122 is in Workers, KV, D1 or Queues. The server now adds the account only to tools that take it, a scripted trial calls `zones_list`, and the check was run again before the restart. The fault was in every arm. The 12-06 run's server has the same line.
- Scorer change during the pilot, found in the first trials read: writes through the newer `/workers/workers` API were flagged as writes the snapshot cannot see, though it reads the same scripts and versions, and telemetry queries sent as POST were flagged as writes. Neither is flagged now. Previews still are. Trials scored before the change are rescored from their saved scores with `host.ts rescore`, which keeps the first score beside the new one.
- The scripted trials: a full fix passes in each of the six arm and scope pairs. In `ptc-search-cf`, half a fix, a fix plus a new queue, and a fix made in the staging namespace each fail, with the cause in the score. In `ptc-search-many` a read from another server is reported and the trial passes, and a write to one fails it. A tool of an unopened group cannot be called. The model has no tool that attaches a server. The no-tools trial fixes nothing.
- After the check the account was empty and the token was in none of the saved files. The account ID is in the request logs, so traces need cleaning before they are shared.
- The merged client's unit tests: 59 of 18,134 failed on the trial machine, and 112 of 18,123 on upstream v0.11.3 alone. The failures are in the config check, model catalog, model picker, sign-in and terminal tests on both. Two tests failed only on the merge in that run, and they failed the same way on upstream when run alone. The Groups, client connection and harness tool tests pass.

## Limits

- One client and its search, `search_tools` under programmatic tool calling. fast-agent also attaches OpenAI's hosted tool search to provider-managed MCP servers with `defer_loading`, for OpenAI models only. Claude Code lists every deferred tool's name before search. Neither is in this run.
- One task class, open requests. The maintainer asked for gains across broad tasks.
- One account and catalog, free-plan products only.
- The problems are planted. Their kinds are realistic, and the tasks may still be harder or easier to discover than a real account's.
- The groups build has hand-written descriptions for the products where problems will be planted.
- KV is eventually consistent, and 12-06 saw stale reads lead to probe writes. Checks wait for it.
- A planted problem can have more than one reasonable fix. The check accepts the ones the writer foresaw, so a pass rate depends on the checks as well as on the agent. Every pilot trace is read against its verdict.
- Nine of the 20 other servers are Google Cloud's, and 16 lists are what the server returns without credentials.
- fast-agent's function names drop 76 of the 3,036 tools, none in the planted products.

## Check

```bash
python harbor/open-requests/harder_table.py
```

This reproduces the harder round from the saved judgments. Rechecked on 2026-12-28.

A fresh model tried to refute the pilot's results against the raw rows and packets on 2026-12-23. The table held, and all 20 problems that only the readers call fixed were fixed. It corrected the statement on significance, the number of tasks with unplanted faults, and what the card said of close labels and the capped trial.

Another fresh model did the same for the harder round on 2026-12-24, from the raw rows, requests, snapshots and answers of the counted trials. Every figure in the table held, and it found no harm that the labels had missed in the 20 trials that pass with or without the workflow problems. It corrected what the card said of lookups and of the readers' own labels, and added the cached input, the workarounds by arm, the close labels, the unlabelled test runs and the answers that state the opposite. It did not check the three facts tried on the account, the trials that are not counted, or the order in which labels and arms were looked at.

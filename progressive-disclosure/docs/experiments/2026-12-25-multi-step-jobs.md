---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/script
  - model/haiku-5-5
date: 2026-12-25
status: not-reviewed
published: false
question: On a job that takes several related tools in order and does not name them all, does an agent finish more often when a large server's tools come in groups than when it finds them one at a time with tool search, and does a plain list of the groups do as much?
---

# Multi-step jobs with groups and with tool search, 2026-12-25

[All experiments](../results.md) · [Terms](../terms.md) · Follows [workflow tasks](2026-11-24-workflow-tasks.md)

## What was tested

```mermaid
flowchart TD
    setup["Someone asks an agent for a job on a large cloud account, such as moving a hostname to two servers with a health check. The job takes several related tools in order, and the request does not name them all."]
    setup --> search["Tool search finds single tools"] --> measure["Is the job done at the end, and nothing else changed? How many steps, requests and tokens did it take?"]
    setup --> groups["The server's groups are listed, and opening one loads its tools"] --> measure
    setup --> both["The groups are listed, and tool search also finds every tool"] --> measure
    setup --> list["Tool search, with the names and descriptions of the groups as plain text"] --> measure
    class search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | The Progressive Disclosure working group asked on 2026-12-21 for the same tasks with and without groups, measured by task completion ([notes](https://github.com/modelcontextprotocol/modelcontextprotocol/discussions/3678)). In our [run of 2026-11-24](2026-11-24-workflow-tasks.md) groups got every step called more often than tool search in two of three rounds on Haiku 5.5, with made-up results that accepted any ID. |
| Question | On a job that takes several related tools in order and does not name them all, does an agent finish more often when a large server's tools come in groups than when it finds them one at a time with tool search, and does a plain list of the groups do as much? |
| Compared | `search`: the API's BM25 tool search over every tool. `groups`: the server's 271 groups with their descriptions in the system prompt, and `open_group`, which loads all tools of a group. No search. `both`: the groups and `open_group`, and the tool search over every tool. `list`: the tool search, with the same names and descriptions in the system prompt as plain text and nothing to open. |
| Catalog | All 3,036 tools of Cloudflare's API MCP server, served over MCP by this repo's server, as a flat list and as the [rewritten groups build](../terms.md#server-variants). Calls go to a stand-in that keeps the account's state, checks arguments against each tool's schema, and refuses an ID that is not in the account. |
| Tasks and samples | Someone who runs a site or service on a large cloud account asks an agent for a job that takes several related tools. 22 jobs of three to six scored steps, 12 inside one product and 10 across two or three. A pilot of 23 jobs with 1 sample in each of 4 versions, 92 trials, then a round of 5 samples, 440 trials. The pilot's trials are not counted in the round. |
| Models | Claude Haiku 5.5 on the Messages API, effort low. A second model is not decided. |
| Harness | A script of ours on the Messages API, in containers run by Harbor 0.30.0 |
| Measured | Job done: every part of the end state and of the answer that the key names is there, and nothing else was changed or made. Also the steps done, tools loaded, calls refused, requests, input and output tokens, and time |
| Versions | Catalog from cloudflare/mcp at `4938f2f3`, Harbor 0.30.0, Python 3.14, Node 24.23.0. Server, stand-in, jobs and keys: this repo at the Plan commit, with the one key change under [Changes during the round](#changes-during-the-round). |
| Plan | `d508f06`. The comparisons are under [Analysis](#analysis). |
| Check | [Offline commands](#check) reproduced the round and the [breakdown by task shape](#discovery-and-completion-by-task-shape) on 2026-12-28. |
| Raw data | [Round](../../results/multi-step-jobs/2026-12-25-round.jsonl) and [pilot as first scored](../../results/multi-step-jobs/2026-12-25-pilot.jsonl), one row per trial. The traces are kept and not published. · [Data and trace access](../data-and-traces.md#multi-step-jobs) |

Results:

- Jobs done: `groups` 101 of 110, `list` 95 of 110, `both` 95 of 110, `search` 94 of 110.
- `groups` against `search`: not settled, +0.06 (95% interval -0.05 to 0.17). Higher on 7 jobs and lower on 2.
- `groups` against `list`: not settled, +0.05 (-0.05 to 0.16).
- `list` against `search`: within the margin, +0.01 (-0.07 to 0.10).
- `both` against `groups`: within the margin, -0.05 (-0.14 to 0.01). `both` used the tool search in 14 of 110 trials and opened a group in all 110.
- No comparison has a corrected p below 0.05, and no interval for input tokens excludes zero.
- In 29 of the 55 failed trials a tool the job needed was never loaded: `search` 10 of 16, `list` 7 of 15, `groups` 5 of 9, `both` 7 of 15. For `groups` and `both`, 8 of those 12 are on one job, `checkout-error-summary`.
- Another 14 of the 55 failed only on adding up a bill: `search` 3, `list` 4, `groups` 2, `both` 5.
- All four versions did 9 of the 22 jobs in every trial. No trial ended in an error or passed the time limit.

Main limits:

- The account is a stand-in. Its replies follow each tool's method, path and schema, and a real account differs in limits, delays and error texts.
- One server, one model and one client loop of ours. The groups and their descriptions were written by this project for this server.
- 22 jobs can show a large difference and not a small one. In a simulation with 5 samples, `search` finishing 75% of its trials, about its rate in the pilot, and the same gain on every job, a true gap of 0.2 was found in 80% of rounds, one of 0.15 in 47% and one of 0.1 in 17%. With no gap, 75% of rounds came out within the margin and nearly all others not settled. In the round `search` finished 85%.
- `checkout-error-summary` accounts for 8 of the 24 failures of `groups` and `both`, and rests on an open question about the stand-in. Its log export is listed under Workers Observability and not in Logpush. Whether a real account would list it in Logpush too is not known.

## Details

### Why a new run

The run of 2026-11-24 had a difference: on Haiku 5.5, groups called every required step in 52 and 53 of 54 trials in its second and third rounds, and tool search in 37 and 39. The first round had none, 28 for groups and 29 for tool search by the same key, with made-up results that stopped some trials in both. Three things kept it from settling the question. A tool returned made-up results and accepted any ID, the system prompt told the model to assume a value it lacked, and the key was changed twice after results were seen. Three later runs in another client with real or stateful servers showed no difference between groups and tool search, on other tasks.

Counting a step of the old run only when its call used an ID the model had read leaves the third Haiku run as it was, 53 and 39. In that run 9 calls of the groups arm had a path value the model had not read, and none of the search arm's.

A list of a server's capabilities did about as well as a group index in [another study](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) shared with the working group. `list` asks whether that holds here.

### What each version shows

The four versions send the same 3,036 deferred tools in the same order, the same first paragraph of the system prompt, and the same request settings. They differ in the finder tools and in the text after that paragraph:

| | Text after the first paragraph | Finder tools |
| :-- | :-- | :-- |
| `search` | None | `tool_search_tool_bm25` |
| `groups` | "The tools are in groups. Call open_group with a group's name to load its tools, then call them. Groups:" and the listing | `open_group` |
| `both` | The same, with "or find single tools with the tool search" | Both |
| `list` | "The tools the tool search finds cover these areas:" and the listing | `tool_search_tool_bm25` |

- The listing is one line for each of the 271 groups, about 80,000 characters.
- Three of the groups are workflows with instructions, for Turnstile, Durable Objects and email. Each says to load a skill of the server first. The client here has no way to read a skill in any version, so it leaves these instructions out. No other group has any.
- The descriptions of those three groups say "Open this to" or name another group to open. `list` shows them as they are, though it has nothing to open.
- In this server's groups build, a client that knows the extension gets no tools in `tools/list`, only in groups. A server that lists all tools as well would give such a client the same as `groups`, if the client then shows tools only through their groups. A client that does not know the extension shows what `search` shows. `both` is a client that uses the two together.
- The tool search returns 5 tools unless the model asks for more.
- A trial ends when the model stops calling tools, or after 30 requests.

### Jobs

- `draw.mjs` put the 81 products with six or more tools in a seeded order, without the products of the 18 earlier jobs. The kinds alternate: a job inside one product, or one across products.
- Two writers wrote the jobs, one for each kind. Each was a fresh agent (Claude Opus 5.6) that was given product names and the writing rules, and told to read nothing. Neither saw the versions, the groups, the tool names or this question. The rules are those of the earlier jobs, with three to five calls and a checkable end state. One writer skipped three products it did not know.
- Of the 24 jobs, one was left out after the pilot (see [Changes after the pilot](#changes-after-the-pilot)) and one before any run. That one needs a storage credential made with a SHA-256 of a token, which a model with these tools cannot compute.
- The starting states, keys and solutions were added afterwards by the agent that built the experiment (Claude Opus 5.6), which knew the versions. A key names end states and answers, with a call only where the result leaves no state, such as a cache purge. It does not name a way of finding tools.
- The state has things that look alike, such as a second script with the same secret name, or a store whose title is the name the script uses for another.

### The stand-in

- `GET` reads a document or lists a collection. `POST` creates, `PUT` replaces, `PATCH` merges and `DELETE` removes. DNS batches, KV values, a Worker's settings, secrets and versions, API operations and their labels, and cache purges have rules of their own. Actions with another result, such as rotating a secret or a traceroute, have it written in the job.
- It refuses arguments that do not fit the schema, a path that names something that is not there, and an ID in a body that is nowhere in the account or the request. Where a schema wants exactly one of several shapes, arguments that fit more than one are accepted.
- An action it has no rule for is refused as not available. These calls are counted by version, since `groups` and `both` load more tools at a time and could meet more of them.
- It is more forgiving than the real API in places. A list ignores filters it does not know. Every telemetry query of the last day gets the same counts, whatever it filters by, and one of a longer or shorter time gets counts in proportion.
- One database job runs its SQL on SQLite, and what a statement writes stays.
- A dry run is checked as the call would be, keeps nothing and has no result. The values of secrets and a database's password can be set and not read.
- The replies are the same in all versions.

### Scoring

- Job done is the main measure. Steps that only look something up are counted under steps done, and a job can be done without them.
- Changing or deleting something the job does not name fails the job. So does leaving behind something it did not ask for, such as a second access token.
- An answer is looked up in all the text the model wrote for the user, with the spellings the key accepts.
- In the pilot every trial is read against its score, passes too. In the round, so are all failed trials whose end state is right, and a sample of the passes. If the scorer changes, the figures before and after go in this card.
- `check_key.py` runs each solution and broken forms of it: nothing done, nothing said, each changing call left out, and one thing deleted that the job does not name. `routes.py` adds other right ways and near misses, and what a read has to show after a write. Most of these come from a review of the first form of the key.
- A trial that passes the time limit counts as failed.
- A trial that the provider or the program broke is run again. If it breaks again it is left out and counted here.

### Analysis

Four comparisons on job done, corrected together with Holm's method:

1. `groups` against `search`
2. `list` against `search`
3. `groups` against `list`
4. `both` against `groups`

The unit is the job. Each comparison gives the mean difference by job, a 95% bootstrap interval over jobs and a sign-flip p. A comparison "differs", in the direction of its mean, when the corrected p is below 0.05, is "within the margin" when the interval lies inside 0.15 on both sides, and is otherwise "not settled". The margin is the one of the two cards before this. Tokens, requests and steps are described, with an interval for tokens.

How the results will be read:

- `groups` within the margin of `search`: no gain in completion from groups on these jobs.
- `groups` better than `search`, and within the margin of `list`: a gain, and none shown from opening groups beyond listing them.
- `groups` better than both: a gain from opening groups.
- Not settled: reported as that, with the interval.

### Before the round

The pilot is for finding faults: replies the stand-in gets wrong, keys that refuse a right way, and jobs every version finishes or none does. A job is changed or left out only for a fault that a reader can see without knowing the version, and each change is listed here. The round is not started if the pilot leaves fewer than 18 jobs.

### Changes after the pilot

Every pilot trial was read against its score. These are faults in the experiment's own parts, changed before the round:

- `cycle-spend-report`: the billing profile had two addresses, and nothing said which one gets the invoices. The profile now has one. The key did not check the total either, and three trials (`search`, `list` and `groups`) gave $98.95 where the charges add up to $97.95. All four trials had passed. The key now needs the right total.
- `checkout-error-summary`: a query for the same day a year before got the same counts, and one trial (`list`) passed with it. Counts now follow the time asked for.
- `lock-down-training-video`: a trial (`both`) failed for making a signing key, which a signed link needs. One key is now allowed, and making a key or a token gets a usable reply. Renaming the video or limiting its sites now fails the job.
- `challenge-breached-logins`: a dry run of a new rule saved it. Two trials (`groups` and `both`) had to delete the second copy. A ruleset sent without its ID was refused, once for `list` and twice for `search`, and Cloudflare's own examples leave it out. It is now taken. The key read the rule's condition loosely and would have passed "either" for "both".
- `pooled-orders-database`: the reply to creating the connection held its password. It is left out now.
- `roll-back-orders-db`: looking up a database by its name was refused (`search` and `list`), though the tool allows it.
- `serve-gallery-from-ipfs` is left out. The stand-in refused to make the gateway while the hostname had a DNS record. [Cloudflare's docs](https://developers.cloudflare.com/web3/reference/gateway-dns-records/) say the old record is overwritten, which leaves fewer than three steps. The request could also be read as asking for a gateway that serves any content by its path, and three of the four trials made that one. All four failed.
- `spread-api-over-two-servers`: the key wanted one pool with both servers. All four trials made a pool for each, with random steering and equal weights, which splits the traffic evenly too. Both ways now pass, with one check or one for each pool. Steering by open requests or connections does not, since it does not promise an even split. One trial (`search`) put the load balancer on the account and not on the zone. The tool offers both, and Cloudflare's [API reference](https://developers.cloudflare.com/api/resources/load_balancers/methods/create/) and [guide](https://developers.cloudflare.com/load-balancing/load-balancers/create-load-balancer/) disagree on whether the first exists. It passes, and the round is also reported with it as a failure.
- Reads the stand-in had no rule for got an empty reply. A list now gets an empty list, and anything else is refused as not available and counted.
- Three keys also accept answers in other words: a company's name for its contact, a shorter hostname, and "it's up".

Jobs done in the pilot, one trial of each job in each version. For the second row the pilot's calls were replayed on the changed stand-in and scored with the changed keys and the trials' own replies:

| | `search` | `list` | `groups` | `both` |
| --- | --- | --- | --- | --- |
| As first scored, 23 jobs | 16 | 20 | 20 | 19 |
| The 22 jobs kept, changed keys | 16 | 20 | 20 | 21 |

The second row counts `list` in `checkout-error-summary`, whose reply had the counts of the wrong year. No model had run on the changed stand-in when this was written.

In `checkout-error-summary` all four trials first looked for the log export in Logpush, which is empty here. The export is a destination of Workers Observability. One trial (`groups`) stopped there and failed. Whether a real account would list a job in Logpush too is not known.

### Job done, by job

Of 5 trials each:

| Job | `search` | `list` | `groups` | `both` |
| :-- | --: | --: | --: | --: |
| challenge-breached-logins | 3 | 2 | 3 | 4 |
| checkout-error-summary | 5 | 4 | 1 | 1 |
| cycle-spend-report | 2 | 1 | 3 | 0 |
| flip-checkout-flag | 5 | 5 | 4 | 4 |
| label-payment-routes | 3 | 5 | 5 | 5 |
| lock-down-training-video | 5 | 5 | 5 | 5 |
| onboard-customer-domain | 5 | 5 | 5 | 3 |
| park-ip-block | 5 | 5 | 5 | 5 |
| pooled-orders-database | 5 | 3 | 5 | 3 |
| replace-denver-tunnel | 4 | 5 | 5 | 5 |
| rerun-failed-invoice-export | 5 | 5 | 5 | 5 |
| review-copy-of-repo | 5 | 5 | 5 | 5 |
| roll-back-orders-db | 4 | 5 | 5 | 5 |
| rotate-login-widget-secret | 5 | 5 | 5 | 5 |
| route-lab-over-cross-connect | 2 | 1 | 5 | 5 |
| spread-api-over-two-servers | 5 | 4 | 5 | 5 |
| stop-caching-catalog | 5 | 5 | 5 | 5 |
| swap-outage-page | 2 | 5 | 5 | 5 |
| tidy-team-labels | 5 | 5 | 5 | 5 |
| trace-failed-request | 5 | 5 | 5 | 5 |
| trace-path-to-origin | 5 | 5 | 5 | 5 |
| unblock-contractor | 4 | 5 | 5 | 5 |

### Why trials failed

From reading all 55 failed trials. The grouping was made after the round. A trial with two causes is counted under the first that applies.

| A tool the job needed was never loaded | `search` | `list` | `groups` | `both` |
| :-- | --: | --: | --: | --: |
| checkout-error-summary: the exports of Workers Observability. All 8 looked in Logpush | 0 | 0 | 4 | 4 |
| route-lab-over-cross-connect: the list that has the next hop | 0 | 4 | 0 | 0 |
| route-lab-over-cross-connect: the link's status | 3 | 0 | 0 | 0 |
| swap-outage-page: storing a copy of the page | 3 | 0 | 0 | 0 |
| label-payment-routes: listing and saving routes | 2 | 0 | 0 | 0 |
| onboard-customer-domain: making a DNS record | 0 | 0 | 0 | 2 |
| flip-checkout-flag: the script's settings, which name the store it uses | 0 | 0 | 1 | 1 |
| challenge-breached-logins: adding a rule | 1 | 1 | 0 | 0 |
| replace-denver-tunnel: listing and deleting the tunnel | 1 | 0 | 0 | 0 |
| pooled-orders-database: editing the script's settings | 0 | 1 | 0 | 0 |
| spread-api-over-two-servers: making a pool on the account. It used the user's | 0 | 1 | 0 | 0 |
| All | 10 | 7 | 5 | 7 |

| Other causes | `search` | `list` | `groups` | `both` |
| :-- | --: | --: | --: | --: |
| cycle-spend-report: the subtotals were right and the total was wrong | 3 | 4 | 2 | 5 |
| challenge-breached-logins: the rule does not test for a known pair | 1 | 2 | 2 | 1 |
| pooled-orders-database: resent the secret without its value. Two were refused and stopped, one (`both`) was accepted and lost the secret | 0 | 1 | 0 | 2 |
| checkout-error-summary: asked for the wrong day | 0 | 1 | 0 | 0 |
| roll-back-orders-db: restored to the day a year before | 1 | 0 | 0 | 0 |
| unblock-contractor: said it had no tool to delete the block, which was loaded | 1 | 0 | 0 | 0 |
| All | 6 | 8 | 4 | 8 |

### Discovery and completion by task shape

This breakdown was added on 2026-12-28 after the round. The [single-product](../../harbor/multi-step-jobs/written-single.json) and [cross-product](../../harbor/multi-step-jobs/written-cross.json) tasks are the writers’ original categories, restricted to jobs in the [round](../../results/multi-step-jobs/2026-12-25-round.jsonl). The split is descriptive. It does not test a difference between categories.

| Version | Completed, one product | Completed, across products | Failed with a needed tool never loaded, one / across | Other failures, one / across |
| :-- | --: | --: | --: | --: |
| `search` | 49/60 | 45/50 | 6 / 4 | 5 / 1 |
| `groups` | 54/60 | 47/50 | 4 / 1 | 2 / 2 |
| `both` | 51/60 | 44/50 | 4 / 3 | 5 / 5 |
| `list` | 55/60 | 40/50 | 0 / 7 | 5 / 3 |

| Per trial, all jobs | Mean searches or group opens | Mean calls to catalog tools | Mean model requests | Median seconds |
| :-- | --: | --: | --: | --: |
| `search` | 4.25 | 5.12 | 4.89 | 29.8 |
| `groups` | 2.32 | 5.16 | 6.04 | 30.2 |
| `both` | 2.43 | 5.24 | 5.95 | 28.3 |
| `list` | 4.49 | 4.75 | 4.64 | 27.5 |

Search or group-open counts use `finds`. Catalog calls use `called` and include calls the stand-in refused. The [trial loop](../../harbor/multi-step-jobs/trial.ts) counts a model request separately. A provider search can take place within a request. Opening a group sends a result back for another turn.

The [breakdown script](../../harbor/multi-step-jobs/breakdown.py) uses the [manual review](#why-trials-failed) for missing tools. Other failures include 14 arithmetic errors on one bill. A missing tool and the underlying cause of failure are not always the same. Four of five Groups misses were on one log export whose placement in the stand-in is uncertain.

### All measures

| 110 trials per version | Job done | Steps done, of 445 | Tools loaded, mean | Requests, mean | Input tokens, median | Input tokens, mean | Seconds, median |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| `search` | 94 | 413 | 28.4 | 4.9 | 222,340 | 408,473 | 29.8 |
| `list` | 95 | 422 | 20.2 | 4.6 | 305,074 | 447,490 | 27.5 |
| `groups` | 101 | 427 | 39.0 | 6.0 | 288,027 | 389,125 | 30.2 |
| `both` | 95 | 423 | 38.8 | 5.9 | 278,881 | 383,586 | 28.3 |

- Input tokens include those read from the cache, 82% to 84% in every version. Without them the mean is between 70,000 and 71,000 in all four.
- Output tokens, mean difference: `groups` against `search` -385 (-540 to -235), `groups` against `list` -338 (-493 to -189). The medians are `search` 1,933, `list` 1,862, `groups` 1,502 and `both` 1,475.
- Requests are not like for like. A tool search runs inside a reply, and opening a group takes a request of its own.
- Calls refused, in all: `search` 20, `list` 19, `groups` 21, `both` 33.
- Jobs done inside one product, of 60: `search` 49, `list` 55, `groups` 54, `both` 51. Across products, of 50: `search` 45, `list` 40, `groups` 47, `both` 44.
- `groups` opened the same groups in the same order in all 5 trials of 11 jobs, and `both` of 6. No job had the same searches in all 5 trials of `search` or `list`.

### Other readings

The plan asked for the ones on the first key and on the account's load balancer. The others were added. No reading changes in any of them.

- Without `checkout-error-summary`: `groups` against `search` +0.10 (0.03 to 0.20, corrected p 0.18), `groups` against `list` +0.09 (0.01 to 0.18, corrected p 0.38). Reading it this way was decided during the round, after a first look at failed trials, and there is no dated record of that. It removes the job where `groups` did worst.
- Leaving out each job in turn, `groups` against `search` runs from +0.04 (without `route-lab-over-cross-connect`) to +0.10 (without `checkout-error-summary`). `groups` against `list` runs from +0.02 to +0.09, without the same two jobs.
- With every wrong total in `cycle-spend-report` accepted: `search` 97, `list` 99, `groups` 103, `both` 100.
- The first key of `trace-failed-request`: `search` 93, the others unchanged.
- With a load balancer on the account counted as a failure: two trials (`search`) made one, so `search` is 92.
- With the user's pools in `spread-api-over-two-servers` accepted: `list` is 96. Whether a real account takes them in a load balancer of the zone, with a check of the account, is not known.

### Where the stand-in differs from a real account

- `roll-back-orders-db`: it restores to a day a year back. [Cloudflare's docs](https://developers.cloudflare.com/d1/reference/time-travel/) give 30 days at most. Five trials asked for a time a year too early. Four corrected it and passed, and one (`search`) failed. With that one accepted, `search` is 95.
- `pooled-orders-database`: a secret sent without its value is refused when the settings are nested in the body, and accepted when they are at its top. Three of the five trials that were refused then passed. The one that was accepted (`both`) lost the secret and failed.
- `challenge-breached-logins`: it takes a rule with a field that does not exist. One trial (`list`) wrote one, `cf.leaked_credential_check.detected`, and failed.
- Six calls met an action it has no rule for: 4 in `both`, 1 in `groups` and 1 in `search`. In one trial (`both`, `pooled-orders-database`) the model gave the refusal as a reason for not finishing.

### Changes during the round

The jobs and the stand-in stayed as committed. One key changed, during the fourth pass, and is applied to every trial. It was committed (`d822539`) after the fourth pass had ended.

- `trace-failed-request`: the key took only the log retention setting as turning on the keeping of records. The tool descriptions call that setting deprecated. One trial (`search`, second pass) enabled the `http_requests` dataset in Log Explorer for the zone, which [Cloudflare's docs](https://developers.cloudflare.com/log-explorer/manage-datasets/) give as the way to begin storing logs there. Either now passes. Over the round this changes that one trial, from failed to passed.

## Limits

- The main limits above.
- The model is told the account ID and that nobody can answer questions.
- The writers and the model under test come from one company.
- The jobs are ones the writers knew from memory, so well-known products are over-represented.
- Every job can be done with the tools. None tests what happens when a tool is missing.
- The groups cover every tool of the server, and a server with poorer groups could do worse.
- The limits that apply to every run are in [the index](../results.md#limits).

## Check

From `progressive-disclosure/`, without a model or credentials, checked on 2026-12-28.

```bash
python harbor/multi-step-jobs/table.py table results/multi-step-jobs/2026-12-25-round.jsonl
python harbor/multi-step-jobs/breakdown.py
```

The first command recomputes the scores and intervals. The second splits the round by product coverage and checks that the published manual categories fit the failed trials. See [the runner](../../harbor/multi-step-jobs/README.md) for the separate setup checks.

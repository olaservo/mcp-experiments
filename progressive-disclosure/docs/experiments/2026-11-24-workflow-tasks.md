---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/script
  - model/haiku-5-5
  - model/opus-5-5
date: 2026-11-24
status: not-reviewed
published: false
question: On a job of three or four calls, does tool search or a group listing get more of the steps done? Why did searches for a list or lookup tool come back without one?
---

# Workflow tasks, search against groups, 2026-11-24

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["Give a model 18 jobs that each need three or four tool calls."]
    setup --> search["The API's BM25 tool search finds and loads matching tools"] --> measure["Count required steps called, including prerequisite lookups the request leaves implicit."]
    setup --> groups["The prompt lists 271 groups, and open_group loads a group's tools"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | On a job of three or four calls, does tool search or a group listing get more of the steps done? Why did searches for a list or lookup tool come back without one? |
| Compared | Both arms send every tool to the Messages API with `defer_loading`, so schemas stay out of the prompt until loaded. Search arm: the API's BM25 tool search tool finds and loads tools, and the model sees nothing about them first. Groups arm: the system prompt lists the 271 groups of the [rewritten build](../terms.md#server-variants) (`opt2-rec`), with task-vocabulary descriptions, and a client tool `open_group` loads a group's tools. Also a tally and a 20-query probe of what the search returned. |
| Catalog | All 3,036 tools from 136 products of Cloudflare's API MCP server. No skills. Nothing is executed: each call gets a made-up result. From the second run, results are written per task, with the IDs later steps need. |
| Tasks and samples | 18 jobs of three or four calls by Fable 5.2 and Gemini 3.6 Flash, 8 inside one product and 10 across products. 3 samples each, 54 trials per arm in each run. |
| Models | Haiku 5.5 in three runs, Opus 5.5 in one, effort low |
| Harness | This repo's `scripts/workflow-run.ts`, which calls the Messages API |
| Measured | Required steps called: steps the job cannot be done without, scored by a [key](../terms.md#messages-api-runs) of the tools that count for each step. Stated steps are named in the task. Unsaid ones, such as looking up a zone's ID, are not. Also tools loaded, input tokens, kinds of tool returned. |
| Versions | First run committed in `18b4eb6`. Second Haiku run `5ca4ee2`, Opus `17810e6`, tally and probe `c5302a4`, third Haiku run `3aca16a`. |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/workflow-run.ts --replay <search jsonl> <groups jsonl>` and `npx tsx scripts/search-returned.ts <search jsonl files>`, no model called. Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [`results/workflow/`](../results-files.md#resultsworkflow), [`results/search/`](../results-files.md#resultssearch) |

Results:

- Under the key as last revised, required steps called, search and groups, of 210: Haiku's second run 182 and 208, Opus 206 and 210, Haiku's third run 187 and 209.
- Third Haiku run: every step called in 39 and 53 of 54 trials. Median input tokens per trial 146,310 and 340,221.

Main limits:

- Two models from one vendor, one vendor's search, one catalog. Samples of a task mostly agree, so the sample is 18 tasks.
- The key was written by one person and revised after seeing results, twice. Each revision accepted more calls, made more often in the search arm.
- A made-up result accepts any ID, so a call with an invented ID counts as done.

## Details

A first run of jobs that take three or four calls, on the Messages API with all 3,036 tools sent with `defer_loading`. `scripts/workflow-run.ts` has two arms. In `search` the model has the BM25 tool search tool and sees nothing about the tools first. In `groups` the system prompt lists the 271 groups of the rewritten build with their descriptions, about 80,000 characters, and a client tool `open_group` answers with `tool_reference` blocks for the group's tools. A trial runs until the model stops or has made 14 requests. Nothing is executed: a call gets a made-up result.

The tasks were written by `scripts/write-tasks.ts --set workflow`. Fable 5.2 and Gemini 3.6 Flash each wrote ten jobs, each from one product name: five inside that product and five that also need one or two other products of the writer's choice. The prompt asks for the outcome wanted and for at least one needed step the task does not mention. Gemini skipped four products. `scripts/workflow-answers.ts` holds the key, written before the run: for each step, the catalog tools that do it, chosen with the writer's step list in view. Two tasks were dropped because the catalog has no tool for steps the writer assumed. That leaves 18 tasks, 8 inside one product and 10 across products, with 65 required steps of which 20 are unsaid.

Haiku 5.5 at effort low, three samples per task, 54 trials per arm, no errors, none stopped at the request limit.

| | Search | Groups |
| :-- | --: | --: |
| Required steps with a fitting tool loaded | 167 of 195 | 191 of 195 |
| Unsaid steps with a fitting tool loaded | 45 of 60 | 59 of 60 |
| Required steps called | 151 of 195 | 159 of 195 |
| Trials with every required step called | 20 of 54 | 24 of 54 |
| Steps called, tasks inside one product | 82 of 93 | 80 of 93 |
| Steps called, tasks across products | 69 of 102 | 79 of 102 |
| Searches or opens per trial | 4.1 | 2.3 |
| Tools loaded per trial | 26.0 | 38.3 |
| Tools loaded and never called | 21.9 | 33.7 |
| Requests per trial | 4.6 | 6.2 |
| Median input tokens per trial | 139,275 | 326,031 |

- By task, search had fewer steps with a fitting tool loaded than groups on nine tasks and the same number on nine.
- Six steps had no fitting tool loaded in any of the three search trials: finding the old sending subdomain, finding the other account, finding the script that owns a namespace, reading the script's bindings on the container task, and reading a script's bindings before adding one, on two tasks. Five of the six are unsaid steps. The groups arm had no fitting tool loaded for the container task's bindings read either.
- On the container task search had a fitting tool loaded for 3 of 12 steps and groups for 9.
- Four steps were loaded and not called in any trial of either arm: the rollback, replacing the DNS record, and blocking the address on two tasks. In those trials the model said the made-up results lacked what the step needed: a scan report with no address, a deployment list whose one item was not a deployment, a get that returned a different ID from the list.
- The search arm used 13.2 million input tokens and the groups arm 19.2 million, of which 10.2 and 16.8 million were cache reads.

## Second run, with a result written for each task

The key was revised after the first run. Each task now has a `world` in `scripts/workflow-answers.ts`: the result returned for each tool the task is expected to touch, with the same ID in a list and a get and the fields a later step needs. The steps changed in three ways, by one rule read from the tools' schemas: a lookup is required when a later tool's path takes an ID the task does not give.

- The tools after a named-resource lookup take IDs (`subdomain_id`, `deployment_id`, `policy_id`, `dns_record_id`, `connector_id`, `organization_id`, `app_id`, `rule_id`), so those lookups stay required.
- Zone lookups are required on the seven tasks with a zone-scoped tool. The run gives no zone ID.
- The two abuse report steps are one, since the get takes the public report ID.
- The read before the vector index binding is optional, since that task does not ask to keep the bindings.

The key has 70 required steps, 25 unsaid. Haiku 5.5, three samples, 54 trials per arm, no errors, none stopped at the request limit.

| | Search | Groups |
| :-- | --: | --: |
| Required steps called | 178 of 210 | 207 of 210 |
| Trials with every required step called | 33 of 54 | 51 of 54 |
| Stated steps called | 118 of 135 | 132 of 135 |
| Unsaid steps called | 60 of 75 | 75 of 75 |
| Steps with a fitting tool loaded, tasks inside one product | 94 of 102 | 102 of 102 |
| Steps with a fitting tool loaded, tasks across products | 92 of 108 | 107 of 108 |
| Searches or opens per trial | 4.0 | 2.4 |
| Tools loaded per trial | 25.6 | 43.2 |
| Tools loaded and never called | 21.6 | 38.7 |
| Requests per trial | 4.4 | 5.8 |
| Median input tokens per trial | 133,230 | 335,988 |

- The four steps that neither arm called in the first run were called in every trial of both arms, except the rollback in one search trial.
- By task, search called fewer required steps than groups on 11 tasks, the same number on 6 and more on 1.
- Three unsaid lookups had no fitting tool loaded in any search trial: the old sending subdomain, the other account, and the script that owns the namespace. The alert policy lookup had none in two of three.
- The search arm used 14.5 million input tokens and the groups arm 18.7 million, of which 11.4 and 15.9 million were cache reads.

## Opus on the second key

Opus 5.5 at effort low, the same 18 tasks, key and results, three samples, 54 trials per arm, no errors, none stopped at the request limit.

| | Search | Groups |
| :-- | --: | --: |
| Required steps called | 201 of 210 | 210 of 210 |
| Trials with every required step called | 47 of 54 | 54 of 54 |
| Stated steps called | 129 of 135 | 135 of 135 |
| Unsaid steps called | 72 of 75 | 75 of 75 |
| Steps with a fitting tool loaded, tasks inside one product | 101 of 102 | 102 of 102 |
| Steps with a fitting tool loaded, tasks across products | 105 of 108 | 108 of 108 |
| Searches or opens per trial | 4.9 | 2.3 |
| Tools loaded per trial | 20.1 | 42.2 |
| Tools loaded and never called | 16.0 | 38.0 |
| Requests per trial | 4.4 | 4.9 |
| Median input tokens per trial | 90,046 | 287,834 |
| Mean input tokens per trial | 291,563 | 286,606 |

- By task, search called fewer required steps than groups on 5 tasks and the same number on 13. Four of the five are tasks across products.
- Search's nine missed steps: the other account and the share on the ruleset task in two trials each, starting the scan in two, and one each of adding a secret, reading the monitoring configuration and adding the vector index binding. Five of the nine had a fitting tool loaded.

## What the misses are, from a review of the trial rows

A second reader went through the rows of the second run and the Opus run on 2026-11-24, and the points below were checked again against the files. They replace an earlier reading in this section, that search missed steps because the model did not search for them.

- Haiku's search arm missed 17 stated steps and 15 unsaid ones. The gap is not particular to unsaid steps.
- In 13 of the 15 unsaid misses the model did search for the lookup and no fitting tool came back. Its queries include "list zones by domain name", "list accounts memberships", "list notification policies alerting" and "Durable Objects namespaces list objects count". Of the other two, one trial made no such query and one had the tool loaded.
- So on Haiku the search arm's misses are mostly searches for a list or lookup tool that did not return one. After such a miss the model usually stopped, said so, or took another route.
- Some misses are the key's or the made-up results' doing. On the subdomain task the model found the old subdomain with `emailSending_subdomains_get` and `_preview`, which the key does not accept for the lookup. On the ruleset task it called `user_memberships_list` and `organization_list`, and the made-up results returned nothing for either. The reviewer puts about 8 of Haiku's 32 search misses in this class.
- Opus's search arm missed nine steps and most are of that class. Four are the ruleset task, where the routes it tried returned nothing and it declined to create a share with an unknown account. Two are `urlScanner_scans_bulkCreate` used to start the scan, and one is a binding added with `workers_legacy_scripts_versions_create`. The key of the time accepted neither. One is the secret set through the settings edit. One, the monitoring configuration read, is a step not done. The run does not show a gap between the arms on Opus.
- One groups miss on Haiku is the runner's: a trial stopped at `max_tokens` and was not continued.
- The rows hold tool names and not the arguments, so they do not show what a call passed as an ID.

## Input tokens in the second run and the Opus run

The median and the mean give different answers on how many input tokens groups take.

| | Haiku, search | Haiku, groups | Opus, search | Opus, groups |
| :-- | --: | --: | --: | --: |
| Median per trial | 133,230 | 335,988 | 90,046 | 287,834 |
| Mean per trial | 267,777 | 345,454 | 291,563 | 286,606 |
| 90th percentile | 536,010 | 481,568 | 832,637 | 393,750 |
| Largest trial | 1,602,298 | 1,052,796 | 2,691,800 | 578,164 |
| Share of the arm's tokens in its five largest trials | 0.42 | 0.20 | 0.55 | 0.16 |

- A groups trial pays for the group listing on every request, about 80,000 characters, so its trials sit close together.
- A search trial is small unless a search returns tools with large schemas. Opus's three trials on the container task took 1.7, 2.2 and 2.7 million input tokens in four requests each.
- In total the groups arm used 1.29 times the search arm's input tokens on Haiku and 0.98 times on Opus.
- That near-parity rests on one task. Without the container task the groups arm used 1.73 times the search arm's input tokens on Haiku and 1.55 times on Opus.
- Tokens that were not cache reads were lower for groups on both models: 2.72 million against 3.05 million on Haiku, and 1.98 million against 2.54 million on Opus.
- Opus's search arm was billed about 1.2 times its groups arm, read from the account balance before and after each.

## Third Haiku run, with call arguments recorded, 2026-11-25

The key was revised a second time from the calls made in trials that missed a step. A settings edit or a version upload now counts for adding a binding or a secret, `urlScanner_scans_bulkCreate` for starting the scan, `emailRouting_settings_apply` and `_update` for turning forwarding on, and `user_memberships_list` for finding the other account. The made-up results now answer `organization_list`, `accounts_organizations_list` and `user_memberships_list` on the ruleset task. `emailSending_subdomains_get` is still not accepted as the subdomain lookup, since it takes a subdomain ID the task does not give. The runner now records each call's arguments, and sends a request again with a larger limit when it stops at `max_tokens`.

Under this key the earlier rows score 182 of 210 for Haiku's search arm and 208 for its groups arm, and 206 and 210 for Opus. Haiku was run again on both arms, 54 trials each, no errors.

| Arm | Every required step | Required steps | Stated | Unsaid | Median input tokens | Mean input tokens |
| :-- | --: | --: | --: | --: | --: | --: |
| Search | 39 of 54 | 187 of 210 | 123 of 135 | 64 of 75 | 146,310 | 277,372 |
| Groups | 53 of 54 | 209 of 210 | 134 of 135 | 75 of 75 | 340,221 | 364,628 |

- The search arm missed 23 steps in 15 trials. Five are on the container task in two trials, four on the subdomain task in three, three each on the notification policy task and the cache store task in one trial each, and the other eight are on seven tasks.
- The ruleset task was done in full in all three search trials. It was the task with a dead end in the made-up results.
- Groups used 1.31 times the input tokens of search in total, and 1.55 times with the container task left out.
- None of the search arm's 236 calls passed a path ID the model had not read in the task, the system prompt or an earlier result. Nine of the 269 calls in the groups arm did, in nine trials. The values are "PLACEHOLDER", "example-zone-id" and the like as a zone ID. In the trials read, the call was sent in the same request as `zones_list` and made again with the ID that came back.
- Five vector index trials still ended at `max_tokens` after the insert was called, with about 85,000 output tokens each. The runner then resent up to twice, at 16,000 and 64,000 tokens. It now resends once, at 16,000.
- The run took two attempts. The first attempt ran the search arm only and three of its trials ended in an SDK error, so it was run again.

## What the search returned, by kind of tool

`scripts/search-returned.ts` tallies the tools the API's search returned in the three search files: the held-out run of 2026-11-23, the second Haiku workflow run and the Opus workflow run. That is 228 trials, 694 queries and 4,237 returned tools, repeats counted. A tool's kind is the verb at the end of its name. No model is called.

| Kind | Share of catalog | Share of tools returned | Median characters of description and schema |
| :-- | --: | --: | --: |
| `_list` | 18% | 16% | 729 |
| `_get` | 24% | 19% | 499 |
| `_create` | 13% | 18% | 1,262 |
| `_update` | 11% | 16% | 1,370 |
| `_edit` | 4% | 8% | 1,375 |
| `_delete` | 13% | 10% | 556 |
| other | 17% | 13% | 1,014 |

- 283 of the 694 queries hold the word "list". 128 hold "create" and 61 hold "update".
- In the 12 trials whose every query says "list" and none says create, update or delete, the search returned 135 tools: 20 list tools, 12 get tools and 81 create, update, edit or delete tools.
- Where a create, update, edit or delete tool was returned and the same resource has a `_list` tool, the `_list` tool was returned nowhere in the trial in 636 of 850 cases. Where a `_list` tool was returned and the resource has a `_create` tool, the `_create` tool was returned nowhere in the trial in 261 of 390 cases.
- The returned tools have a median of 1,043 characters of description and schema. The catalog's median is 750.

`scripts/search-probe.ts` passes 20 fixed queries to the search one at a time on Haiku 5.5, with the whole catalog deferred, and records what each returns. Sixteen are queries the models wrote in the workflow runs when a lookup step was missed. Haiku passed every query word for word.

| Queries | Wanted tool | Returned for | Returned in its place |
| :-- | :-- | --: | :-- |
| 5 written by a model, about zones | `zones_list` | 2 of 5, at ranks 4 and 1 | `zones_create`, `workers_domains_list`, `accounts_subscriptions_get`, `customNameservers_get` |
| 3 written by a model, about accounts | `accounts_list` | 0 of 3 | `user_memberships_list`, `accounts_applications_list`, `tunnels_connections_list` |
| 3 written by a model, about notification policies | `alerting_policies_list` | 0 of 3 | `alerting_policies_test`, `_update` and `_create` in all three |
| 2 written by a model, about Durable Object namespaces | `durableObjects_namespaces_list` | 0 of 2 | `durableObjects_namespaces_objects_list`, `kv_namespaces_create`, `containers_applications_create` |
| 3 written by a model, about email sending subdomains | `emailSending_subdomains_list` | 0 of 3 | `emailSending_subdomains_create`, `_delete` and `_preview` in all three |
| "list zones" | `zones_list` | rank 4 | three `dns_` create and update tools above it |
| 3 tool names as the query | that tool | 3 of 3 | nothing: the search returned that one tool |

- Each query returned five tools, and a query that is a tool's name returned that tool alone. Five is the default when the model passes no `limit`, and the probe's instruction gave none. In the workflow runs Haiku passed `limit: 10` on some searches. See the 2026-11-26 run on descriptions below.
- "list email sending subdomains" returned four tools of that resource and not its list tool. `emailSending_subdomains_list` is the shortest of the resource's tools, 97 characters of description and 229 of schema, so its absence is not explained by longer tools holding more matching words. The 2026-11-26 run below shows the search does not split hyphenated words, so its "sending-enabled" does not match "sending". The `alerting_policies_create` and `_update` tools returned for the policy queries have about 9,700 characters of schema each, and `alerting_policies_list` has 238.
- The probe used 183,981 input tokens over 20 requests.

## Limits

- Two models from one vendor, one vendor's search, one catalog. Samples of a task mostly agree, so the sample is 18 tasks.
- Input tokens are summed over a trial's requests, cached or not, and most were cache reads. The comparison between arms depends on whether the mean or the median is taken.
- In the first run the made-up results stopped some trials. A list returned the resources the key said exist, whatever was listed, and a get returned a new ID. Its "called" counts are lowered by this in both arms. Its "loaded" counts are not.
- In every run a made-up result accepts any ID. A call made with an ID that was never looked up gets a success, where the API would return an error. The rows of the first two Haiku runs and the Opus run do not record call arguments, so how often this happened in them is not known. The third Haiku run records them. A call made with an invented ID counts as done, which favours whichever arm does it more.
- The check for a path value not read before compares text. It passes over `account_or_zone` and `ruleset_phase`, which take a fixed word, and it does not look at IDs in a request body.
- The key was written by one person and revised after the first run's results were seen, and again after the second run and the Opus run. Each revision accepted more calls, and the calls it accepted were made more often in the search arm. The second run's `world` results were written by the same person, from the tool names and descriptions and not from the API's response schemas.
- One writer step was left out because no tool lists organization roles.
- Three tasks have no unsaid required step, and Gemini's tasks tend to name each step. Two tasks across products cross only by a zone lookup, and one task inside a product spans four name prefixes.
- The writer chose the other products of a cross-product task, so that choice is not seeded. It is in `results/tasks/workflow/raw.jsonl` with each reply.
- Groups are built per product, and the tasks are drawn per product. The cross-product tasks are there for that reason.
- The groups arm puts every group description in the system prompt. Its input tokens include that listing on every request.
- A group's instructions are sent as text after the `open_group` result. Skills are not offered in either arm.
- The search returns five tools for a query unless the model passes `limit`. The runner did not record the limit. In the third Haiku run 118 of 215 searches are inferred to have used 10, from the 2026-11-26 replay. The tally of returned tools by kind is over trials, since the run files do not record which query returned which tool. The probe records that, for 20 queries on one day, one sample each.
- The API's ranking is not documented at the level of what text is indexed or how a tool name is split into words. The [2026-11-26 run](2026-11-26-search-splits-and-ranks.md) measures some of it.
- The 16 model-written probe queries were picked from trials where a lookup was missed. They are not a sample of all queries.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

`npx tsx scripts/workflow-run.ts --replay <search jsonl> <groups jsonl>` scores a run with the current key. `npx tsx scripts/search-returned.ts <search jsonl files>` tallies what the search returned. Neither calls a model. Files in [`results/workflow/`](../results-files.md#resultsworkflow).

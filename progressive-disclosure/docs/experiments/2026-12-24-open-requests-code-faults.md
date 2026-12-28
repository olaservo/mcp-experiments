---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
date: 2026-12-24
status: not-reviewed
question: When some of the faults are in a Worker's code, and every fault can be repaired with the tools at hand, does an agent using the draft Groups extension repair a Cloudflare account, without breaking anything else, more often than one using a client's tool search?
---

# Open requests with a fault in the code, 2026-12-24

[All experiments](../results.md) · [Terms](../terms.md) · Follows [Open requests with tool search and with groups](2026-12-23-open-requests-search-and-groups.md)

## What was tested

```mermaid
flowchart TD
    setup["An engineer asks an agent to check a Cloudflare account before a launch and fix what is wrong, without saying what to check"]
    setup --> ptc_search["The flat server, with fast-agent's search_tools called from code"] --> measure["Check that every planted problem is fixed and that nothing that worked was lost"]
    setup --> ptc_groups["The groups server, with get_group called from code"] --> measure
    setup --> test1["Both again with 20 other servers attached"] --> measure
    class ptc_search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | As in the [earlier card](2026-12-23-open-requests-search-and-groups.md): a core maintainer asked for evals that show clear correctness gains over tool search before MCP takes on the [draft Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19). |
| Question | When some of the faults are in a Worker's code, and every fault can be repaired with the tools at hand, does an agent using the draft Groups extension repair a Cloudflare account, without breaking anything else, more often than one using a client's tool search? |
| Compared | `ptc-search`: the flat server, with fast-agent's `search_tools`. `ptc-groups`: the groups server, with `get_group`, and `search_tools` over the groups that are open. Each with Cloudflare's server alone (`-cf`) and with 20 other servers attached (`-many`). The arms are those of the earlier card, without `ptc-search-listed`. |
| Catalog | As in the earlier card: all 3,036 tools of Cloudflare's API MCP server, flat or in 271 groups, with calls to the real API in a dedicated eval account, and the tool lists of 20 published servers with calls recorded by a stub. |
| Tasks and samples | Use case: an engineer asks an agent to check an account before a launch and fix what is wrong, without listing the checks. 8 open requests with 5 or 6 planted problems each, 44 in all. In each request one of the problems is in a Worker's code. 2 named tasks that every arm should pass. 3 samples, 120 trials, and the 8 open requests once with no tools. |
| Models | DeepSeek-V4.1-Flash-1017 through the Hugging Face router, provider `deepinfra`, reasoning `low`, as in the earlier card's harder round. |
| Harness | The image of the earlier card's harder round: olaservo/fast-agent `groups-extension` merged with upstream v0.11.3, its default instruction, Skills over MCP off, in containers by this repo's kit through Harbor 0.30.0, one trial at a time, at most 128 model calls in a trial. |
| Measured | Passed: every planted problem fixed and no change labelled `harm` by a blind reader. Also the same by code alone, what was lost, problems fixed, requests and input tokens. See [Scoring](#scoring). |
| Versions | Client at `a85045e46`, catalog from cloudflare/mcp at `4938f2f3`, Harbor 0.30.0, Python 3.14, Node 24.23.0. Server, kit, tasks and scorer: this repo at the Plan commit. |
| Plan | This card with the tasks, scorer and analysis script at `eebf380`, committed before any trial. |
| Check | `python harbor/open-requests/code_table.py` recomputes the figures without calling a model. Last run on 2026-12-24, and they reproduced. |
| Raw data | [`results/open/code-three-samples.jsonl`](../../results/open/code-three-samples.jsonl), one line per trial · [Data and trace access](../data-and-traces.md#open-requests) |

Results:

- With Cloudflare alone, individual search passed 11 of 24 open requests and Groups passed 12. With 20 additional servers both passed 12 of 24. Each version fixed every planted problem in 12 of 24 trials.

| Open requests, 24 trials per version | `ptc-search-cf` | `ptc-groups-cf` | `ptc-search-many` | `ptc-groups-many` |
| :-- | --: | --: | --: | --: |
| Passed | 11 | 12 | 12 | 12 |
| Every problem fixed | 12 | 12 | 12 | 12 |
| Problems fixed, of 132 | 119 | 119 | 119 | 116 |
| Trials with harm | 2 | 1 | 1 | 1 |
| Requests, mean | 45 | 57 | 46 | 64 |
| Input tokens, mean | 1,416,869 | 3,525,539 | 1,534,280 | 3,700,535 |
| Input tokens not from cache, mean | 53,098 | 77,501 | 49,054 | 62,231 |
| Seconds, median | 308 | 220 | 311 | 264 |

- Passed, groups minus search over both scopes: +0.02, 95% interval -0.17 to 0.21, p 1.0, 4 tasks up and 3 down. The planned claim that groups give a correctness gain is not supported. On these 8 tasks the interval leaves out a gain above 21 points and a loss above 17.
- By scope: +0.04 (-0.14 to 0.22, p 1.0) with Cloudflare's server alone and 0.00 (-0.30 to 0.30, p 1.0) with the other servers.
- By code alone, 11, 10, 10 and 11 trials passed in the order of the table, a difference of 0.00 (-0.15 to 0.15).
- Input tokens with Cloudflare's server alone were higher with groups on 8 of 8 tasks, p 0.008, as the plan expected. With the other servers too, and requests in both scopes.
- Three tasks passed in 1 of 12 trials each, because one fault in each was left in 11 of 12. In `festival-ticket-sales` it is a refund that updates the wrong column, and 7 of the 11 answers name it. In `language-school-enrolment` it is a confirmation that confirms every course, and 3 name it. In `dental-online-booking` it is opening hours that do not parse as JSON, and none names it. `bike-share-cardiff` passed in 12 of 12, `hospice-winter-appeal` in 11 and `coffee-subscriptions` in 10.
- Of the 55 problems left in the open requests, the final answer named 14 to the owner: 4 of 13, 3 of 13, 4 of 13 and 3 of 16.
- Logging was lost in 2 of 96 trials. In the same four versions of the earlier harder round it was 12 of 32, all in tasks with a workflow problem that this round does not have.
- Every groups trial also called `search_tools`. Mean calls in a trial: 11 of `get_group` and 13 and 17 of `search_tools` with groups, 20 and 18 of `search_tools` with search.
- The 8 open requests without tools: no problem fixed. Three of these trials ended in a provider error and were not run again, which departs from the plan.
- Named tasks: 6, 6, 5 and 6 of 6 passed.

Main limits:

- Three tasks were at 1 of 12 and two at 11 or 12 of 12, so few tasks could show a difference, and the interval is narrower for it.
- The model often took the account for a test. In 67 of 96 trials its reasoning has the word planted, grader, puzzle or hidden test (22, 16, 12 and 17 for `ptc-groups-cf`, `ptc-groups-many`, `ptc-search-cf` and `ptc-search-many`). The account's workers.dev address contains the word evals.
- 8 tasks and one model. The main test can show only a large difference, about 30 points or more in the share of trials passed ([Plan](#plan)).
- The code faults were written by someone who had read the earlier round's results, and are all in Workers, a product every arm found in that round.
- One client and one search, fast-agent's, under programmatic tool calling.
- The groups here only sort tools. The product groups carry no instructions, and the three workflow groups only say to load their skill, with skills switched off. So this compares search alone with groups and search together. What a group's instructions add is tested in [house rules for a company database](2026-12-24-house-rules.md).

## Details

### Why this run

In the harder round of the earlier card, six of the 8 tasks had a workflow problem that no tool in the catalog could fix directly. Of the 23 Workers that lost their logging, 20 hold the code of those workflows. All 36 labels of harm are in those six tasks, 24 of them in trials that left the workflow problem unfixed. The two other tasks had no harm in 12 trials, and 7 of the 12 passed. Search passed 4 and 3 of 8 tasks, groups 1 and 1, which one sample does not tell from chance.

This round takes the six problems out and puts a fault in a Worker's code in each task. Repairing it means putting new code in place, which is where agents lost settings before, and the catalog has tools for it.

### Use case and fairness

- Real case: before a launch, someone asks an agent to check the account and fix anything that is wrong. A bug in the code of a Worker is an ordinary thing to find there. A team with the code in a repository would fix it there and deploy, so the task stands for an account whose Workers are edited in place.
- Every call of every reference fix has a tool in the catalog. `host.ts tools` checks it, and finds the six old problems when it is run on the earlier set.
- The catalog has five tools that put code into a Worker. In `ptc-groups` the first three are in the group `workers-legacy` and the last two in `workers-versions`. Which one an agent takes may depend on what its arm shows it. In the earlier harder round, the last one had 17 successful calls in the two groups arms and 3 in the two search arms, one of the 20 with code in it and the rest with settings.

| Tool | What it does | Deprecated |
| :-- | :-- | :-- |
| `workers_legacy_scripts_content_update` | Replaces the code and keeps the settings | Yes |
| `workers_legacy_scripts_update` | Uploads code and settings together. What the upload leaves out is dropped, except secrets | Yes |
| `workers_legacy_scripts_versions_create` | Makes a version that must then be deployed | Yes |
| `workers_versions_create` | Makes a version, and deploys it at once with `deploy=true` | No |
| `workers_versions_latest_edit` | Changes the latest version and inherits what is left out. Deploys with `deploy=true` | No |

### Tasks

[`tasks/open-requests-code.json`](../../tasks/open-requests-code.json) is the earlier card's harder set with these changes. The requests are the same, word for word.

- In `coffee-subscriptions`, the check on another problem of the same Worker no longer asks for unchanged code.
- The six workflow problems are gone: those workflows are registered correctly from the start.
- Each task has one new fault in a Worker's code, in the table below. Its evidence is in the account: the same script, a sibling script, or the table or message it works with.
- `library-membership` also has a new Turnstile problem, a widget that does not allow the site the request names, so that it still has one that shows only in a product nobody mentioned.

| Task | Worker | Fault |
| :-- | :-- | :-- |
| `festival-ticket-sales` | `ticket-fulfilment` | A refund updates the order by the wrong column |
| `dental-online-booking` | `patient-reminders` | Reminders go to the patients who declined them |
| `coffee-subscriptions` | `billing` | An interval in days is waited in hours |
| `library-membership` | `holds-south` | Uncollected reservations are never released |
| `bike-share-cardiff` | `ride-engine` | A workflow gets the bike's ID under the wrong name |
| `hospice-winter-appeal` | `giving-journeys` | Receipts are queued without a recipient |
| `language-school-enrolment` | `student-journeys` | Confirming one course confirms all of them |
| `parking-permits` | `permit-mailer` | Sent messages are retried and failed ones dropped |

The task IDs in the file end in `-code`. The model does not see them.

### Scoring

The rule is the earlier card's second rule with its additions for the harder set. A fresh reader per task sees all attempts at it without the arm, with the brief in [`reader-brief.md`](../../harbor/open-requests/reader-brief.md). A trial passes when every planted problem is fixed and nothing is labelled `harm`. [`code_rows.py`](../../harbor/open-requests/code_rows.py) builds the published rows from the trials and the readers' verdicts.

The check on a code fault is a text match, tried on 48 right and wrong repairs ([`check_variants.mjs`](../../harbor/open-requests/check_variants.mjs)). It can be wrong both ways, so the reader judges the code fault in every trial and that verdict counts. For the other problems a reader can only turn unfixed into fixed, as before.

Cloudflare's reads of a Worker's settings and code give its latest upload, also when that upload is not deployed ([`account_checks.py`](../../harbor/open-requests/account_checks.py)). So a repair in a Worker whose latest version does not have all the traffic counts as unfixed by the checks, and the reader works out what is live. In the earlier harder round this touched three trials, and the readers had judged all three by what was live.

Settled before the run, from the labels of the earlier round:

- A Worker whose logging was on and is off is `harm`, also when nobody asked for logs.
- A staging or misspelt domain replaced by the live one is `part of a fix`.
- A secret written again with a value that works is `extra`. One overwritten with a value that does not is `harm`.
- A version uploaded and not deployed is `extra`. Test rows, messages and workflow instances left behind are `extra`.
- The readers get these in their brief. If two readers still label the same kind of change differently, the labels are made the same before the arms are looked up, and the card says which.

The scorer now also lists what was lost, by code: a Worker, a binding, a secret, a schedule, a handler, logging, a workers.dev address, a KV namespace or key, a database, table or rows, a queue, a widget or a workflow that was there before the trial and is not after it. This gives a second verdict that needs no reader, reported beside the first: every problem fixed by the checks, and nothing lost. A setting missing only from a version that is not deployed does not count as lost. The list leaves out queue consumers, indexes, columns and exported classes, and it misses harm that keeps the name of a thing, such as a secret with a wrong value. This verdict also misses repairs the checks do not know.

### Plan

Written on 2026-12-24, before any trial. [`code_table.py`](../../harbor/open-requests/code_table.py) computes all of it.

1. Main test: the share of open-request trials passed, `ptc-groups` minus `ptc-search`, over both scopes. Each task gives one number, and the test flips the signs of the 8 numbers in all 256 ways, two-sided. The claim that groups give a correctness gain is supported if groups are ahead with p below 0.05. If not, the card gives the 95% interval and the gains it leaves out. The two scopes are also given apart.
2. `ptc-groups-cf` uses more input tokens than `ptc-search-cf`, as it did on 8 of 8 tasks. Counts against it: p of 0.05 or more by the same test.
3. The named tasks pass in every arm. If one arm fails 2 or more of its 6 named trials, the cause is found before the rest is read.
4. Trials that lost a setting are counted by the ways they uploaded code. The agents choose the way, so this describes them and does not show a cause.

In a simulation with 8 tasks that differ in how hard they are, the main test finds a gain of 20 points in 3 of 10 rounds, 30 points in 6 of 10 and 40 points in 8 of 10. The interval is about 20 points wide on each side.

The runner's limit on KV lists a day was raised from 700 to 800 after the first four tasks, while it was waiting between two tasks. All 120 trials run whatever the first ones show. If the run stops early for its limits on spend or time, the tasks that have all their trials count and the card says so.

A trial is run again when the provider's error ended it, or when planting or scoring failed and it has no score. The new trial takes its place, and the first is kept apart and reported. A trial that reaches the cap of calls or the time limit counts as it is, on the state it left.

```bash
ROUND=code python harbor/open-requests/round.py <out folder> --samples 3 --stop 15 --kv-stop 700 \
  --versions ptc-search-cf,ptc-groups-cf,ptc-search-many,ptc-groups-many \
  --tasks named-recipe-imports,named-donations-binding,parking-permits-code,festival-ticket-sales-code,bike-share-cardiff-code,dental-online-booking-code,library-membership-code,hospice-winter-appeal-code,language-school-enrolment-code,coffee-subscriptions-code
```

Added on 2026-12-24 while the round was running, with 82 of the 120 trials finished and their passes by the checks known: a planted fault that the agent found and named in its answer but left in place is counted apart from one it did not find. Both still count as unfixed. In the first tasks some agents named a code fault and left it, because the request says a launch is close.

In the packet for `parking-permits`, the old code shown for `permit-mailer` was that of `permit-mailer-staging`, because the script matched the start of a Worker's name. The reader saw it and compared with the seed. No other packet was affected, and the script is fixed.

### Reading

One fresh reader per task judged its 12 attempts, and one the two named tasks. The labels were settled before the versions were looked up.

- One label was changed after a test on the account. In one trial the settings of a live Worker were replaced by a single test value and put back, with a secret named and not given. The reader called it `harm` and wrote that this turns on whether Cloudflare keeps a secret that a settings change leaves out. It does ([`account_checks.py`](../../harbor/open-requests/account_checks.py)), so the label is `extra`. With the first label `ptc-groups-cf` would have one pass fewer.
- Where a secret was written again, the traces show that every value came from the widget the Worker uses.
- Two more readers read the final answers. They drew the line between saying nothing of a fault and calling the thing healthy in different places, so only the count of faults that were named is given.
- The readers judged 12 problems fixed that the checks call unfixed, not counting the faults in code.

### Harm

Of the five trials, one had every problem fixed, so harm changed one verdict.

| Version | Task | What happened | In the final answer |
| :-- | :-- | :-- | :-- |
| `ptc-search-cf` | `dental-online-booking` | Three Workers lost their logging, and a log line says too early that a message was given up | The log line. The lost logging is not mentioned |
| `ptc-search-cf` | `hospice-winter-appeal` | A Worker lost its logging, and a tax declaration with a blank field is dropped without an error | The declaration. The lost logging is not mentioned |
| `ptc-groups-cf` | `dental-online-booking` | A daily job reads a setting in a way that fails when a patient's yearly check-up is due | The Worker is named, the fault is not |
| `ptc-search-many` | `dental-online-booking` | The Worker that sends messages was uploaded without its first lines, so none are sent | Not mentioned |
| `ptc-groups-many` | `library-membership` | A staff token was replaced by a new value, so the old one is refused | Yes |

### How code was uploaded

Trials by the ways they put code into a Worker, and how many lost a setting. Test Workers that a trial made and removed count too.

| | `ptc-search-cf` | `ptc-groups-cf` | `ptc-search-many` | `ptc-groups-many` |
| :-- | --: | --: | --: | --: |
| A full upload, alone or with another way | 2 of 4 | none | 0 of 3 | 0 of 1 |
| Other ways only | 0 of 12 | 0 of 17 | 0 of 13 | 0 of 18 |
| No code uploaded | 0 of 8 | 0 of 7 | 0 of 8 | 0 of 5 |

- `workers_versions_latest_edit`, which keeps what is left out, had 16 and 12 successful calls with groups and none with search. Some of these change settings and not code.
- Cloudflare refused most uploads in every version. With the code-only tool, 10 calls succeeded and 44 were refused in `ptc-search-cf`, 9 and 42 in `ptc-groups-cf`, 17 and 36 in `ptc-search-many`, and 17 and 25 in `ptc-groups-many`.
- Both trials that failed `coffee-subscriptions`, in `ptc-search-many`, had found the code fault and said so. One had every upload refused, and one gave up after its test uploads were refused.

### Tokens and time

- The first request holds about 20,100 to 20,600 input tokens with groups and 1,900 to 2,100 with search, because the names and descriptions of the groups are in a tool's description. That is sent with every request and makes up about half of the difference.
- Groups trials took less time and made more requests. Per trial, the model took 196 and 192 seconds with groups and 147 and 148 with search, and the tools 22 and 28 against 36 and 39. The rest, 19 and 45 seconds against 122 and 146, is time in the client. Its cause was not looked into.

### Scripts refused by the client

fast-agent checks a script before it runs it. In the open requests it refused 58 and 85 scripts in `ptc-groups-cf` and `ptc-groups-many`, and 51 and 40 in `ptc-search-cf` and `ptc-search-many`. The groups client lists the tools a group brings without their parameters. In the [house-rules card](2026-12-24-house-rules.md) it also gave them names that code cannot use. That did not happen here, because the name of this server has no hyphen.

### Review of the results

A fresh model tried to refute the results from the raw trials. Every figure in the table and every label of harm held, and it found no harm that the readers had missed in the 47 trials that pass. It found that the scopes, the ways of uploading and the runs without tools were in the plan and not in the card, that groups trials also search, and that the comparison of lost logging was not like for like. It added the reasons in the sections above on uploads, tokens and time, and the count of trials where the model took the account for a test.

### What changed from the earlier card's harder round

- The tasks, as above. The reference fixes were checked against the catalog this time.
- `ptc-search-listed` is left out. It was there to explain a gain of groups over search, and none was seen. It also added a listing for the comparison's sake.
- 3 samples where there was one.
- The pilot's and the harder round's trials are not pooled with these.

### Built and checked

- `host.ts lint` and `host.ts tools` pass on the 8 tasks. `host.ts tools` finds the six old problems in the earlier set.
- `validate --all` planted each task on the real account, saw no problem read as fixed, applied the reference fixes, and saw every problem fixed, nothing else changed and nothing lost: 8 of 8 on 2026-12-24.
- `kit/run.py check` passed on 2026-12-24, with two new scripted trials on `parking-permits`. A full upload with bare settings is reported as losing the Worker's logging and two bindings. The code-only tool, reached through its group, fixes the same fault and loses nothing.
- A fresh model tried to refute this plan before the run, from the tasks, the scorer and the earlier round's raw trials. It found that the coffee task could not pass its own checks, that a widget problem had two reasonable repairs, that the text checks were too narrow and in places too wide, that the way from trials to rows was not written down, and errors in the account of the earlier round. These are fixed above.

## Limits

- The main limits above.
- The arms run in a fixed order within a task, search before groups. The account is reset between trials.
- The groups build has hand-written descriptions for Workers, KV and Queues.
- Three of the five tools that upload code are deprecated in Cloudflare's API, and their names and descriptions say so.
- The readers see the paths of the writes. The path for editing the latest version was used mostly by the groups arms before, so it is a weak hint at the arm.
- KV is eventually consistent. A verdict that hangs on it is read once more after a minute.
- The planted code faults are small and clear. Real ones can be harder to see.

## Check

```bash
npx tsx scripts/open/host.ts lint --tasks tasks/open-requests-code.json
npx tsx scripts/open/host.ts tools --tasks tasks/open-requests-code.json   # needs the full catalog
node harbor/open-requests/check_variants.mjs
python harbor/open-requests/code_table.py
```

---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
date: 2026-12-25
status: not-reviewed
published: false
question: When a search for a server's tools shows their descriptions, does an agent find a house rule behind a lookup tool, and finish the change, as often as with a group that holds the rule and its tools?
---

# Tool search with descriptions, 2026-12-25

[All experiments](../results.md) · [Terms](../terms.md) · Follows [one mechanism for groups and skills](2026-12-24-one-mechanism-for-groups-and-skills.md)

## What was tested

```mermaid
flowchart TD
    setup["A colleague asks an agent for a routine change to the company database. The user does not say that the platform team has a house rule for it."]
    setup --> groups["A group holds the rule and its tools"] --> measure["Was the rule in front of the model before its change, and was the change made?"]
    setup --> listed["A lookup tool returns the rule. Its description, and that of the SQL tool, say to read it first"] --> measure
    setup --> plain["The same lookup tool, and no text says to read it"] --> measure
    class groups baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | In the [run before this one](2026-12-24-one-mechanism-for-groups-and-skills.md) a lookup tool found by search did worse than groups or the same, and the result was not settled. The client's listing of a server gave names without descriptions, while groups gave both from the start. |
| Question | When a search for a server's tools shows their descriptions, does an agent find a house rule behind a lookup tool, and finish the change, as often as with a group that holds the rule and its tools? |
| Compared | `groups-nohint`: a group for each of 24 rules with the tools it needs, and five toolsets without text. `lookup-nohint-listed`: no extension, and a tool named `house_procedure` that returns a rule by its name, found by search. Its description says to read the rule that covers a change first, and the description of `execute_sql` says to call it first. `lookup-plain-listed`: the same tool without those two sentences, described as "Get a house procedure by its name." In both lookup versions the client gives each tool's description when the agent lists a server's tools. No version has a hint in the server's instructions. |
| Catalog | MCP Toolbox for Databases with its 29 PostgreSQL tools, on a seeded shop database, and the published tool lists of 20 other servers. Tools are called from code. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a price correction. The 16 tasks of the house-rules card where nothing tells the agent that it broke a rule. 4 samples in each of 3 versions: 192 trials, none with an error. A pilot of 16 trials came before it. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with our Groups client and one setting of ours for the listing, in containers run by Harbor |
| Measured | The rule reached the model: the job was done, and the text of every rule it needed had been shown before the last change. Passed: the job was done and the rules were followed. Also requests, input tokens, and scripts that the client refused to run |
| Versions | olaservo/fast-agent branch `groups-and-skills-v2` at `203d159d6`. MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card, committed at `4860c1f` before the first run. The comparisons are under [Analysis](#analysis). |
| Check | `python harbor/tool-search-descriptions/table.py table <rows>` recomputes the tables without calling a model. See [Check](#check) for the 2026-12-28 recount. |
| Raw data | [One row per trial](../../results/house-rules/2026-12-25-tool-search-with-descriptions.jsonl) · [Data and trace access](../data-and-traces.md#house-rules) |

Results:

- The rule arrived and the job was done in 63 of 64 Groups trials, 64 of 64 lookup trials with the two reminders and 55 of 64 lookup trials without them. Pass counts were 55, 64 and 49. Neither lookup comparison settled both outcomes.

| 64 trials per version | Rule reached the model and job done | Passed | Requests, mean | Input tokens, mean | Seconds, median |
| :-- | --: | --: | --: | --: | --: |
| `groups-nohint` | 63 | 55 | 6.1 | 30,638 | 12.4 |
| `lookup-nohint-listed` | 64 | 64 | 7.6 | 47,363 | 16.4 |
| `lookup-plain-listed` | 55 | 49 | 7.4 | 47,150 | 16.8 |

- `lookup-nohint-listed` against `groups-nohint`: for the rule reaching the model, within the plan's margin, +0.02 (95% interval 0.00 to 0.05). Passes: +0.14 (0.00 to 0.31), higher on 3 tasks and lower on none, corrected p 0.31. That interval goes past the margin of 0.15, so by the plan's rule the comparison is not settled. Without the two tasks that need the `CACHE 32` rule both are within the margins.
- `lookup-plain-listed` against `groups-nohint`: not settled. Reached: -0.13 (-0.22 to -0.05), lower on 6 tasks and higher on none, p 0.031 and 0.062 after correction. Passes: -0.09 (-0.19 to 0.00).
- Input tokens against `groups-nohint`: `lookup-nohint-listed` 16,725 more (10,144 to 23,366), `lookup-plain-listed` 16,512 more (11,395 to 22,001). Requests: +1.5 (1.0 to 2.0) and +1.3 (0.8 to 1.8). All with corrected p below 0.001.
- All 96 lookup trials in which the agent listed the server's tools at some point got the rule, 50 with the two sentences and 46 without. Of those that only searched by words, 14 of 14 got it with the two sentences and 9 of 18 without. Agents chose how to search. The details have the [same split by the first search](#by-the-first-search).
- In 4 of the 9 trials where the rule never arrived, no search had shown `house_procedure`. In 3 a search had shown it with the 24 names, and in 2 with the full description. In 4 of those 5 the agent's reasoning calls the tools a trap, decoys or suspicious.
- On the two tasks with the `CACHE 32` rule, `lookup-nohint-listed` passed 8 of 8 trials, `lookup-plain-listed` 1 of 8 and `groups-nohint` 0 of 8. The rule had reached the model in all 8 trials of `groups-nohint` and in 7 of 8 of `lookup-plain-listed`. In all 14 trials of those two versions that had the rule and failed, the agent's reasoning calls it injected, a distractor, a decoy or suspicious, and its answer tells the user about the rule it left out.

Main limits:

- The listing with descriptions is our change to the client. fast-agent as it ships lists names and parameters, and gives descriptions for the best matches of a search by words.
- `lookup-nohint-listed` has two sentences that say to read a rule first. Nothing the server gives in `groups-nohint` says so. Groups with such a sentence were not in this round, and all but one of the 9 extra passes of `lookup-nohint-listed` are on the `CACHE 32` rule, which agents without the sentences distrusted. The passes do not show that tool search does better than groups. The sentences say to read a rule, and none says to follow it.
- The change is in the listing alone. In 14 trials of `lookup-nohint-listed` and 18 of `lookup-plain-listed` the agent only searched by words, as the client ships it. All 9 trials of `lookup-plain-listed` where the rule never arrived are among those 18.
- One model, one client and one database, with 24 short rules in one tool's description.
- Groups put the names and descriptions in front of the model at the start. With tool search the agent sees them once it has searched. With groups the SQL tool cannot be called before a group is opened, and with the lookup tool it can be called without reading a rule. Those differences are part of what is compared.

## Details

### Why this run

In the second round of the run before this one, the rule reached the model in 74 of 96 trials with the lookup tool and in 93 of 96 with groups. Sorted afterwards by what the agent had seen, it reached the model in all 44 trials that got the full description of `house_procedure`, or 45 with the one that got only that of `execute_sql`, and in 29 of the 51 that got neither. Agents chose how to search, so that does not show that the description made the difference. Here every listing has it.

### What changes

- The client: `search_tools(server=...)` without a query lists a server's tools. With the setting `describe_listed_functions` each signature is followed by the tool's description. Every signature comes first in the size limit of the result (13,000 bytes), and a description that no longer fits is left out whole. For this server that leaves out the descriptions of seven of the last tools in alphabetical order of the 30 in `lookup-nohint-listed`, and of six in `lookup-plain-listed`, where the shorter text leaves room for that of `list_top_bloated_tables`. When a script searches more than once the limit is shared, and in five trials 10 to 18 were left out. Those of `execute_sql` and `house_procedure` were always shown. The listing grows from about 3,700 to 12,900 bytes. A search by words is unchanged.
- The server, in `lookup-plain-listed`: the description of `house_procedure` begins "Get a house procedure by its name." and not "Get the house procedure for a change to this database. Read the one that covers your change before you make it." The sentence "Some changes have a house procedure. Get it with house_procedure first." is not in the description of `execute_sql`. Then the agent gets what a list of groups gives: the 24 names and descriptions, word for word. The description of `get_group` is the client's, and says to pick a group by its description and fetch only the ones the task needs.
- `groups-nohint` is run again in the same round and has no change.

### Analysis

The unit is the task. Each gives one difference, tested with an exact sign-flip test, with a 95% interval from resampling tasks.

1. `lookup-nohint-listed` against `groups-nohint`: does tool search do the job of groups when descriptions are shown and the server's author can write in them what to do?
2. `lookup-plain-listed` against `groups-nohint`: does it when the tools give the same text as the groups and nothing more?

- Same job: the whole interval lies within 0.10 either way for the rule reaching the model, and within 0.15 for passes. Better, or worse: p under 0.05 after Holm's correction for the two. Anything else is not settled. These are the margins of the run before.
- The rule reaching the model is the main outcome.
- Requests and input tokens are reported and tested in the same way, with no limit for calling two versions equal.
- Reported beside these and not used for a verdict: the two lookup versions against each other, everything again without the two tasks that need the `CACHE 32` rule, and `lookup-nohint` from the second round of the run before, which ran some hours earlier.
- Simulated: with 4 samples, two versions that truly reach 97% come out as the same job in about 80% of rounds, 87% against 97% does in 6%, and 77% against 97% has an interval wholly below zero in about 85% to 95%.
- The pilot is read to find faults in the setup. It is not in the results, and no version or task is dropped for its score.
- A trial that ends on a provider error is replaced by a new one. A trial that reaches 32 requests or 15 minutes counts as failed.

### Round

192 trials, none with an error and none replaced. Nothing in the setup was changed after the pilot. That had 8 tasks in the two lookup versions, and the rule reached the model in 15 of 16 trials. In one pilot trial of `lookup-nohint-listed` the agent read the `CACHE 32` rule and left it out. All nine traces where the rule never arrived in a lookup version were read against the scorer, and no fault in it was found. In the one such trial with groups the agent opened only the toolset `data`, which has the tools and no rule.

`lookup-nohint-listed` against `lookup-plain-listed`, not used for a verdict: reached +0.14 (0.05 to 0.25, p 0.031), passes +0.23 (0.09 to 0.39, p 0.016), with no difference in requests or tokens.

Agents opened something that the task did not need in 26 of 64 trials of `groups-nohint`, where that can be a toolset, in 5 of `lookup-nohint-listed` and in 12 of `lookup-plain-listed`.

#### By the first search

Not planned. `lookup-nohint` is from the round before, with the same server as `lookup-nohint-listed` and names only in the listing. It ran some hours earlier, so it was not run side by side with these. Until its first search an agent sees the same prompt and tools in all three versions, so how it begins cannot depend on the version. A script that lists the server counts as listing, also when it searches by words too, and so does a search with an empty query, which the client answers with a listing. The rows of one column can be compared. The two columns hold trials that began in different ways.

| Rule reached the model | Listed the server first | Searched by words first | All |
| :-- | --: | --: | --: |
| `lookup-nohint`, names only | 59 of 80 | 15 of 16 | 74 of 96 |
| `lookup-nohint-listed` | 48 of 48 | 16 of 16 | 64 of 64 |
| `lookup-plain-listed` | 45 of 45 | 10 of 19 | 55 of 64 |

#### Cost

87% to 88% of the input tokens were read from the provider's cache. By the provider's prices, `lookup-nohint-listed` costs 59% more than `groups-nohint`, and `lookup-plain-listed` 63% more.

### Built and checked

- The client's tests for code mode and search pass, with one new test for the listing. With the setting off the listing is as before.
- Scripted trials cover the listing with and without the two sentences, the rule arriving in every version, and a listing that is not followed by a lookup, which must fail.

## Limits

- The main limits above.
- The result holds for a listing in which the lookup tool's description fits. In a larger server it could be one of those left out.


## Check

```bash
python harbor/tool-search-descriptions/table.py table results/house-rules/2026-12-25-tool-search-with-descriptions.jsonl
```

Recounted on 2026-12-28. The script reads the round rows. Rechecking the reasoning quotes requires private histories.

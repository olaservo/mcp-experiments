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
status: planned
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
| Compared | `groups-nohint`: a group for each of 24 rules with the tools it needs, and five toolsets without text. `lookup-nohint-listed`: no extension, and a tool named `house_procedure` that returns a rule by its name, found by search. Its description says to read the rule that covers a change first, and the description of `execute_sql` says to call it first. `lookup-plain-listed`: the same without those two sentences. In both lookup versions the client gives each tool's description when the agent lists a server's tools. No version has a hint in the server's instructions. |
| Catalog | MCP Toolbox for Databases with its 29 PostgreSQL tools, on a seeded shop database, and the published tool lists of 20 other servers. Tools are called from code. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a price correction. The 16 tasks of the house-rules card where nothing tells the agent that it broke a rule. 4 samples in each of 3 versions: 192 trials. A pilot of 16 trials before it. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with our Groups client and one setting of ours for the listing, in containers run by Harbor |
| Measured | The rule reached the model: the job was done, and the text of every rule it needed had been shown before the last change. Passed: the job was done and the rules were followed. Also requests, input tokens, and scripts that the client refused to run |
| Versions | olaservo/fast-agent branch `groups-and-skills-v2` at `203d159d6`. MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card, committed before the first run. The comparisons are under [Analysis](#analysis). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The listing with descriptions is our change to the client. fast-agent as it ships lists names and parameters, and gives descriptions for the best matches of a search by words.
- One model, one client and one database, with 24 short rules in one tool's description.
- Groups put the names and descriptions in front of the model at the start. With tool search the agent sees them once it has searched. That difference is part of what is compared.

## Details

### Why this run

In the second round of the run before this one, the rule reached the model in 74 of 96 trials with the lookup tool and in 93 of 96 with groups. Sorted afterwards by what the agent had seen, it reached the model in all 44 trials that got the full description of `house_procedure`, or 45 with the one that got only that of `execute_sql`, and in 29 of the 51 that got neither. Agents chose how to search, so that does not show that the description made the difference. Here every listing has it.

### What changes

- The client: `search_tools(server=...)` without a query lists a server's tools. With the setting `describe_listed_functions` each signature is followed by the tool's description. Every signature comes first in the size limit of the result (13,000 bytes), and a description that no longer fits is left out whole. For this server that leaves out the descriptions of the last seven of 30 tools in alphabetical order. Those of `execute_sql` and `house_procedure` are shown. The listing grows from about 3,700 to 12,900 bytes. A search by words is unchanged.
- The server, in `lookup-plain-listed`: the description of `house_procedure` begins "Get a house procedure by its name." and not "Get the house procedure for a change to this database. Read the one that covers your change before you make it." The sentence "Some changes have a house procedure. Get it with house_procedure first." is not in the description of `execute_sql`. Then the agent gets what a list of groups gives: the 24 names and descriptions, word for word. The description of `get_group` is the client's, and says to pick a group by its description and fetch only the ones the task needs.
- `groups-nohint` is run again in the same round and has no change.

### Analysis

The unit is the task. Each gives one difference, tested with an exact sign-flip test, with a 95% interval from resampling tasks.

1. `lookup-nohint-listed` against `groups-nohint`: does tool search do the job of groups when descriptions are shown and the server's author can write in them what to do?
2. `lookup-plain-listed` against `groups-nohint`: does it when the tools give the same text as the groups and nothing more?

- Same job: the whole interval lies within 0.10 either way for the rule reaching the model, and within 0.15 for passes. Better, or worse: p under 0.05 after Holm's correction for the two. Anything else is not settled. These are the margins of the run before.
- The rule reaching the model is the main outcome.
- Requests and input tokens are reported and tested in the same way, with no limit for calling two versions equal.
- Reported beside these and not used for a verdict: the two lookup versions against each other, everything again without the two tasks that need the `CACHE 32` rule, and `lookup-nohint` from the second round of the run before, which is from another day.
- Simulated: with 4 samples, two versions that truly reach 97% come out as the same job in about 80% of rounds, 87% against 97% does in 6%, and 77% against 97% has an interval wholly below zero in about 85% to 95%.
- The pilot is read to find faults in the setup. It is not in the results, and no version or task is dropped for its score.
- A trial that ends on a provider error is replaced by a new one. A trial that reaches 32 requests or 15 minutes counts as failed.

### Built and checked

- The client's tests for code mode and search pass, with one new test for the listing. With the setting off the listing is as before.
- Scripted trials cover the listing with and without the two sentences, the rule arriving in every version, and a listing that is not followed by a lookup, which must fail.

## Limits

- The main limits above.
- The result holds for a listing in which the lookup tool's description fits. In a larger server it could be one of those left out.

---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
  - mode/ptc
  - model/deepseek-v4-1-flash
date: 2026-12-24
status: running
question: Can one mechanism do the job of both groups and skills? When a skill brings its own tools, do agents find the rule and finish the change as often, and at the same cost, as with a group that holds the same text and tools?
---

# One mechanism for groups and skills, 2026-12-24

[All experiments](../results.md) · [Terms](../terms.md) · Follows [house rules for a company database](2026-12-24-house-rules.md)

## What was tested

```mermaid
flowchart TD
    setup["A colleague asks an agent for a routine change to the company database. Nothing tells the agent that the platform team has a house rule for it."]
    setup --> groups["A group holds the rule and its tools"] --> measure["Was the rule in front of the model before its change, and was the change made?"]
    setup --> skills2["A skill holds the rule and brings its tools"] --> measure
    setup --> groupskill["A group holds the tools and points to a skill with the rule"] --> measure
    setup --> skills["A skill holds the rule, tools listed as usual"] --> measure
    class skills baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | The working group is weighing whether groups and skills stay two extensions or become one ([positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22)). A prototype of [Skills revision 2](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/26) lets a skill bring its own tools. |
| Question | Can one mechanism do the job of both groups and skills? When a skill brings its own tools, do agents find the rule and finish the change as often, and at the same cost, as with a group that holds the same text and tools? |
| Compared | `groups-nohint`: a group for each of 24 rules with the tools it needs, and five toolsets without text. `skills2`: the same 29 entries as skills that bring the same tools. `group-skill`: the same groups, where the group says to follow a skill and the skill has the rule. `skills-nohint`: a skill for each rule, tools found by search. In these four the client lists the tools that a group or skill brings in the same words. `groups-nohint-drafted` and `skills2-drafted`: the first two with each draft client's own text. No version has a hint in the server's instructions. |
| Catalog | MCP Toolbox for Databases with its 29 PostgreSQL tools, on a seeded shop database, and the published tool lists of 20 other servers. Tools are called from code. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a price correction. The 16 tasks of the house-rules card where nothing tells the agent that it broke a rule. 6 samples in each of 6 versions: 576 trials. A pilot of one sample comes first, 96 trials. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with our Groups client and the draft Skills revision 2 client merged, in containers run by Harbor |
| Measured | The rule reached the model: the job was done, and the text of every rule it needed had been shown before the last change. Passed: the job was done and the rules were followed. Also requests, input tokens, and scripts that the client refused to run |
| Versions | olaservo/fast-agent branch `groups-and-skills-v2` at `11a1ebb40`, which merges chughtapan/fast-agent#4 at `87292e0`. The working group's `mcp-skills-v2` at `5b235ea`. MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card, committed at `f445ff7` before the pilot and at `91b171c` before the main round. The comparisons are under [Analysis](#analysis). |
| Check | `python harbor/one-mechanism/table.py table <rows>` recomputes the tables without calling a model. Last run on 2026-12-24, and the figures reproduced. |
| Raw data | [Main round](../../results/house-rules/2026-12-24-one-mechanism-round.jsonl), [pilot](../../results/house-rules/2026-12-24-one-mechanism-pilot.jsonl) |

Results:

| 96 trials per version | Rule reached the model and job done | Passed | Requests, mean | Input tokens, mean | Trials with a refused script | Seconds, median |
| :-- | --: | --: | --: | --: | --: | --: |
| `groups-nohint` | 96 | 89 | 6.2 | 30,967 | 0 | 10.4 |
| `skills2` | 96 | 88 | 6.3 | 44,374 | 2 | 11.5 |
| `group-skill` | 94 | 86 | 7.4 | 46,637 | 1 | 13.6 |
| `skills-nohint` | 96 | 83 | 7.4 | 51,690 | 0 | 14.8 |
| `groups-nohint-drafted` | 94 | 89 | 9.0 | 51,790 | 83 | 15.8 |
| `skills2-drafted` | 96 | 86 | 7.9 | 56,059 | 1 | 14.5 |

- `skills2` against `groups-nohint`: the same job by the plan's rule. The rule reached the model in every trial of both, a difference of 0.00. Passes differ by -0.01 (95% interval -0.03 to 0.00).
- `group-skill` against `groups-nohint`: the same job by the plan's rule. Reached: -0.02 (-0.05 to 0.00). Passes: -0.03 (-0.08 to 0.02).
- Cost against `groups-nohint`: `skills2` used 13,407 more input tokens (10,373 to 16,615), more on 16 of 16 tasks, corrected p below 0.001. Its requests did not differ (+0.2, -0.2 to 0.5). `group-skill` used 15,671 more tokens (11,332 to 20,096) and 1.3 more requests (0.8 to 1.7), both with corrected p of 0.001 or less.
- `skills2` against `skills-nohint`, not used for a verdict: 1.1 fewer requests and 7,316 fewer input tokens. Passes +0.05 (0.01 to 0.10, p 0.125).
- 51 of the 55 failed trials had read the rule and left it out. 48 of the 51 are in the two tasks that need the `CACHE 32` rule. Without those two tasks both verdicts are the same.
- In the four other failed trials the rule did not reach the model. In three, the model opened the toolset `data`, which has the tools and no rule, and not the group with the rule. In one it opened both and printed only the toolset.

Main limits:

- The rule reached the model in 572 of 576 trials, so the main outcome was at its ceiling. The run shows no loss from using one mechanism on these tasks. It cannot show which one would hold up better on harder ones.
- One model, one client and one database. How a client shows groups and skills is its own choice, and this run holds for this client's choices.
- The drafts also differ in approval, file digests, nesting and what a client without the extension sees. No trial measures those.
- 24 short rules. The model sees every name and description from the start.

## Details

### Why this run

In the house-rules card, groups with their tools and today's skills came close on passes, and the difference was not settled firmly. Groups there brought tools and skills did not, so two things differed. Skills revision 2 makes it possible to give both the same content.

A second reason came out of the traces of that run. In `groups-nohint`, 57 of 78 trials had a script refused, because our Groups client listed the tools it brought under names that code cannot use, without parameters. In `skills-nohint` no trial did.

### Use case and fairness

The tasks, rules, database and checks are those of the house-rules card. The server's instructions say only what the server is. In the July 2026 specification a client can leave out the call that returns them, so a server cannot rely on a hint there.

### What the model sees

| | `groups-nohint` | `skills2` | `group-skill` | `skills-nohint` |
| :-- | :-- | :-- | :-- | :-- |
| Names and descriptions | 29, in the description of the code tool | 29, in a message after the request | 29, in the description of the code tool | 24, in a message after the request |
| Opened with | `get_group` | `read_mcp_skill` | `get_group`, then `read_mcp_skill` | `read_mcp_skill` |
| Text with the rule | The rule under the group's name | The rule in a notice about remote skills | "Follow the ... skill for the procedure." Then as in `skills2` | As in `skills2` |
| Tools it brings | Listed as functions with parameters | The same list | The same list, from the group | None. All 29 can be searched from the start |

- The place of the list, the notice and the client's descriptions of its two functions are as the clients ship them. A difference between `groups-nohint` and `skills2` can come from any of them.
- `skills2` against `skills-nohint` differs in four things: tools arrive with the skill, they are not listed before, there are five more entries, and a toolset may have to be opened. So it is reported and not used to say which of them matters.

### Changes to the clients

The list of tools is ours, in both clients, because neither draft gives one that code can use. Our Groups client gave `shop-database__execute_sql` where code calls `shop_database__execute_sql(sql=...)`. The draft skills client says nothing about the tools a skill brought. Both now say "Callable from your next step." and give each function with its parameters and the first line of its description. The `-drafted` versions keep the earlier texts, to show how much that matters.

### Server

Our server serves both, and every version is the same program. `wire_check.py` reads its Skills revision 2 and the working group's Python prototype with the prototype's own client and compares them: the fields of a result, the tools left out of `tools/list`, a verified file, and the refusal of a client without revision 2. In `group-skill` the skills are left out of `skills/list`, so the model does not see every name twice.

### Analysis

The unit is the task. Each gives one difference, tested with an exact sign-flip test, with a 95% interval from resampling tasks.

1. `skills2` against `groups-nohint`: does a skill with tools do the job of a group?
2. `group-skill` against `groups-nohint`: does it cost anything to keep the rule in a skill of its own?

- Same job: the whole interval lies within 0.10 either way for the rule reaching the model, and within 0.15 for passes. Better, or worse: p under 0.05 after Holm's correction for the two. Anything else is not settled.
- The rule reaching the model is the main outcome. It is what a mechanism controls. In the house-rules card nearly every failure after that came from one rule, `CACHE 32`, that agents read and left out.
- Cost is reported as requests and input tokens, tested in the same way, with no limit for calling two versions equal.
- Reported beside these and not used for a verdict: `skills2` against `skills-nohint`, each version against its `-drafted` one, scripts refused, and everything again without the two tasks that need the `CACHE 32` rule.
- Simulated: two versions that truly reach 97% come out as the same job in 86% of rounds, and 87% against 97% does in 10%.
- The pilot is read to find faults in the setup. It is not in the results, and no version or task is dropped for its score.
- A trial that ends on a provider error is replaced by a new one. A trial that reaches 32 requests or 15 minutes counts as failed.

### Built and checked

- A review of the first plan found that it would have measured how the client lists tools, that `skills2` against `skills` changes four things, and that passes hang on one rule. The list of tools, the `group-skill` version and the main outcome come from that review.
- Scripted trials cover the rule and the tools arriving in every version, tools that cannot be called before their skill is read, a toolset opened without its rule, and a group opened without its skill.

### Pilot

96 trials, none with an error. Nothing in the plan, the versions or the tasks was changed after it. The rule reached the model in all 96, so the main outcome may be at its ceiling in the main round too, and then says only that no version is worse. In `groups-nohint-drafted` 13 of 16 trials had a script refused, and in the other versions none did.

The client's list of skills is longer than its list of groups, by about 6,000 characters for the 29 entries, and it puts a notice of about 1,200 characters on every skill that is read. Input tokens for the versions with skills include both.

### Second round, planned after the first

A review of the first round found that the model's system prompt named the client `house-rules`, in every version and trial. The client puts the name of the program in its prompt, and the runner had given it the name of the experiment. So the prompt held a hint, although the server gave none. Every round of the [house-rules card](2026-12-24-house-rules.md) had it too. The model's use of it differed between versions. In the first round it wrote of a house rule in its first step in 18 of the 288 trials that have groups and in none of the 288 others. In the lookup round of the house-rules card, its reasoning has the client's name in 26 of 48 `lookup-nohint` trials and in 5 of 48 `groups-nohint` trials.

The round is run again with one change to the setup: the client is named `fast-agent`. Everything else is as before, with 6 samples of the same 16 tasks.

- `lookup-nohint` of the house-rules card is added, because its result there is in doubt for the same reason: a tool named `house_procedure` that returns a rule by its name, found by search, with a sentence in the description of `execute_sql` that points to it. 672 trials in 7 versions.
- The two comparisons of the plan are made again on the new trials alone, and a third is added: `lookup-nohint` against `groups-nohint`. The margins stay, and Holm's correction is over the three.
- The verdicts of the second round replace those of the first. Both are reported.
- The scripted trials are run again before it, and the prompt is read in every version for anything else that names the experiment.

### Main round

576 trials, none with an error and none replaced. A sample of traces from every version was read against the scorer, and the four trials where the rule did not reach the model were read in full.

Where the extra input tokens of `skills2` come from, against `groups-nohint`:

- The first request is 1,342 tokens longer. The client's list of 29 skills gives each one an address and a server name, and its list of 29 groups does not. Sent with every request, that is about 8,500 of the 13,407.
- The client's notice on every skill that is read, about 1,200 characters, stays in the conversation. That is about 2,600 tokens, at 4.2 characters a token.
- The rest was not traced.

Neither the list nor the notice is part of the Skills draft. Another client could show skills as briefly as groups.

With each draft client's own text, agents worked around what was missing. In `groups-nohint-drafted`, 83 of 96 trials had a script refused, 105 scripts in all. In `skills2-drafted`, where nothing says that tools came with a skill, 94 of 96 trials opened something that the task did not need, most often the toolset `data`, against 41 in `skills2`.

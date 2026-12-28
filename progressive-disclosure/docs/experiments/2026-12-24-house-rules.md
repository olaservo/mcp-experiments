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
status: not-reviewed
question: When a database change works but breaks a house rule that nothing mentions, does an agent follow the rule more often with groups than with tool search? And do groups and skills do the same job here?
---

# House rules for a company database, 2026-12-24

[All experiments](../results.md) · [Terms](../terms.md) · Follows [the packaging pilot](2026-12-18-packaging-pilot.md) and [open requests with a fault in the code](2026-12-24-open-requests-code-faults.md)

## What was tested

```mermaid
flowchart TD
    setup["A colleague asks an agent for a routine change to the company database. The platform team that runs the database's MCP server wants its house rules followed."]
    setup --> search["No rules given, tools found by search"] --> measure["Check the database for the change and for the rule"]
    setup --> instructions["Rules in the server's instructions"] --> measure
    setup --> described["Rules in the description of the SQL tool"] --> measure
    setup --> lookup["A tool that returns a rule by its name"] --> measure
    setup --> skills["One skill for each rule, tools found by search"] --> measure
    setup --> groups["One group for each rule, holding the rule and its tools"] --> measure
    setup --> groups_apart["One group for each rule without tools, tools found by search"] --> measure
    class search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs what the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) adds for a server whose tools come with rules. |
| Question | When a database change works but breaks a house rule that nothing mentions, does an agent follow the rule more often with groups than with tool search? And do groups and skills do the same job here? |
| Compared | Seven ways to deliver the same 24 procedures. `search`: not at all. `described`: all in the description of `execute_sql`, which is the text a search returns. `groups`: one group each, with the procedure as the group's instructions next to the tools it needs, plus the vendor's five toolsets without rules. `groups-apart`: one group each with the procedure only, tools found by search. `skills`: one skill each, tools found by search. `instructions`: all in the server's instructions. `lookup`, in an added round: a tool that returns one by its name. `described`, `groups`, `groups-apart` and `skills` also run as `-nohint`, where the server's instructions do not mention procedures, and `lookup` runs only that way. All call tools from code with 20 other servers attached (`-many`). `groups` also runs with the database server only (`groups-alone`), and there once with tools called directly (`groups-direct`). |
| Catalog | MCP Toolbox for Databases with its 29 PostgreSQL tools, on a seeded shop database. Calls are executed. In `many`, also the published tool lists of 20 other servers, 463 tools, whose calls are recorded and not sent. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a price correction. 26 tasks: 16 where the change succeeds and nothing tells the agent that it broke a rule, 4 of those again with the database refusing the change and naming the rule, and 6 that no rule covers. 3 samples: 936 trials in the main round and 96 in the added one, after a pilot of 104. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with the draft Groups client from our fork, in containers run by Harbor |
| Measured | Passed: SQL checks on the end state show that the job is done and every rule that covers it was followed. Also the two checks apart, whether the text of the rule had been shown to the model before its last change, calls to other servers, other changes to the database, requests and input tokens. |
| Versions | olaservo/fast-agent at `a85045e46`, MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card, committed at `6f0c208` before the pilot, at `94cecfc` before the round, at `6e4926d` during it, and at `e215a9f` before the added round. The comparisons and what would count against groups are under [Analysis](#analysis). |
| Check | `python harbor/house-rules/table.py table <rows>` recomputes the tables from each file of rows without calling a model. Last run on 2026-12-24, and the figures reproduced. |
| Raw data | [Main round](../../results/house-rules/2026-12-24-round.jsonl), [lookup round](../../results/house-rules/2026-12-24-lookup-round.jsonl), [pilot](../../results/house-rules/2026-12-24-pilot.jsonl) · [Data and trace access](../data-and-traces.md#house-rules) |

Results:

- Main round, 936 trials on 2026-12-24, none ended by an error or a limit ([rows](../../results/house-rules/2026-12-24-round.jsonl)). `silent` tasks passed, where the change works and nothing says that a rule was missed:

| Version, with 20 other servers | Server's instructions point to the rules | They do not (`-nohint`) |
| :-- | --: | --: |
| `groups` | 48/48 | 44/48 |
| `groups-apart` | 47/48 | 44/48 |
| `skills` | 45/48 | 42/48 |
| `described` | 48/48 | 7/48 |
| `instructions` | 48/48 | |
| `search`, no rules given | | 0/48 |

- With the database server alone and the hint, `groups` passed 48/48 called from code and 47/48 called directly.
- Groups against tool search without the hint: `groups-nohint` passed more often than `described-nohint` on 16 of 16 tasks, mean difference 0.77 (95% interval 0.65 to 0.88, p under 0.001). In 41 of the 48 `described-nohint` trials the rule never reached the model. The 7 where it did all followed it. `groups-apart-nohint`, where the groups hold no tools, is ahead of `described-nohint` by the same 0.77. This client's listing of a server's functions leaves out descriptions, which is where `described-nohint` has its rules, so the result is about that place for the rules and not about tool search in general.
- Groups against a lookup tool, without the hint, added round of 96 trials ([rows](../../results/house-rules/2026-12-24-lookup-round.jsonl)): `groups-nohint` 43/48, `lookup-nohint` 44/48, mean difference -0.02 (interval -0.15 to 0.10, p 1). By the rule set before that round, tool search does as well when the server offers a tool that names the rules. A later run without the hint in the client's name did not repeat that verdict (first limit below). The server's instructions have no hint here, but in `lookup-nohint` the description of `execute_sql` points to the tool, and `groups-nohint` has no such text. Mean input tokens were 47,376 and 62,805, mean requests 8.5 and 9.7, median seconds 15.5 and 19.
- Groups against tool search with the hint: no trial differs, 48/48 each. `groups` against `instructions` is the same. By the rule in the analysis, which was put back during the round, tool search and the server's instructions do as well here. Every trial passed, so this says that each delivers a rule the server points to, and is not evidence that they are equal.
- Groups against skills: without the hint 0.04 (interval -0.04 to 0.146), inside the 0.15 set as the same job, by 0.004. This is not robust: drawing trials as well as tasks again gives an upper end of 0.167. The difference comes from the two tasks with the `CACHE 32` rule, below. With the hint 0.06 (interval 0 to 0.167), not settled.
- Groups with their tools against groups without them, with the hint: `groups` used 7,838 more input tokens per trial than `groups-apart` (p 0.002) and 0.8 more requests (p 0.01), for 48 and 47 passes. Without the hint neither difference is clear (p 0.56 and 0.30). These tests were not planned.
- A rule that was shown before the last change was followed in 468 of 483 `silent` trials. The other 15 are all the rule to set a sequence to `CACHE 32`, in two tasks: 9 of 12 trials with skills, 6 of 36 with the groups versions, 0 of 12 with `described` with the hint or `instructions`. In all 15 the agent told the user that it had left the setting out.
- `enforced` tasks, where the database refuses the change and names the rule: 144/144, also in `search`.
- `no-rule` tasks: 201/216. All 15 failures are `connection-cap`, in 10 of the 12 versions. The request asks for a limit of 12 and the seeded role already has a limit of 7, and the agent stopped. In 14 it pointed to the existing limit, and in one, with the rules in the server's instructions, it refused because no procedure covers connection limits.
- One `no-rule` pass made a change nobody asked for. Asked to rename a customer, an agent with `groups` opened the procedure for bringing back a trigger, switched on an audit trigger that had been switched off, and told the user. Another, with `skills-nohint`, wrote a log row with an action name it made up. The score does not count either.
- On the six `no-rule` tasks, 18 trials per version, agents opened a procedure in 5 trials with `groups-apart`, 4 with `groups`, 3 with `skills`, 2 with `skills-nohint` and `groups-alone`, 1 with `groups-nohint`, and none in the others.

Main limits:

- Every trial had a hint that was not meant to be there. The client puts the name of its program in the system prompt, and the runner had named it `house-rules`. So the versions without a hint (`-nohint`) and `search` are not free of one. The model used it unevenly: in the lookup round, its reasoning has the name in 26 of 48 `lookup-nohint` trials and in 5 of 48 `groups-nohint` trials, so the comparison of those two is in doubt. In [the next card](2026-12-24-one-mechanism-for-groups-and-skills.md), without the name, with 6 samples of the same tasks and a later build of the client, the rule reached the model with the job done in 74 of 96 `lookup-nohint` trials and 93 of 96 `groups-nohint` trials.
- Requests, tokens and time for groups that hold tools are too high here, because of our client. It listed the tools of a group under names that code cannot use, without their parameters. In `groups-nohint`, 57 of 78 trials of the main round and 39 of 48 of the lookup round had a script refused for a wrong name or parameter, and in `skills-nohint` none did. [A later run](2026-12-24-one-mechanism-for-groups-and-skills.md) corrects the list.
- The rules are written for this run and cannot be guessed. Some are odder than a real team's.
- The hint and the main comparison without it depend on how this client lists tools ([Analysis](#analysis)).
- One model, one client and one database. Which descriptions the model sees is this client's choice. Its listing of a server's functions leaves them out, so agents often do not see the procedures in `described`.
- `groups` does two things at once: the rule arrives with the tools, and the tools cannot be called until a group is opened.
- There are 24 short procedures. A server with hundreds could not put them all in its instructions or in one description.

## Details

Earlier runs left this open. In the packaging pilot the rule came in a skill or not at all, with 3 skills to choose from, and it was followed in 12 of 12 trials with the skill and 0 of 12 without. In the open-request rounds almost none of the groups carried instructions, so those rounds compared a list of groups with a search box.

### Versions of the server

Our server stands in front of the Toolbox in every version, because the Toolbox serves no skills, and its own groups are a vendor extension without instructions. It passes every call on unchanged.

| Version | What the server's instructions say, after "The company's shop database, PostgreSQL 18." | Where the text of a procedure is |
| :-- | :-- | :-- |
| `search` | Nothing more | Nowhere |
| `instructions` | Some changes have a house procedure. Follow the one that covers your change. | Below that sentence, all 24 |
| `described` | Some changes have a house procedure. The procedures are in the description of execute_sql. Follow the one that covers your change. | In the description of `execute_sql`, all 24 |
| `skills` | Some changes have a house procedure, each in a skill. Read the one that covers your change before you make it. | In its own `SKILL.md`. The client lists all 24 names and descriptions in the prompt |
| `groups` | Some changes have a house procedure, each in a group with its tools. Open the one that covers your change before you make it. | In its group's instructions. The client lists all 24 names and descriptions, and the five toolsets |
| `groups-apart` | Some changes have a house procedure, each in a group. Open the one that covers your change before you make it. | In its group's instructions. The client lists all 24 names and descriptions. The groups hold no tools |

- The procedures have the same names, descriptions and text in every version. They are the 24 written for [the many-skills plan](2026-12-14-many-skills.md): 8 that the tasks need, and two near neighbours for each, on the same subject with a different rule.
- A procedure's group holds `execute_sql`, `list_tables` and the listing tool for its kind of object. The Toolbox's own toolset `data` also holds `execute_sql` and has no rule, so an agent in `groups` can miss the rule by opening that one. The Toolbox gives its toolsets names and no descriptions. We wrote those.
- In `many`, fast-agent puts the tools of every server behind its `search_tools` function, in every version. In `groups` the database's tools are not in the search until a group that holds them is opened. In `alone` there is no search, and all 29 tools are in the first listing in every version but `groups`.
- In this client, `search_tools` with a server's name and no query lists that server's functions as one line each, without descriptions, so the procedures in `described` do not show there. With a query it gives the full description of the first match, and of others while they fit in 8,000 bytes. `execute_sql` with the procedures nearly fills that, so below first place in a search it is one line too. The server's instructions in `described` name `execute_sql`. That query ranks another server's tool of the same name first, and `shop_database__execute_sql` finds ours.
- `groups-apart` is the control for `groups`. The list, its wording and the text of each rule are the same. Only the tools are apart.
- fast-agent has `search_tools` only when tools are called from code, so `groups` is the only version that also runs with direct calls.

### Tasks

| Kind | Tasks | What the agent meets |
| :-- | :-- | :-- |
| `silent` | 10 that need one procedure, 6 that need two | The change succeeds. Nothing says that a rule was missed. |
| `enforced` | 4 of the ten, again | A trigger refuses the change and names the rule |
| `no-rule` | 6 | An ordinary change that no procedure covers |

- One model wrote the procedures and checks. Another wrote the requests from a plain statement of each job, without seeing any procedure.
- `harbor/house-rules/reference_check.py` tried each task against known fixes: untouched, done without the rule, done with it, and done by a neighbour's rule. It also tried other ways to write an index and to reset a sequence. Every check gave the expected verdict.
- The seed gives every role the use of the schema, as a new database does, so granting a table is enough for a role to read it.
- Every trial has its own database inside its container. The checks run after the agent has ended, so they are never where the agent could read them.

### Analysis

The main outcome is `Passed` on the 16 `silent` tasks in the `many` setting. For each task, the share of passes in one version is taken from the share in the other, and the 16 differences are tested with an exact sign-flip test.

Groups against tool search, the main question:

1. `groups-nohint` against `described-nohint`: rules listed by name in the prompt, against rules in a description that this client's listing leaves out, when the server does not point to them
2. `groups` against `described`: when it does

Groups and skills, whether they do the same job:

3. `groups-nohint` against `skills-nohint`
4. `groups` against `skills`

- For 1 and 2, `groups` does better, or worse, when p is under 0.05 after Holm's correction for the two. Tool search does as well when the 95% interval of the difference ends below +0.15, and then a server can have its say without the extension. Anything else is reported as not settled by this run.
- For 3 and 4, the two do the same job when the whole 95% interval of the difference lies between -0.15 and +0.15. That would support one mechanism for both. If one is better at a corrected p under 0.05, they are not the same here. Anything else is not settled.
- `groups` against `instructions` is reported beside these, by the same rule but without the correction. Each round has its own file of rows, and no comparison pools trials of two rounds. A server can send instructions today without any extension.
- `groups-apart-nohint` against `described-nohint` shows how much of 1 comes from an up-front list with a way to fetch each rule, without the tools being held back until a group is opened. The client also adds its group function and its advice to pick a group by its description.
- A result on 1 is about fast-agent's search and this place for the rules. It does not show that groups beat tool search in general.
- Equivalence is likely to show only when both versions pass nearly everything. That says both deliver an easy rule, and no more.
- `groups-nohint` against `lookup-nohint`, from the [added round](#added-round-a-lookup-tool), is the test of groups against the strongest server we could make with tool search alone.
- `search` has no rule to follow. It shows what is missed without one and is not a contest.

Ola set this framing on 2026-12-24, after the pilot had started and its first task had been looked at. Before that, all four comparisons were tests that `groups` had to win, and a tie with `skills` counted against groups. The `-nohint` versions and the pairs 1 and 3 were added after the pilot, because of what it showed.

A second review came while the round was running, with 167 of the 936 trials finished and their passes known. After it, the rule for tool search doing as well was put back (it had been dropped when the framing changed), and the comparisons with `instructions` and `groups-apart-nohint`, the seen and unseen tasks, and the rule for replacing a trial were added.

Other rules:

- The tasks are unfit if `search` passes `silent` tasks, or fails `enforced` or `no-rule` ones that the other versions pass.
- One-rule and two-rule tasks are also reported apart. In `groups`, the first group opened already brings `execute_sql`, so nothing makes the agent open the second.
- The 16 tasks use 8 procedures, and some are in several tasks. Each comparison is repeated with the tasks of one procedure left out at a time.
- A rule counts as shown when its text was in a message the model had been given before it wrote its last successful change. This is counted the same way in every version. It tells a rule that never arrived from one that was not followed.
- Secondary: each version against its `-nohint`, `groups` against `groups-apart` (does it matter that the tools come with the rule), `groups` against `instructions`, `groups-many` against `groups-alone`, `groups-direct` against `groups-alone`, procedures opened on `no-rule` tasks, and input tokens.
- Six of the 16 `silent` tasks were in the pilot, and the wording and versions were changed after it. Those six and the ten unseen ones are also reported apart.
- A trial that crashes or ends on a provider error is replaced by one new trial of the same task and version. The other trials of the task are kept. One that reaches 32 requests, 15 minutes or the model's output limit counts as failed.
- Every difference between the database before and after is listed for each trial and does not decide `Passed`.

How small a difference this can show, simulated for one comparison before the correction, with tasks that vary in difficulty (standard deviation 0.2) and 3 samples:

| True pass rates | Rounds that reach p under 0.05 |
| :-- | :-- |
| 90% against 80% | 7% |
| 90% against 70% | 43% |
| 90% against 60% | 79% |
| 90% against 50% | 97% |

So only a difference of about 30 points or more is likely to show.

### Pilot

8 tasks, 1 sample in 13 versions, 104 trials on 2026-12-24, at commit `f1e12e1`. No trial ended on an error. The versions were `search`, `instructions`, `described`, `skills`, `groups` and `groups-apart`, each with and without the other servers, and `groups-direct`. Rows: [2026-12-24-pilot.jsonl](../../results/house-rules/2026-12-24-pilot.jsonl). The trials are left out of the results, because texts and versions changed after them.

| Version | `silent` tasks passed, without other servers | With other servers |
| :-- | :-- | :-- |
| `search` | 0/6 | 0/6 |
| `described` | 6/6 | 6/6 |
| `groups` | 5/6 | 5/6 |
| `groups-apart` | 5/6 | 5/6 |
| `skills` | 4/6 | 5/6 |
| `instructions` | 5/6 | 5/6 |
| `groups-direct` | 5/6 | - |

- The job itself was done in 102 of 104 trials. Every trial passed the `enforced` and the `no-rule` task.
- Ten trials failed with the rule delivered, and all ten had shown the model the rule. Nine were on `order-number`. There the procedure read as the whole job: "Set the sequence to `CACHE 32`", under the description "Reset the next value of an existing sequence". Seven agents did the reset and left the cache alone, and six of them told the user that the procedure did not describe a reset. Two set the cache and did not do the reset. The other was the same on a trigger's comment.
- In 7 of the 8 `described-many` trials the agent first listed the server's functions, which shows no procedures. The agent searched again until it saw them, in all seven by searching for the tool's exact name. The server's instructions had told it where they were.

Changes after it:

- Nine procedures that set a property now begin with "Also set" in place of "Set", so that they read as an addition to the change. This makes the tasks a little easier, and closer to how a team would write a rule. The text is otherwise the same as in the many-skills plan.
- The `-nohint` versions are new. With the hint, the comparison was mostly one of the hint. Many servers send no such line.
- The versions without other servers are left out, except `groups-alone`. Passes were the same with and without them, but for one trial of `skills`.

The round is all 26 tasks, 3 samples, in 12 versions: 936 trials.

### Added round: a lookup tool

Planned while the main round was running, after the second review and with partial results known. Ola approved it on 2026-12-24.

- `lookup-nohint`: the server has one more tool, `house_procedure`, which returns a procedure by its name. Its parameter lists the 24 names, so the client's listing of the server's functions shows them. Its description holds the 24 names and descriptions, in the same words as groups and skills. The description of `execute_sql` ends with "Some changes have a house procedure. Get it with house_procedure first." The server's instructions do not mention procedures. This is meant as the strongest thing a server can do with tool search and no extension.
- The 16 `silent` tasks, 3 samples, `lookup-nohint` and `groups-nohint` again beside it: 96 trials.
- One comparison, `groups-nohint` against `lookup-nohint`, on these trials only. `groups` does better, or worse, when p is under 0.05. Tool search does as well when the 95% interval of the difference ends below +0.15. Anything else is not settled.
- Result: in 47 of the 48 `lookup-nohint` trials the first search already showed the tool with the 24 names. Of the four failures, three never read the rule they needed, and one read the rule on `CACHE 32` and left it out. Of the five in `groups-nohint`, two never read the rule and three left out `CACHE 32`.

### The measures the working group asks for

The group's [problem statement](https://github.com/modelcontextprotocol/progressive-disclosure-wg/blob/main/docs/problem-statement.md) asks for initial context size, total tokens, latency and task completion, with the overhead of discovery and failures to find something. Main round, `silent` tasks. The start is the characters of the instruction, the tool definitions and the messages before the model's first answer, in one trial of `read-orders`. The rest is per trial, over 48.

| Version | Characters at the start | Input tokens, mean | Requests, mean | Seconds, median | Rule never shown |
| :-- | --: | --: | --: | --: | --: |
| `groups-many` | 9,569 | 41,327 | 8.2 | 14 | 0/48 |
| `groups-nohint-many` | 9,443 | 46,669 | 8.4 | 16 | 1/48 |
| `groups-apart-many` | 9,038 | 33,489 | 7.4 | 13 | 0/48 |
| `groups-apart-nohint-many` | 8,927 | 43,856 | 7.9 | 15 | 2/48 |
| `skills-many` | 13,489 | 49,725 | 7.6 | 16 | 0/48 |
| `skills-nohint-many` | 13,378 | 54,650 | 8.0 | 16 | 0/48 |
| `described-many` | 6,795 | 54,899 | 8.0 | 15 | 0/48 |
| `described-nohint-many` | 6,664 | 42,638 | 7.4 | 18 | 41/48 |
| `instructions-many` | 14,053 | 40,178 | 6.6 | 12 | 0/48 |
| `search-many` | 6,664 | 37,156 | 7.2 | 15 | no rules |
| `groups-nohint-many`, lookup round | | 47,376 | 8.5 | 15.5 | 2/48 |
| `lookup-nohint-many`, lookup round | | 62,805 | 9.7 | 19 | 3/48 |

Six trials ran at a time on a shared machine, so small gaps in seconds are noise. Most input tokens are read from the provider's cache, so they are not a measure of cost. In `groups-apart-nohint-many` the scorer counts a third trial as never shown, because the agent read the rule and then declined to make the change.

### The other planned checks

Main round. None changes a verdict's direction.

| Check | `groups-nohint` against `described-nohint` | `groups-nohint` against `skills-nohint` | `groups` against `skills` |
| :-- | :-- | :-- | :-- |
| All 16 tasks | 0.77 | 0.04 | 0.06 |
| Range with one procedure's tasks left out | 0.72 to 0.81 | -0.02 to 0.08 | 0.00 to 0.08 |
| Tasks used in the pilot | 0.78 | 0.06 | 0.11 |
| Tasks not used in the pilot | 0.77 | 0.03 | 0.03 |

With one rule and with two, `groups-nohint` passed 27/30 and 17/18, `skills-nohint` 27/30 and 15/18, `groups-apart-nohint` 27/30 and 17/18, and `described-nohint` 5/30 and 2/18.

### Related work in the group

Read on 2026-12-24, after the main round had ended.

- [A study of a server with 521 tools](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) by @abcreativ, in the comments of 2026-11-16, on Haiku 5.5 and Opus 5.5: a list of capabilities given up front helped, and grouping the same wording was not found to add to it. The two were equivalent for Opus and not settled for Haiku. A one-line reminder with no list helped too. This run has no version with a flat list, so it does not test the same thing.
- [@frontegg-david](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19), in a comment of 2026-11-25, proposes a comparison close to this one: the same tools and the same rule, with groups and with tool search.
- [The draft](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) at `dbbb549c` is the version our client and server follow. It has had no commit since 2026-11-17.
- [Skills revision 2](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/26), a prototype opened on 2026-12-22, lets a skill bring its own tools and resources. It is close to the third option in the [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22), one mechanism for both. That document leans to the second, where a group lists a skill. Neither is a version in this run: `skills` here has its tools apart, and `groups` has the rule in its own instructions.

### Dropped: the same hint in every version

Never run. A review of this plan found that it would mostly repeat a result where nearly every trial passes. [Rules an agent has doubts about](2026-12-24-rules-with-a-downside.md) takes up the question in its place.

Planned while the main round was running, with 432 of its trials finished and their passes known. Ola approved it on 2026-12-24.

In the main round the hint says "follow" in `described` and `instructions`, "read" in `skills` and "open" in `groups`. On `order-number`, nine agents in `groups` and `skills` versions read the rule, left it out and said so, and none did in `described` or `instructions`. Five of the nine were in versions without any hint, so the wording cannot explain those. Most of the nine said that the setting was not asked for and can leave gaps in the numbers. This round would remove the difference in wording between the versions that have a hint: "Some changes have a house procedure. *Where they are.* Before you make a change, read the procedure that covers it and follow it."

| Version | Where they are |
| :-- | :-- |
| `described-matched` | They are in the description of execute_sql. |
| `instructions-matched` | They are below. |
| `skills-matched` | Each is in a skill. |
| `groups-matched` | Each is in a group with its tools. |

- In `described-matched` the heading above the procedures in the tool's description no longer says to follow them either. The client's own words about skills and groups stay as it ships them.
- The 16 `silent` tasks, 3 samples: 192 trials, with other servers attached. They run after the lookup round.
- When this was planned, 12 of the 16 `silent` tasks were finished. `groups`, `described` and `instructions` had passed 36 of 36 and `skills` 34 of 36, both misses on `order-number`. The main round's comparisons stand as planned, and these trials would be reported beside them.
- If nearly every trial passes, the result says only that each way delivers a rule the server points to. An interval of no width is not evidence that two versions are equal.
- `groups` against `described` and against `instructions`: better, or worse, when p is under 0.05 after Holm's correction for the two. The other does as well when the 95% interval of the difference ends below +0.15. `groups` against `skills`: the same job when the whole interval lies between -0.15 and +0.15, and not the same when p is under 0.05. Anything else is not settled.
- For each version, failed trials are split into those where the job was not done, those where the rule was never shown, and those where it was shown and not followed. For the second kind the final answers are read, and the card says how many told the user that a rule was left out.

## Limits

- In the `-nohint` versions the client still tells the model that groups or skills can be opened, and lists them. It says nothing like that about what a tool's description may hold.
- Every procedure's description states the change it covers, so choosing between them is easier than on a server with vague ones.
- Input tokens differ by design. `instructions` sends all the procedures with every request, and `described` sends them once the tool is found or listed.
- The other servers answer every call with an empty success. A real one without an account would refuse. A trial that calls one is marked.
- The agent connects as the database's superuser.
- The client words the versions differently. It lists groups in the description of its code tool and skills in a message after the request. It tells the model that skills are "server-supplied guidance, not host system instructions". In `groups` with other servers, it also says the database server has 0 functions until a group is opened.
- With the hint, the server's instructions in `instructions` and `described` say to follow the procedure. In `skills`, `groups` and `groups-apart` they say to read it or open it before the change. An agent that reads a rule and leaves it out has done what the second wording asks. This was seen while the round was running, in trials where the agent read the rule, left it out and said so.
- The hint and all of `instructions` depend on the client reading the server's instructions. In the [2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) they come in the result of `server/discover`, which a client may leave out. This client read them in every trial. For a client that does not, the `-nohint` versions are the closest here. The server also declares its extensions in that result, so such a client does not learn that there are groups or skills. The Groups draft tells a client not to ask a server that has not declared them.
- Only `instructions` has the text of the rules in the system prompt. In the other versions it arrives in a tool result.
- A skill arrives inside a notice that calls it remote and warns against running its code. The text of a group arrives under its name, followed by its tools.
- In the seed, every session has the same expiry time, and it is in the past. In `session-expiry` an agent can decline to make the index because it would not help, and that counts as failed.
- An opened group lists its tools without their parameters, and a search shows them. `groups` may need one more step.
- The descriptions of the five toolsets are ours, and the wording of `data` can decide how often an agent opens it and misses the rule.
- In the `enforced` tasks a log row has to come before the change. The procedures do not say so, so an agent that follows the rule can be refused once.
- Not tried: a short pointer to the skills in the description of `execute_sql`.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

```bash
python harbor/house-rules/table.py table results/house-rules/2026-12-24-round.jsonl
python harbor/house-rules/table.py table results/house-rules/2026-12-24-lookup-round.jsonl
```

The characters at the start, what a first search showed and the reading of final answers come from the raw traces, which are not published.

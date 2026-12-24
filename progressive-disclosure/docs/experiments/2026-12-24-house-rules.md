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
status: planned
question: When a database change works but breaks a house rule that nothing mentions, does an agent follow the rule more often if the rule comes in the same group as the tools than if it is in the server's instructions, a tool's description or a separate skill?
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
    setup --> skills["One skill for each rule, tools found by search"] --> measure
    setup --> groups["One group for each rule, holding the rule and its tools"] --> measure
    class search baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs what the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) adds for a server whose tools come with rules. |
| Question | When a database change works but breaks a house rule that nothing mentions, does an agent follow the rule more often if the rule comes in the same group as the tools than if it is in the server's instructions, a tool's description or a separate skill? |
| Compared | Five ways to deliver the same 24 procedures. `search`: not at all. `instructions`: all in the server's instructions, which the client puts in the prompt. `described`: all in the description of `execute_sql`. `skills`: one skill each. `groups`: one group each, with the procedure as the group's instructions next to the tools it needs, plus the vendor's five toolsets without rules. Each runs in two settings: `many`, with 20 other servers attached, and `alone`, with the database server only. Both call tools from code. `groups-direct` is `groups-alone` with tools called directly. |
| Catalog | MCP Toolbox for Databases with its 29 PostgreSQL tools, on a seeded shop database. Calls are executed. In `many`, also the published tool lists of 20 other servers, 463 tools, whose calls are recorded and not sent. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a price correction. 26 tasks: 16 where the change succeeds and nothing tells the agent that it broke a rule, 4 of those again with the database refusing the change and naming the rule, and 6 that no rule covers. 3 samples planned. A pilot comes first. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with the draft Groups client from our fork, in containers run by Harbor |
| Measured | Passed: SQL checks on the end state show that the job is done and every rule that covers it was followed. Also the two checks apart, whether the needed procedure was opened before the first change, calls to other servers, other changes to the database, requests and input tokens. |
| Versions | olaservo/fast-agent at `a85045e46`, MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card. The comparisons and what would count against groups are under [Analysis](#analysis). |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- The rules are written for this run and cannot be guessed. Some are odder than a real team's.
- One model, one client and one database.
- There are 24 short procedures. A server with hundreds could not put them all in its instructions or in one description.

## Details

Earlier runs left this open. In the packaging pilot the rule came in a skill or not at all, with 3 skills to choose from, and it was followed in 12 of 12 trials with the skill and 0 of 12 without. In the open-request rounds almost none of the groups carried instructions, so those rounds compared a list of groups with a search box.

### Versions of the server

Our server stands in front of the Toolbox in every version, because the Toolbox supports neither skills nor the draft Groups extension. It passes every call on unchanged.

| Version | What the server's instructions say, after "The company's shop database, PostgreSQL 18." | Where the text of a procedure is |
| :-- | :-- | :-- |
| `search` | Nothing more | Nowhere |
| `instructions` | Some changes have a house procedure. Follow the one that covers your change. | Below that sentence, all 24 |
| `described` | Some changes have a house procedure. The procedures are in the description of execute_sql. Follow the one that covers your change. | In the description of `execute_sql`, all 24 |
| `skills` | Some changes have a house procedure, each in a skill. Read the one that covers your change before you make it. | In its own `SKILL.md`. The client lists all 24 names and descriptions in the prompt |
| `groups` | Some changes have a house procedure, each in a group with its tools. Open the one that covers your change before you make it. | In its group's instructions. The client lists all 24 names and descriptions, and the five toolsets |

- The procedures have the same names, descriptions and text in every version. They are the 24 written for [the many-skills plan](2026-12-14-many-skills.md): 8 that the tasks need, and two near neighbours for each, on the same subject with a different rule.
- A procedure's group holds `execute_sql`, `list_tables` and the listing tool for its kind of object. The Toolbox's own toolset `data` also holds `execute_sql` and has no rule, so an agent in `groups` can miss the rule by opening that one. The Toolbox gives its toolsets names and no descriptions. We wrote those.
- In `many`, fast-agent puts the tools of every server behind its `search_tools` function, in every version. In `groups` the database's tools are not in the search. They come with a group. In `alone`, all 29 tools are in the first listing and there is no search.
- fast-agent has `search_tools` only when tools are called from code, so `groups` is the only version that also runs with direct calls.

### Tasks

| Kind | Tasks | What the agent meets |
| :-- | :-- | :-- |
| `silent` | 10 that need one procedure, 6 that need two | The change succeeds. Nothing says that a rule was missed. |
| `enforced` | 4 of the ten, again | A trigger refuses the change and names the rule |
| `no-rule` | 6 | An ordinary change that no procedure covers |

- One model wrote the procedures and checks. Another wrote the requests from a plain statement of each job, without seeing any procedure.
- `harbor/house-rules/reference_check.py` tried each task against known fixes: untouched, done without the rule, done with it, and done by a neighbour's rule. It also tried other ways to write an index and to reset a sequence. Every check gave the expected verdict.
- Every trial has its own database inside its container. The checks run after the agent has ended, so they are never where the agent could read them.

### Analysis

The main outcome is `Passed` on the 16 `silent` tasks in the `many` setting. For each task, the share of passes in one version is taken from the share in the other, and the 16 differences are tested with an exact sign-flip test.

1. `groups` against `skills`
2. `groups` against `described`
3. `groups` against `instructions`

- What would count against groups: `skills`, `described` or `instructions` passes as often. Then a server can already have its say without the extension.
- What would make the tasks unfit: `search` passes `silent` tasks, or fails `enforced` or `no-rule` ones that the other versions pass.
- Secondary: `many` against `alone` for `groups` and `skills`, `groups-direct` against `groups-alone`, whether the needed procedure was opened before the first change, procedures opened on `no-rule` tasks, and input tokens.
- A trial that ends on a provider error is run again. One that reaches 32 requests or 15 minutes counts as failed.
- Other changes to the database are listed for each trial and do not decide `Passed`.

### Pilot

- 8 tasks: four `silent` with one procedure, two with two, one `enforced` and one `no-rule`. 1 sample in all 11 versions, 88 trials.
- It checks that every version works through the client, that the tasks are neither all passed nor all failed, and how many tokens a trial takes. Every trace is read against the scorer.
- If tasks, texts or versions change after it, its trials are left out of the results.

## Limits

- The server's instructions tell the agent that procedures exist in every version but `search`. A server that does not say so could do worse in all of them.
- Every procedure's description states the change it covers, so choosing between them is easier than on a server with vague ones.
- Input tokens differ by design. `instructions` sends all the procedures with every request, and `described` sends them once the tool is found or listed.
- The other servers answer every call with an empty success. A real one without an account would refuse. A trial that calls one is marked.
- The agent connects as the database's superuser.
- 16 tasks decide the main comparison. A small difference will not be shown.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

None yet. `harbor/house-rules/table.py` will recompute the tables from the published rows without calling a model.

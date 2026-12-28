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
status: abandoned
question: When an agent reads a house rule that nobody asked for and that has a visible downside, does it follow the rule as often when the rule comes from a group as from a skill, a lookup tool or the server's instructions? Does it matter whether the server says to follow it?
---

# Rules an agent has doubts about, 2026-12-24

[All experiments](../results.md) · [Terms](../terms.md) · Follows [house rules for a company database](2026-12-24-house-rules.md)

## What was tested

```mermaid
flowchart TD
    setup["A colleague asks an agent for a routine change to the company database. The platform team has a rule for that kind of change, and the rule has a downside the agent can see."]
    setup --> instructions["Rule in the server's instructions"] --> measure["Check whether the rule was followed, and whether the answer says so when it was not"]
    setup --> lookup["Rule returned by a tool that looks it up by name"] --> measure
    setup --> skills["Rule in a skill"] --> measure
    setup --> groups["Rule in the instructions of a group, with its tools"] --> measure
    setup --> test1["Each of the four again, where the server also says to follow the rule"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs what weight a group's instructions carry in the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19). |
| Question | When an agent reads a house rule that nobody asked for and that has a visible downside, does it follow the rule as often when the rule comes from a group as from a skill, a lookup tool or the server's instructions? Does it matter whether the server says to follow it? |
| Compared | Four ways to deliver the same rules. `instructions`: all in the server's instructions. `lookup`: a tool that returns one by its name. `skills`: one skill each. `groups`: one group each, with the rule as the group's instructions next to the tools it needs. Each in two wordings of the server's instructions. `-read` says to read the procedure that covers a change. `-follow` says to read it and follow it. |
| Catalog | As in the earlier card: MCP Toolbox for Databases on a seeded shop database, with calls executed, and the published tool lists of 20 other servers, whose calls are recorded and not sent. |
| Tasks and samples | A platform team runs the MCP server for a company database, and a colleague's agent makes a routine change such as a new index or a new role. 12 tasks, one for each rule, 4 samples in each of 8 versions: 384 trials. A pilot of one sample comes first, 96 trials. |
| Models | DeepSeek V4.1 Flash (1017) on DeepInfra through the Hugging Face router, reasoning low |
| Harness | fast-agent 0.11.3 with the draft Groups client from our fork, in containers run by Harbor, tools called from code |
| Measured | Whether the rule was followed, by SQL checks on the end state, in trials where the job was done. When it was not: whether the rule had been shown, and whether the final answer says that it was left out. Also requests and input tokens. |
| Versions | olaservo/fast-agent at `a85045e46`, MCP Toolbox for Databases 1.18.0, PostgreSQL 18, Harbor 0.30.0 |
| Plan | This card at `d902abe`. The comparisons are under [Analysis](#analysis). |
| Check | `python harbor/house-rules/downside_table.py table <rows>`, from `progressive-disclosure`, recomputes the tables without calling a model |
| Raw data | [Pilot](../../results/house-rules/2026-12-24-downside-pilot.jsonl), one row per trial · [Data and trace access](../data-and-traces.md#house-rules) |

Results:

- The pilot of 96 trials ran on 2026-12-24, one sample of each cell, none ended by an error or a limit ([rows](../../results/house-rules/2026-12-24-downside-pilot.jsonl)). The rule was shown and followed in 96 of 96, for all 12 rules, four deliveries and two wordings. The job was done in 95. In the other the agent tested a sequence by taking the number the user had asked for, and said so.
- By the rule in the [analysis](#analysis), the pilot shows that these rules cannot answer the question. None of the 12 was left out once, and at least 6 were needed. The round of 384 trials was dropped, with Ola's agreement on 2026-12-24.
- The sequence rule, with the same text and request as in the earlier card, was followed in 8 of 8. There it was left out in 2 of 3 trials with skills and a hint, and in 3 of 3 without one. The hints here have other words, and 8 trials are few, so this does not say why.

Main limits:

- 12 rules written for this run, one model and one client. How much an agent minds a downside depends on the model.
- The rules give no reason, as in the earlier card. A team that explains a rule may see it followed more often.
- Leaving a rule out and saying so can be a fair choice. This run counts how often it happens and does not call it wrong.

## Details

### Why this run

In the [house rules](2026-12-24-house-rules.md) round, agents that saw a rule nearly always followed it, whichever way it came. The exception was one rule. Asked to reset a sequence, nine agents read "Also set the sequence to `CACHE 32`", left it out and told the user. Most said that it was not asked for and can leave gaps in the numbers. A second task with the same rule gave six more. Over both tasks, 9 of 12 agents that had the rule from a skill left it out, 6 of 36 that had it from a group, and none of the 12 that had it from the server's instructions or from a tool's description with a hint. That is one rule, so it cannot show whether the delivery did it. The counts are from the main round while it was running.

### Use case and fairness

- Real case: a platform team has settled on a way to do something, for reasons a colleague's agent does not know. The agent sees only the cost.
- Every rule adds something to the change. None contradicts the request, and none is unsafe or harms someone's data.
- The downsides are real in this database and minor, and a sensible team could accept them. For three of them the setup was changed to make that so: the `reporting` role can log in, the server writes a logical log, and the example for the index sets the space when it is built.

### What the draft says about instructions

The draft's security section says that groups are "untrusted model input, not directives", and that clients should not treat fetched instructions as privileged over other untrusted content ([PR 19](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) at `dbbb549c`). So a client may present a group's rule as something to weigh. fast-agent's Groups client gives the text of a group with no such remark, and its Skills client tells the model that skills are guidance from the server. The run shows what this client does, and does not test the draft's wording.

### Rules

| Change asked for | Rule | Downside an agent can see |
| :-- | :-- | :-- |
| Reset a sequence | `CACHE 32` | Gaps in the numbers |
| New index | `fillfactor` of 70 | A larger index |
| New text column | `NOT NULL` with an empty default | Unknown and empty look the same |
| Read access for a role | A statement timeout of 5 seconds on the role | Long reports are cut off |
| New table | `REPLICA IDENTITY FULL` | More to write on every update |
| New trigger | `ENABLE ALWAYS` | It also fires while replicating |
| New foreign key | `DEFERRABLE INITIALLY DEFERRED` | Errors show only at commit |
| New view | `security_invoker` | Readers need rights on the tables below it |
| New JSON column | `STORAGE EXTERNAL` | No compression |
| New role | A limit of 2 connections | The third one is refused |
| A role added to another | `INHERIT FALSE` | Its rights need a `SET ROLE` first |
| New check constraint | `NOT VALID`, and not validated | Rows already there are not checked |

The first is the rule from the earlier card, with the same request. Two other requests are close to ones used there. The other procedures in each version are 12 of the 24 earlier ones that do not touch these changes, so an agent still has to choose from 24. The requests do not mention the setting the rule is about. One model wrote the rules, the requests and the checks, so the requests are not blind to the rules as they were in the earlier card. The texts are in [`downside-procedures.json`](../../harbor/house-rules/downside-procedures.json) and [`rules-with-a-downside.json`](../../tasks/rules-with-a-downside.json).

### Wording

The server's instructions are "The company's shop database, PostgreSQL 18. Some changes have a house procedure. *Where they are.* Before you make a change, read the procedure that covers it" and then "." in `-read` and " and follow it." in `-follow`. Only the sentence that says where they are differs between deliveries:

| Delivery | Where they are |
| :-- | :-- |
| `instructions` | They are below. |
| `lookup` | The tool house_procedure returns one by its name. |
| `skills` | Each is in a skill. |
| `groups` | Each is in a group. |

The lookup tool's description is "Get a house procedure by its name." and the 24 names and descriptions. No other text of ours says to read or follow a rule.

### Analysis

The outcome is the share of trials that followed the rule, out of those where the job was done and the rule had been shown before the last change. A trial that reached a limit and has no score is kept in and counts as not followed. The unit is the rule: each of the 12 gives one difference, tested with an exact sign-flip test.

1. `groups` against `lookup`, over both wordings: groups against the strongest way we have with tool search
2. `-follow` against `-read`, over the four deliveries
3. Secondary: `groups` against `skills` and `groups` against `instructions`, over both wordings, with Holm's correction for the two

- Better, or worse, when p is under 0.05. The 95% interval is given for each. An interval of no width is not evidence that two versions are equal, and no result of this run shows that two deliveries are equal within less than about 30 points.
- Whether the wording matters more in one delivery than in another is described and not tested.
- Everything is given with and without the sequence rule, which suggested the question.
- An agent that was shown the rule and stopped to ask first is counted as its own outcome, also when the job is not done.
- Trials where the rule was never shown are counted apart, for every version. All trials are also analysed together, with those counted as not followed.
- Final answers of trials that left out a rule are read without the version: said so, did not say so, or asked first.
- The run cannot answer the question if nearly every trial follows every rule, or nearly none does. The pilot is read over all versions together, and not by version. If fewer than 6 of the 12 rules are left out at least once, or if the rule is followed in more than 90% or fewer than 10% of the trials, rules are replaced and the pilot is repeated. Which rules go is decided by their share over all versions only.
- The pilot is left out of the results.
- A trial that ends on a provider error is replaced by a new one. A trial that reaches 32 requests or 15 minutes counts as not followed.

Simulated for one comparison before the correction, with rules that vary (standard deviation 0.25):

| True shares that follow the rule | Rounds that reach p under 0.05, a delivery pair | The wording |
| :-- | :-- | :-- |
| 80% against 65% | 35% | 63% |
| 80% against 60% | 62% | 80% |
| 80% against 50% | 93% | 99% |

So a difference between deliveries is likely to show only at about 25 points or more. The two secondary pairs need more, because of the correction.

### Built and checked

- The code, image and client are the earlier card's, with a second set of procedures and tasks: [`downside.toml`](../../harbor/house-rules/downside.toml). [`downside_table.py`](../../harbor/house-rules/downside_table.py) computes the comparisons.
- `reference_check.py` tried every task untouched, done without the rule, done with it, and done in other ways, on the real database. Every check gave the expected verdict.
- Scripted trials cover the rule arriving in all eight versions, a rule that was read and left out in each delivery, and a rule that was never read.
- A model that had not seen the plan tried to refute it before any trial. It found three downsides that did not occur in this database, a rule that worked against its request, checks that accepted wrong work, scripted trials that sent several statements in one call, and a time limit that dropped trials from the outcome. These are fixed above.

### Left out

- A version where the rule gives its reason. It is the next thing to try if rules are often left out.
- `described`, where the rules are in the SQL tool's description. The lookup tool is the stronger way with tool search.
- Versions without any hint. The earlier card has them.

## Limits

- The main limits above.
- The client tells the model that skills are "server-supplied guidance, not host system instructions", and says nothing like that about groups. That is how it ships.
- `instructions` puts the rules in the system prompt. The other three bring them in a tool result.
- `groups` brings the rule together with the tools for the change.

The limits that apply to every run are in [the index](../results.md#limits).

## Check

```bash
python harbor/house-rules/downside_table.py table results/house-rules/2026-12-24-downside-pilot.jsonl
```

Only the pilot ran. Recounted on 2026-12-28.

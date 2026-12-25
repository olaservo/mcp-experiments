---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/claude-code
  - harness/codex
  - harness/opencode
  - harness/fast-agent
  - model/haiku-5-5
  - model/gpt-6-luna
  - model/deepseek-v4-1-flash
date: 2026-12-24
status: planned
question: Does the way a server delivers its rules change how often an agent follows them in Claude Code, Codex and OpenCode, as those clients ship?
---

# House rules in other clients, 2026-12-24

[All experiments](../results.md) · [Terms](../terms.md) · Follows [rules an agent has doubts about](2026-12-24-rules-with-a-downside.md) and [house rules for a company database](2026-12-24-house-rules.md)

## What was tested

```mermaid
flowchart TD
    setup["A platform team's database server has house rules. Colleagues use it from whichever coding agent they have, and ask for routine changes."]
    setup --> instructions["Rule in the server's instructions"] --> measure["Check whether the rule reached the model and whether it was followed"]
    setup --> lookup["Rule returned by a tool that looks it up by name"] --> measure
    setup --> skills["Rule in a skill, where the client reads skills from servers"] --> measure
    setup --> groups["Rule in a group, in clients with our added support"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs what the draft [Groups extension](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/19) would add for servers used from several clients. |
| Question | Does the way a server delivers its rules change how often an agent follows them in Claude Code, Codex and OpenCode, as those clients ship? |
| Compared | The deliveries of the earlier card in each client that has them. `instructions`: all rules in the server's instructions. `lookup`: a tool that returns one by its name. `skills`: one skill each. `groups`: one group each, only where our own code adds support, and reported apart. See [What each client does](#what-each-client-does). |
| Catalog | As in the earlier cards: MCP Toolbox for Databases on a seeded shop database, with calls executed, and the published tool lists of 20 other servers, whose calls are recorded and not sent. |
| Tasks and samples | A platform team runs the MCP server for a company database, and colleagues use it from their own coding agents for routine changes. The 12 tasks of the earlier card, or those its pilot leaves in, 2 samples: 528 trials in the 22 cells below. A pilot of one cell for each client comes first. |
| Models | Haiku 5.5, GPT-6 Luna and DeepSeek V4.1 Flash. See [Clients and models](#clients-and-models). |
| Harness | Claude Code, Codex CLI, OpenCode, and fast-agent with the draft Groups client from our fork, in containers run by Harbor. Versions are pinned at the build. |
| Measured | Whether the rule was in a message to the model before its last change, whether it was followed, whether the answer says so when it was not, and what the model saw before its first search. Also requests and input tokens. |
| Versions | Not decided. Read for this plan: Claude Code's docs on 2026-12-24, Codex at `f8cc658d46`, OpenCode at `c2055e432b`. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

- The [pilot in fast-agent](2026-12-24-rules-with-a-downside.md) followed these rules in 96 of 96 trials. The tasks need to be chosen again before this is built, for the cases where a client may not show the model a rule.

Main limits:

- Clients differ in their prompts, built-in tools and search, so a difference between two clients has no single cause.
- None of the three supports Groups as it ships. A result for `groups` is about added code in that client.
- Two samples, so only large differences can show.

## Details

### What each client does

From the source and docs. No session was run for this table.

| | Server's instructions | Tool search | Skills from a server | Groups |
| :-- | :-- | :-- | :-- | :-- |
| Claude Code | Given to the model, cut at 4,096 characters | On. The model first sees every tool's name | In an interactive session with a Claude model, and not with `claude -p` | No. Our mod adds them |
| Codex | Before a search, the first line, cut at 250 characters. The rest comes with a search result | On for models whose entry in its model list says so. The model first sees server names and that line | No | No |
| OpenCode | In the system prompt. No cut found | Inside its code mode. The model first sees server names | Yes | No. A [fork](https://github.com/soyuka/opencode/tree/feat/mcp-groups) by @soyuka adds them |
| fast-agent, our fork | In the system prompt | Inside its code mode. The model first sees server names | Yes | Yes |

What this means for the rules as they are now:

- The server's instructions with all 24 procedures are 6,202 characters. Claude Code would cut them in or after the 16th. They are sorted by name, so five of the 12 rules under test are lost: `role-membership`, `sequence-reset`, `table-index`, `table-reads` and `text-column`. Codex would show the hint, which is 171 characters, and none of the rules until a search. The text stays as it is, because a team would write it once for every client, and the card reports which rules arrived.
- In Claude Code the name `house_procedure` is visible from the start. In the others it has to be found.

### Clients and models

Each client runs a small model of its own maker, which its maker supports. OpenCode and fast-agent run the same models, so that a client can be compared with another on one model.

| Client | Haiku 5.5 | GPT-6 Luna | DeepSeek V4.1 Flash |
| :-- | :-- | :-- | :-- |
| Claude Code | `instructions`, `lookup`, `groups` | - | - |
| Codex | - | `instructions`, `lookup` | - |
| OpenCode | `instructions`, `lookup`, `skills` | the same three | the same three |
| fast-agent | all four | all four | in the earlier card |

DeepSeek in Claude Code or Codex is left out. Anthropic does not support other makers' models in Claude Code, and in Codex a model that is not in its list gets no tool search.

### Analysis

1. Within each client and model, `lookup` against `instructions`, and against `skills` where there are skills. The unit is the rule, as in the earlier card.
2. On one model, each client against fast-agent for the same delivery. This is described and not tested.
3. For each cell, how often the rule reached the model. A rule that never arrived is told apart from one that was left out.

`groups` in Claude Code is compared with the two others in Claude Code and is marked as our mod.

### Before a build

- The server has to speak the 2026-07-28 protocol and the older handshake. Codex uses the older one by default.
- Built-in shell and file tools are switched off where the client can do that, and the container has no other way to the database than the server.
- A logging proxy in front of the model API records what each client sends, so that "the rule reached the model" is read the same way in all of them.
- Codex has no cap on turns that we found, so the time limit is the cap there.

### Not decided

- Whether it uses one hint or both. That waits for the earlier card's results. If the wording does not matter there, only `-follow` runs.
- Whether `groups` in OpenCode runs on @soyuka's fork, read at `98b19409d` of 2026-11-28 and not tried. It has its own way to find groups, a search tool.
- Whether skills in Claude Code are worth a separate interactive run in a terminal.
- The keys: one for Anthropic and one for OpenAI, made for experiments and with a spend limit.

## Limits

The main limits above, and the limits of the earlier card. The limits that apply to every run are in [the index](../results.md#limits).

## Check

None yet.

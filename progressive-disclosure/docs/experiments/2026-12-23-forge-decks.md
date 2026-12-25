---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
date: 2026-12-23
status: planned
published: false
question: When a server has both tools and skills for the same jobs, does an agent do a job right more often when each group holds a skill together with its tools than when tools and skills are listed apart?
---

# Decks and cards in Forge, with tools and skills together, 2026-12-23

[All experiments](../results.md) · [Terms](../terms.md)

## What was tested

```mermaid
flowchart TD
    setup["A Magic player asks an agent to find or change a deck and have it ready to play in Forge."]
    setup --> flat["Forge's tools in tools/list and its skills in skills/list, as the server ships"] --> measure["Check the saved deck file by script. Record skills and tools used, requests and input tokens."]
    setup --> grouped["One group for each job, with its skill and its tools"] --> measure
    setup --> search["As the first, with the client's tool search on"] --> measure
    class flat baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Context | Informs how groups and Skills over MCP should relate, in the working group's [positioning document](https://github.com/modelcontextprotocol/progressive-disclosure-wg/pull/22). |
| Question | When a server has both tools and skills for the same jobs, does an agent do a job right more often when each group holds a skill together with its tools than when tools and skills are listed apart? |
| Compared | `flat`: the server as it ships, with tools in `tools/list` and skills in `skills/list`. `grouped`: one group for each job, holding that job's skill and tools. `search`: as `flat`, with the client's tool search on. Each alone and with other servers connected. Also `no-skills`, to see whether the skills matter at all. |
| Catalog | [forge-mcp-server](https://github.com/olaservo/forge-mcp-server), with tools for decks, the lobby, drafts, games and hosting, and six skills, and [scryfall-mcp-app](https://github.com/olaservo/scryfall-mcp-app), with five tools for cards, rulings and rules. Both are in use for real games. Deck calls are real and write files in the container. Card lookups are answered from saved data. |
| Tasks and samples | The use case is a player who wants a deck ready to play. The agent finds, checks or changes a deck and saves it in Forge. No games are played. Number of tasks and samples not decided. |
| Models | Not decided |
| Harness | fast-agent with the draft Groups client from our fork, in the container kit |
| Measured | Passed: a script reads the saved deck and checks what the request asked for, such as format, size, colours, and which cards are in or out. Also whether the job's skill was read before its tools were used, wrong tools used, requests and input tokens. |
| Versions | Not decided. A release of each server is pinned before the pilot. |
| Plan | This card. The comparisons are under [Analysis](#analysis). No predictions yet. |
| Check | None yet |
| Raw data | None yet |

Results:

- Planned. No runs yet.

Main limits:

- We wrote both servers and the skills, so they may suit agents more than most servers do.
- Models know many cards and formats. Tasks have to need a card newer than the model, a deck that is only in the folder, or a rule of Forge's own.
- The groups are ours. The server does not ship any.

## Details

### Why this server

In the other experiments a group holds only tools or only pages. Here each skill is about one job and names the tools for it, so a group with both is a natural fit:

| Group | Skill | Tools, first idea |
| :-- | :-- | :-- |
| Decks | `forge-deck` | `forge_decks`, `forge_deck_search`, `forge_deck_save`, `forge_lobby_deck` |
| Draft | `forge-drafter` | `forge_draft_*` |
| Play | `forge-player` | `forge_game_*`, `forge_wait`, `forge_chat` |
| Copilot | `forge-copilot` | `forge_copilot_view` |
| Name | `forge-name` | `forge_name_ideas`, `forge_lobby_name` |
| Feedback | `forge-feedback` | None |

Connecting, hosting and the lobby are used by several jobs. Whether they are in more than one group is part of the design.

### Tasks

- Kinds of request: pick a deck from the folder that fits a description, make a deck legal for a format, swap cards by a rule, and turn a pasted list into a saved deck.
- Each request needs both servers, or a detail that only the skill has.
- The checks use Forge's card data and saved Scryfall data. No task is scored by whether a deck is good.
- A separate model writes the tasks and is not told what is compared.

### Data

- The container has no network, so deck sites and Scryfall are not called. Card lookups come from a saved copy, and `forge_deck_search` answers from recorded results.
- Card names and card text belong to Wizards of the Coast. Published results have card names and IDs, and no card text or images.
- Decks from people's own folders are used only if their owner agrees.

### Analysis

The unit is the task. Differences are paired by task.

1. `grouped` against `flat`, on passing and on reading the skill first.
2. `flat` against `no-skills`. If the skills make no difference, the first comparison cannot show one through them.
3. `grouped` against `search`, with other servers connected.

### Not decided

- How a group refers to a skill. The Groups draft has fields for tools, prompts and resources, so the skill's file would be a resource in the group.
- Whether the two servers have enough tools to need any of this when no other server is connected.
- Playing a game or a draft. They are long and hard to score, so they are left for later.

## Limits

- The main limits above.
- One client.

## Check

None yet.

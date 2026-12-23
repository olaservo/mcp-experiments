---
survey_format: 1
tags:
  - survey-card
  - topic/client-behavior
  - method/source-read
  - method/run
date: 2026-12-13
status: not-reviewed
published: false
question: What does each client do to its skills catalog as the number of installed skills grows?
---

# How clients limit their skills catalog, 2026-12-13

[All surveys](../../README.md)

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | What does each client do to its skills catalog as the number of installed skills grows? |
| Sample | Use case: someone who installs or publishes many skills needs to know whether each one still reaches the model. 7 open source agent clients that load Agent Skills from disk. NemoClaw has a source note and is not placed in this table. |
| Method | Source read at the commits below. For some clients the project's own formatter or tests were also run against seeded skill folders, as listed under [How each reading was checked](#how-each-reading-was-checked). |
| Answers | `No budget`: every installed skill adds a full entry and nothing is trimmed or dropped. `Clip`: every description is cut to a fixed length, and every skill is still listed. `Budget and ladder`: the catalog has a fixed budget, and entries are shortened and then left out to stay within it. |
| Versions | Last verified on 2026-12-13. The commit for each client is in its row. |
| Kept current | The source notes and the two figure pages are on [canimcp.io/skill-catalogs](https://canimcp.io/skill-catalogs), with a [changelog](https://github.com/olaservo/canimcp/blob/main/research/skill-catalogs/CHANGELOG.md). This file is the 2026-12-13 reading. |
| Check | Each Evidence cell links the client's source note, which cites files and lines at the commit in the row. |
| Sources | [Source notes](https://canimcp.io/skill-catalogs), [How harnesses bound their agent skills catalog](https://canimcp.io/skill-catalogs/regimes), [What a constructed skills catalog looks like](https://canimcp.io/skill-catalogs/constructed) |

Findings:

- `No budget`, 4 of 7: fast-agent, goose, opencode and pi.
- `Clip`, 1 of 7: Hermes Agent. `Budget and ladder`, 2 of 7: Codex and OpenClaw.
- All 7 put each skill's `name` in context. All but Codex add the `description` by default.
- None of the 7 ranks its catalog by relevance to the current task. The two with a budget decide what stays by size.
- Both clients with a budget say so in the catalog when skills are left out.
- The catalog text is XML elements per skill in pi, opencode, fast-agent and OpenClaw, and one plain line per skill in Codex, goose and Hermes Agent.

Main limits:

- The sample is 7 popular open source clients. It is not a full list.
- The rows describe defaults. Settings change two of them: Hermes Agent's clip length, and OpenClaw's catalog form when its `skills_read` tool is on.
- Whether a shorter catalog changes how often a model uses a skill was not measured.

## Clients

| Client | Answer | What it does | Evidence | Read at |
| :-- | :-- | :-- | :-- | :-- |
| fast-agent | No budget | One full entry per skill, with no cap. | [Source note](https://canimcp.io/skill-catalogs/fast-agent) | [`cb757cc`](https://github.com/evalstate/fast-agent/commit/cb757cc) |
| goose | No budget | One full entry per skill, with no cap. | [Source note](https://canimcp.io/skill-catalogs/goose) | [`b87aff2`](https://github.com/aaif-goose/goose/commit/b87aff2) |
| opencode | No budget | One full entry per skill, with no cap. | [Source note](https://canimcp.io/skill-catalogs/opencode) | [`4fae53fc`](https://github.com/anomalyco/opencode/commit/4fae53fc), dev branch |
| pi | No budget | One full entry per skill, with no cap. | [Source note](https://canimcp.io/skill-catalogs/pi-mono) | [`455dd48`](https://github.com/earendil-works/pi/commit/455dd48) |
| Hermes Agent | Clip | Cuts every description at 60 characters by default, from the first skill. `skills.index_desc_limit` raises the length to at most 1024. | [Source note](https://canimcp.io/skill-catalogs/hermes-agent) | [`c2269ee7`](https://github.com/NousResearch/hermes-agent/commit/c2269ee7) |
| Codex | Budget and ladder | Lists names and paths with no descriptions from the start. Under the budget it shortens paths, then omits skills, and says so in the catalog. | [Source note](https://canimcp.io/skill-catalogs/codex) | [`a7bb008`](https://github.com/openai/codex/commit/a7bb008) |
| OpenClaw | Budget and ladder | Shortens descriptions, then lists names only, then omits skills, and says so in the catalog. Switches to one line per skill when its `skills_read` tool is available. | [Source note](https://canimcp.io/skill-catalogs/openclaw) | [`8244f3991`](https://github.com/openclaw/openclaw/commit/8244f3991) |

## Details

### How each reading was checked

| Client | Check |
| :-- | :-- |
| Codex | Budget asserted by running the render tests |
| fast-agent | Verified against a captured request fixture |
| goose | The state machine, its only loop, was checked |
| Hermes Agent | Rendered output produced by running repo code |
| OpenClaw | Formatter run directly with tsx |
| opencode | The v2 core path, the only one in the binary |
| pi | Formatter run directly with tsx |

### Figures

[How harnesses bound their agent skills catalog](https://canimcp.io/skill-catalogs/regimes) has a figure for each answer, with a slider for the number of installed skills. [What a constructed skills catalog looks like](https://canimcp.io/skill-catalogs/constructed) quotes the catalog text each client writes, and the shortened forms under a budget.

## Limits

- The sample is 7 popular open source clients. It is not a full list.
- The rows describe defaults. Hermes Agent's clip length is a setting. OpenClaw's catalog form changes when its `skills_read` tool is on, and whether that tool is on in a default install was not checked.
- NemoClaw has a source note and is not placed in this table.
- Whether a shorter catalog changes how often a model uses a skill was not measured.
- This file summarises the pages on canimcp.io as of their version 0.3.0. It was not re-read from source when it was written on 2026-12-22.

## Check

Open the source note in a row's Evidence cell. It cites the files and lines at the commit in the row's Read at cell.

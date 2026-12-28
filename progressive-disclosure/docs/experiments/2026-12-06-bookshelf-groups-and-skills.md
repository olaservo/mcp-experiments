---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - extension/skills
  - harness/fast-agent
  - model/haiku-5-5
date: 2026-12-06
status: not-reviewed
published: false
question: With no server instructions, how do Groups and installed Skills over MCP compare for finding and answering questions from books?
---

# Bookshelf with Groups and Skills over MCP, 2026-12-06

[All experiments](../results.md) · [Terms](../terms.md) · [Stock-tools rerun](2026-12-05-bookshelf-stock-tools.md)

## What was tested

```mermaid
flowchart TD
    setup["A reader asks an agent to find a section and answer a question from a technical bookshelf."]
    setup --> groups["Open a book group, a chapter and a section."] --> measure["Check section reads, grade the answer and count requests and tokens."]
    setup --> skills["Read an installed navigation skill and follow its contents link."] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | With no server instructions, how do Groups and installed Skills over MCP compare for finding and answering questions from books? |
| Compared | `groups` lists books with chapters inside. `skills` installs each book’s navigation skill before the run. Both use whole resources and shell access with server instructions off. |
| Catalog | 344 sections of four books as MCP resources |
| Tasks and samples | A reader wants an answer from the shelf. 39 [Handbook questions](../../tasks/bookshelf-tasks.json) and 39 [questions on three other books](../../tasks/bookshelf-shelf-tasks.json), three samples each per arm. |
| Models | Haiku 5.5, low reasoning. Graders Sonnet 5.5 and GPT-6.2 Sol. |
| Harness | fast-agent Groups fork, [runner](../../scripts/bookshelf_fast_agent.py) with 10 iterations |
| Measured | Key section read, correct and wrong answers, input tokens including cache reads, requests and iteration caps |
| Versions | fast-agent `42ebf1e06`, Bookshelf `62bc4c3`. Original evals revisions `7695973`, `7e4e682` and `ef13c4a`. |
| Plan | Added Skills after the no-instructions run. Reused its Groups rows. No preregistered decision rule. |
| Check | `python scripts/bookshelf-stock.py` recomputed the table on 2026-12-28. |
| Raw data | [Trials and grades](../../results/bookshelf/) · [File key](../results-files.md#resultsbookshelf) · [Private answers and trace limits](../data-and-traces.md#bookshelf) |

Results:

- Sonnet credited Groups and Skills in 83 and 76 of 117 Handbook trials and in 82 and 83 of 117 three-book trials. GPT credited 68 and 62, then 77 and 71.
- Groups used about 43% fewer mean input tokens on the Handbook and 40% fewer on the other books. Skills hit the iteration limit in 9 trials and Groups in none.

Main limits:

- These skills were installed locally before use. The comparison does not cover fetching a skill at runtime.
- The skill routes readers through long contents pages. This design cannot separate navigation length from delivery method. Only one answering model ran.

## Details

The client used `/skills add` against the server’s registry, enabled `{{agentSkills}}` and turned off Groups negotiation for that arm. A call mentioned `SKILL.md` in every Skills trial. Every Groups trial called `get_group`. All arms could read whole sections and use the shell for oversized results. There were no server-level instructions or server tools.

Each row has 117 trials. The two grades are Sonnet / GPT. The remaining answers were partial.

| Questions | Arm | Key read | Correct | Wrong | Mean input | Mean requests | Iteration caps |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| Handbook | Groups | 75 | 83/68 | 3/1 | 59,355 | 4.5 | 0 |
| Handbook | Skills | 68 | 76/62 | 11/8 | 103,680 | 6.7 | 7 |
| Three books | Groups | 87 | 82/77 | 2/0 | 56,022 | 4.5 | 0 |
| Three books | Skills | 71 | 83/71 | 6/2 | 93,640 | 6.8 | 2 |

## Limits

Samples repeat the same questions. A correct grade does not establish that a section was used. Both graders are models. The two sets have different books and topics. The Groups rows are shared with [the no-instructions comparison](2026-12-05-bookshelf-stock-tools.md#no-server-instructions) and should be counted only once.

## Check

```bash
python scripts/bookshelf-stock.py
```

Read the four December 6 `noinstr-full-shell` rows. The [script](../../scripts/bookshelf-stock.py) rounds means to the nearest displayed unit. The committed grades support recounting. Regrading needs the original answers. Full message histories were never saved.

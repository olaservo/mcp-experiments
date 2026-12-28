---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/script
  - harness/fast-agent
  - model/haiku-5-5
  - model/opus-5-5
  - model/deepseek-v4-1-flash
date: 2026-12-02
status: not-reviewed
published: false
question: Does a chapter listing reach the right book section among many, against a flat listing and a search?
---

# Book sections as resources, 2026-12-02

[All experiments](../results.md) · [Terms](../terms.md) · [Correction with stock tools](2026-12-05-bookshelf-stock-tools.md) · [Groups versus Skills](2026-12-06-bookshelf-groups-and-skills.md)

## What was tested

```mermaid
flowchart TD
    setup["Answer a handbook question written from a known section."]
    setup --> test1["In the API, list sections, open chapters or search titles or text. Also test no tools and the key text supplied."] --> measure1["Check the section read and grade the answer against a reference."]
    setup --> test2["In fast-agent, list sections, list chapters or navigate books then chapters."] --> measure2["Check retrieval and answer quality on the fast-agent runs."]
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | Does a chapter listing reach the right book section among many, against a flat listing and a search? |
| Compared | Arms on the Messages API, all with a `read_resource` tool. `flat`: every section's title and description in the system prompt. `groups`: chapters listed, and `open_group` returns a chapter's sections. `search`: book titles only, and a BM25 search over section titles and descriptions. `fulltext`: the same search over titles and text. `closed`: no tools or listing. `given`: the key sections in the prompt. fast-agent with the working group's draft Groups extension (#19): `fa-flat` lists sections, `fa-groups` books with chapters inside, `fa-chapters` chapters. See [Bookshelf runs](../terms.md#bookshelf-runs). |
| Catalog | Book sections served as MCP resources by a local bookshelf server: 124 sections of the *MCP Engineering Handbook*, 344 with three other books added as distractors, and 1,677 units when sections are cut into parts of at most 4,000 characters |
| Tasks and samples | Questions each written from one Handbook section, its key section: 39 by Sonnet 5.5 (the first task set) and 39 by GPT-6.2 Sol (the second). 3 samples (Opus 1). |
| Models | Haiku 5.5, Opus 5.5, DeepSeek-V4.1-Flash-1017 through the Hugging Face router (provider pearl-research) |
| Harness | This repo's `scripts/bookshelf-run.ts`, which calls the Messages API, and a fork of fast-agent for the `fa-` arms |
| Measured | Key section, or a section checked to answer as well, read. Answer graded against a reference answer by Sonnet 5.5 and GPT-6.2 Sol. Input tokens, time. |
| Versions | Code and results first committed in `42ab164`. Bookshelf server at private `1991a85`, same code as public `547c75d`. The fast-agent cells' commits are under [fast-agent](#fast-agent-with-the-draft-groups-extension). |
| Plan | No plan in this repo |
| Check | `npx tsx scripts/bookshelf-run.ts --replay` over the trials files, in the commands under [Check](#check). Rerun on 2026-12-07: the card's figures reproduce. |
| Raw data | [Trial files](../../results/bookshelf/) · [File key](../results-files.md#resultsbookshelf) · [Data and trace access](../data-and-traces.md#bookshelf) |

Results:

- Haiku 5.5 on four books, first task set, correct by Sonnet of 117: `flat` 91, `groups` 98, `search` 59, `fulltext` 96.
- Opus 5.5 on four books, correct by Sonnet of 39: `flat` 36, `groups` 32, `search` 27.
- fast-agent, Haiku on four books, correct by Sonnet of 117: `fa-flat` 84, `fa-groups` 74, `fa-chapters` 78. fast-agent and this repo's runner sent different thinking settings. With thinking matched, neither grader separates them.
- At 1,677 units, correct by Sonnet: `flat` 93, `groups` 91, `fulltext` 91, at median input tokens 492,889, 84,390 and 7,480.

Main limits:

- **Correction for fast-agent.** The runner supplied a full-text reader and put the section list into the flat prompt. In the [stock-tools rerun](2026-12-05-bookshelf-stock-tools.md), Haiku with Groups scored 46 of 117 by Sonnet at the default cut and 83 with whole resources and a shell. The original count of 74 describes the runner-defined reader only.
- Both task writers read the section they wrote for, which favours `fulltext`.
- Two model graders and no human check. With no book (`closed`), 68 of 117 were graded correct by Sonnet and 45 by GPT-6.2 Sol.
- Every task comes from the Handbook. Groups are the book's chapters, and no other grouping was tried.

## Details

Every earlier run is on tools. This one serves a different primitive: book sections as MCP resources, read with `resources/read` from a local [personal-bookshelf](https://github.com/olaservo/personal-bookshelf) server. The tasks come from *MCP Engineering Handbook* by Peder Holdgaard Pedersen (Packt, 2026, ISBN 978-1-80602-583-1). The book text stays on the machine that ran the tasks. Anyone who owns the book can reproduce the run: see [Reproducing it](#reproducing-it).

The catalog is each book's contents resource, `book://<isbn>`. A unit is a chapter's opening or one of its top-level sections. A group is a chapter, or a piece of front matter that has no chapter number. A section's description is the server's: the section's first paragraph. A chapter opening's description is the bundle's chapter summary, written by Claude, and it is also the group's description.

| Catalog | Books | Groups | Units | Words in the flat listing |
| :-- | :-- | --: | --: | --: |
| Handbook | The Handbook | 15 | 124 | 4,751 |
| All | The Handbook, *Designing Data-Intensive Applications* (2nd ed.), *AI Agents with MCP*, *AI Agents: The Definitive Guide* | 56 | 344 | 26,943 |

Arms, on the Messages API with client tools only:

- `flat`: every unit's URI, title and description in the system prompt.
- `groups`: every group's name, title and description in the system prompt. `open_group` returns a group's units with their URIs and descriptions.
- `search`: the book titles in the system prompt. `search_sections` runs BM25 over unit titles and descriptions and returns five units unless the model passes `limit`, at most 20.

Every arm has `read_resource`, which returns a unit's text. The model is told to answer in at most 120 words and end with a "Sources:" line of URIs. Effort low, up to 10 requests per trial.

Tasks: Sonnet 5.5 read 39 sections, 3 from each of the 13 chapters, drawn with seed 1 after leaving out chapter openings, sections under 300 words, and summary, requirements and reference sections. For each it wrote a question in an engineer's words and a reference answer of at most 60 words. It was told not to reuse the section's heading, to avoid its distinctive terms where an everyday phrasing exists, and not to repeat a run of five or more of its words. The script checked runs of six words, and no question shares one with its section. A median of 6% of a question's terms, and at most 17%, appear in the title and description of its section. A second pass with Sonnet 5.5 listed up to four other units on the whole shelf that might answer each question, then read each one and kept those that do. 13 tasks have one to three such alternates, all in the Handbook. The questions and the URIs of their key and alternates are in [`tasks/bookshelf-tasks.json`](../../tasks/bookshelf-tasks.json), and the reference answers in [`tasks/bookshelf-references.json`](../../tasks/bookshelf-references.json).

Scoring: "Read a key section" counts trials that read the key unit or an alternate. "Correct" and "Partial" are Sonnet 5.5's grade of the answer against the reference answer.

| Catalog | Arm | Model | Trials | Read a key section | First read was one | Correct | Partial | Reads | Opens or searches | Requests | Median input tokens |
| :-- | :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| Handbook | flat | Haiku 5.5 | 117 | 96 | 74 | 100 | 14 | 2.6 | 0.0 | 2.0 | 34,000 |
| Handbook | groups | Haiku 5.5 | 117 | 89 | 63 | 92 | 23 | 2.7 | 1.8 | 3.6 | 28,502 |
| Handbook | search | Haiku 5.5 | 117 | 62 | 45 | 75 | 36 | 2.2 | 2.4 | 3.8 | 10,318 |
| All | flat | Haiku 5.5 | 117 | 90 | 61 | 91 | 25 | 2.9 | 0.0 | 2.1 | 143,186 |
| All | groups | Haiku 5.5 | 117 | 87 | 61 | 98 | 19 | 2.8 | 1.9 | 3.9 | 80,681 |
| All | search | Haiku 5.5 | 117 | 28 | 19 | 59 | 53 | 2.1 | 2.4 | 3.7 | 16,167 |
| Handbook | flat | Opus 5.5 | 39 | 38 | 28 | 36 | 3 | 1.4 | 0.0 | 2.3 | 29,554 |
| Handbook | groups | Opus 5.5 | 39 | 33 | 29 | 34 | 5 | 1.4 | 1.1 | 3.2 | 19,526 |
| Handbook | search | Opus 5.5 | 39 | 31 | 16 | 32 | 7 | 1.7 | 2.2 | 4.7 | 10,741 |
| All | flat | Opus 5.5 | 39 | 35 | 30 | 36 | 3 | 1.4 | 0.0 | 2.2 | 136,694 |
| All | groups | Opus 5.5 | 39 | 32 | 30 | 32 | 7 | 1.3 | 1.0 | 3.1 | 57,317 |
| All | search | Opus 5.5 | 39 | 21 | 11 | 27 | 9 | 2.0 | 2.5 | 5.1 | 15,389 |

Haiku ran 3 samples of each task and Opus 1. Reads, opens or searches, and requests are means per trial. Input tokens are summed over a trial's requests, cached or not.

The same cells compared task by task. Each task's correct answers in one arm minus the other, summed over the 39 tasks. The interval comes from 5,000 resamples of the tasks.

| Catalog | Model | Arms | Tasks better, worse, tied | Difference in correct answers | 95% interval |
| :-- | :-- | :-- | :-- | --: | :-- |
| Handbook | Haiku 5.5 | flat minus groups | 7, 4, 28 | 8 | -1 to 21 |
| Handbook | Haiku 5.5 | flat minus search | 16, 3, 20 | 25 | 10 to 41 |
| Handbook | Haiku 5.5 | groups minus search | 14, 6, 19 | 17 | 1 to 33 |
| All | Haiku 5.5 | flat minus groups | 3, 10, 26 | -7 | -17 to 4 |
| All | Haiku 5.5 | flat minus search | 16, 6, 17 | 32 | 16 to 49 |
| All | Haiku 5.5 | groups minus search | 17, 3, 19 | 39 | 23 to 57 |
| Handbook | Opus 5.5 | flat minus groups | 4, 2, 33 | 2 | -3 to 7 |
| Handbook | Opus 5.5 | flat minus search | 5, 1, 33 | 4 | 0 to 9 |
| Handbook | Opus 5.5 | groups minus search | 5, 3, 31 | 2 | -3 to 7 |
| All | Opus 5.5 | flat minus groups | 5, 1, 33 | 4 | 0 to 9 |
| All | Opus 5.5 | flat minus search | 10, 1, 28 | 9 | 4 to 16 |
| All | Opus 5.5 | groups minus search | 9, 4, 26 | 5 | -3 to 12 |

Where the trials that read no key section missed:

| Catalog | Arm | Model | Misses | Key never listed to the model | Listed, not read |
| :-- | :-- | :-- | --: | --: | --: |
| Handbook | flat | Haiku 5.5 | 21 | 0 | 21 |
| Handbook | groups | Haiku 5.5 | 28 | 25 | 3 |
| Handbook | search | Haiku 5.5 | 55 | 52 | 3 |
| All | flat | Haiku 5.5 | 27 | 0 | 27 |
| All | groups | Haiku 5.5 | 30 | 24 | 6 |
| All | search | Haiku 5.5 | 89 | 84 | 5 |
| Handbook | flat | Opus 5.5 | 1 | 0 | 1 |
| Handbook | groups | Opus 5.5 | 6 | 6 | 0 |
| Handbook | search | Opus 5.5 | 8 | 8 | 0 |
| All | flat | Opus 5.5 | 4 | 0 | 4 |
| All | groups | Opus 5.5 | 7 | 7 | 0 |
| All | search | Opus 5.5 | 18 | 17 | 1 |

"Listed" means in the system prompt for `flat`, and returned by `open_group` or `search_sections` for the other two.

- With the other three books added, Haiku read a unit from another book in 33 of 117 `flat` trials, 6 `groups` trials and 68 `search` trials. Opus did so in 10 `search` trials and no others.
- Opus opened one group in 76 of its 78 `groups` trials. Each of its `groups` misses opened only chapters that do not hold the key. Three of the six on the Handbook, and three of the seven on all four books, are tasks keyed to chapter 1.
- Haiku `flat` trials on the four-book catalog averaged 67k to 86k input tokens per request.
- A trial that read a key section cited one in every row, so the runner's "Cited one" column repeats "Read a key section" and is left out here. 24 Haiku `search` trials cited units they had not read, taken from search results.

## fast-agent with the draft Groups extension

These tables describe the original runner. The [December 5–6 correction](2026-12-05-bookshelf-stock-tools.md) covers the harness reader, the separate three-book tasks and turning off server instructions. The [Groups and Skills comparison](2026-12-06-bookshelf-groups-and-skills.md) reuses the no-instructions Groups rows.

Haiku 5.5 on the four-book shelf, 39 tasks with 3 samples each.

- Client: [olaservo/fast-agent](https://github.com/olaservo/fast-agent) branch `groups-extension` at `60981dd6f`, one commit on upstream `f36f1095`. It negotiates `io.modelcontextprotocol/groups`. A `get_group` tool lists the server's top-level groups in its description and returns a fetched group's instructions, child groups, resources and tools. The thinking-off cell ran at `f9f559f4d`, which adds a setting `read_resource` does not use. The `fa-flat` cells were run again on 2026-12-05 at `7532765c9`. The first runs, at `60981dd6f` for Haiku and `d3adfa553` for DeepSeek, still offered `get_group` with `groups: false`, and the model called it in 1 Haiku and 11 DeepSeek trials. The tables give the reruns.
- Server: personal-bookshelf branch `groups-extension` at `d8e0f5f`. `groups/list` returns the four books, each described by its skill's description, with chapters as nested groups and a chapter's sections as its resources. With `GROUPS_TOP=chapters` it lists the 56 chapters at the top.
- Runner: [`scripts/bookshelf_fast_agent.py`](../../scripts/bookshelf_fast_agent.py). The instruction text, the `read_resource` tool and the 10-request limit match `bookshelf-run.ts`. The bookshelf's own tools are filtered out. `fa-flat` does not negotiate groups and has the same 344-section listing as `flat`.

| Harness | Arm | Top-level listing | Read a key section | Correct, of 117 | Partial | Median input tokens |
| :-- | :-- | :-- | --: | --: | --: | --: |
| `bookshelf-run.ts` | `flat` | 344 sections, system prompt | 90 | 91 | 25 | 143,186 |
| `bookshelf-run.ts` | `groups` | 56 chapters, system prompt | 87 | 98 | 19 | 80,681 |
| fast-agent | `fa-flat` | 344 sections, instruction | 88 | 84 | 31 | 141,347 |
| fast-agent | `fa-groups` | 4 books, `get_group` description | 70 | 74 | 39 | 34,810 |
| fast-agent | `fa-chapters` | 56 chapters, `get_group` description | 86 | 78 | 36 | 72,052 |

Task-paired differences in correct answers, with 95% intervals as above: `flat` minus `fa-flat` 7 (-3 to 19), `groups` minus `fa-groups` 24 (9 to 40), `groups` minus `fa-chapters` 20 (9 to 33), `fa-groups` minus `fa-chapters` -4 (-15 to 7).

- On the flat listing, `flat` minus `fa-flat` is 7 (-3 to 19) with Sonnet's grades and 15 (2 to 29) with GPT-6.2 Sol's. The harnesses send different thinking settings (below).
- In `fa-groups`, 27 of the 47 trials that read no key section never opened the Handbook's group. Haiku opened *AI Agents with MCP* in 54 trials and the Handbook in 90. The book descriptions are the only text the model chooses from at the first step.
- With chapters at the top, `fa-chapters` read a key section about as often as `groups` (86 and 87 trials) but was graded correct less often. 18 of its trials read a key section and were graded partial or wrong, against 3 in `groups`.
- The harnesses send different thinking settings. fast-agent sends `thinking: {type: "adaptive", display: "summarized"}` with effort low for Haiku 5.5, and `bookshelf-run.ts` sends effort low with no `thinking` field. Two more cells match them: `bookshelf-run.ts --thinking`, and fast-agent with `?reasoning=off`.

| Harness | Arm | Thinking | Read a key section | Correct, of 117 | Partial |
| :-- | :-- | :-- | --: | --: | --: |
| `bookshelf-run.ts` | `groups` | none sent | 87 | 98 | 19 |
| `bookshelf-run.ts` | `groups-thinking` | adaptive, summarized | 87 | 90 | 26 |
| fast-agent | `fa-chapters` | adaptive, summarized | 86 | 78 | 36 |
| fast-agent | `fa-chapters-off` | disabled | 75 | 75 | 41 |

`groups` minus `groups-thinking` is 8 (1 to 17). `fa-chapters` minus `fa-chapters-off` is 3 (-8 to 15). `groups-thinking` minus `fa-chapters` is 12 (2 to 23).

Two more cells test the remaining differences in how the chapter list is shown. `fa-chapters-titles` runs fast-agent at `d3adfa553`, whose `get_group` listing puts each group's title before its description. `groups-thinking-toollist` is `bookshelf-run.ts --thinking --list-in-tool`, which moves the chapter list from the system prompt into `open_group`'s description, where fast-agent puts it.

| Harness | Arm | Read a key section | Reads per trial | Correct, Sonnet | Correct, GPT-6.2 Sol |
| :-- | :-- | --: | --: | --: | --: |
| `bookshelf-run.ts` | `groups-thinking` | 87 | 2.7 | 90 | 77 |
| `bookshelf-run.ts` | `groups-thinking-toollist` | 87 | 2.5 | 85 | 80 |
| fast-agent | `fa-chapters` | 86 | 2.4 | 78 | 69 |
| fast-agent | `fa-chapters-titles` | 82 | 2.5 | 75 | 61 |

With Sonnet's grades, `groups-thinking-toollist` minus `fa-chapters` is 7 (-2 to 18). With the second grader (see below), `groups-thinking` minus `fa-chapters` is 8 (-2 to 21) and `groups-thinking-toollist` minus `fa-chapters` is 11 (-1 to 25). With thinking matched, neither grader separates the two harnesses, and the effect of moving the list depends on the grader. Titles in the listing did not raise either count.

- fast-agent sends the instruction unchanged, and the agent's only tools were `get_group` and `read_resource`, checked with fast-agent's passthrough model. No trial reached the 10-request limit in either harness.
- fast-agent caps a tool result at 33,000 bytes for Haiku 5.5, which cuts the key section of one task, `ch06-h1_163` (61,375 bytes).

## Follow-ups

Haiku 5.5 on the four-book shelf unless noted. From the size test on, `bookshelf-run.ts` also sets a cache breakpoint on the system prompt, so trials share its cache. That changes how many input tokens are read from cache, not what the model sees.

### Floor and ceiling

- `closed`: no tools and no listing. The system prompt asks for an answer in at most 120 words.
- `given`: no tools. The task's key sections are in the user message before the question.

| Arm | Correct, Sonnet | Correct, GPT-6.2 Sol | Median input tokens |
| :-- | --: | --: | --: |
| `closed` | 68 | 45 | 98 |
| `given` | 108 | 110 | 3,528 |
| `flat` | 91 | 84 | 143,186 |
| `groups` | 98 | 82 | 80,681 |

Sonnet's grades: `given` minus `flat` 17 (7 to 29), `given` minus `groups` 10 (-1 to 22), `closed` minus `flat` -23 (-40 to -7), `closed` minus `groups` -30 (-47 to -14). GPT-6.2 Sol's grades: `given` minus `flat` 26 (13 to 42), `given` minus `groups` 28 (14 to 42), `closed` minus `flat` -39 (-56 to -21), `closed` minus `groups` -37 (-56 to -18).

### Second grader

`--grader gpt-6.2-sol` grades with GPT-6.2 Sol at reasoning effort low, with the same instruction, question, reference and reply. Its grades are in `-judge-gpt-6.2-sol.jsonl` files and `--replay --grader gpt-6.2-sol` reads them.

- Over 1,638 grades in 18 cells, the two graders gave the same verdict on 1,419 (87%). GPT-6.2 Sol graded 173 of Sonnet's correct answers partial, and 32 of Sonnet's partial answers correct.

| Catalog | Model | Arms | Sonnet | GPT-6.2 Sol |
| :-- | :-- | :-- | :-- | :-- |
| All | Haiku 5.5 | flat minus groups | -7 (-17 to 4) | 2 (-9 to 12) |
| All | Haiku 5.5 | flat minus search | 32 (16 to 49) | 37 (23 to 54) |
| All | Haiku 5.5 | groups minus search | 39 (23 to 57) | 35 (19 to 55) |
| Handbook | Haiku 5.5 | flat minus groups | 8 (-1 to 21) | 3 (-11 to 17) |
| Handbook | Haiku 5.5 | flat minus search | 25 (10 to 41) | 19 (3 to 36) |
| Handbook | Haiku 5.5 | groups minus search | 17 (1 to 33) | 16 (-1 to 34) |
| All | Haiku 5.5 | groups minus groups-thinking | 8 (1 to 17) | 5 (-5 to 15) |
| All | Haiku 5.5 | groups minus fa-chapters | 20 (9 to 33) | 13 (0 to 28) |
| All | Haiku 5.5 | groups-thinking minus fa-chapters | 12 (2 to 23) | 8 (-2 to 21) |

### Full-text search

`fulltext` is `search` with BM25 over each section's title and text. On the first task set, 3 samples:

| Arm | Read a key section | Correct, Sonnet | Correct, GPT-6.2 Sol | Median input tokens |
| :-- | --: | --: | --: | --: |
| `flat` | 90 | 91 | 84 | 143,186 |
| `groups` | 87 | 98 | 82 | 80,681 |
| `search` | 28 | 59 | 47 | 16,167 |
| `fulltext` | 91 | 96 | 83 | 14,849 |

Sonnet's grades: `flat` minus `fulltext` -5 (-19 to 8), `groups` minus `fulltext` 2 (-15 to 18), `search` minus `fulltext` -37 (-56 to -20). GPT-6.2 Sol's grades: 1 (-16 to 17), -1 (-19 to 18), -36 (-53 to -22).

### A second task set

[`scripts/bookshelf-tasks.ts`](../../scripts/bookshelf-tasks.ts) with `--model gpt-6.2-sol --free-wording --seed 2` wrote [`tasks/bookshelf-gpt-tasks.json`](../../tasks/bookshelf-gpt-tasks.json) and its references. `--free-wording` drops the rule against the section heading and its distinctive terms. The rule against quoting stays, and no question shares a six-word run with its section. GPT-6.2 Sol also found the alternates. 21 of the 39 key sections are keys in the first set too. A median of 5% of a question's terms appear in its section's title and description (6% in the first set), at most 26%.

| Arm | Read a key section | Correct, Sonnet | Correct, GPT-6.2 Sol | Median input tokens |
| :-- | --: | --: | --: | --: |
| `flat` | 85 | 88 | 60 | 143,009 |
| `groups` | 95 | 89 | 64 | 81,846 |
| `search` | 35 | 56 | 28 | 15,158 |
| `fulltext` | 86 | 83 | 59 | 16,352 |

Sonnet's grades: `flat` minus `groups` -1 (-13 to 12), `flat` minus `search` 32 (18 to 47), `groups` minus `search` 33 (14 to 52), `groups` minus `fulltext` 6 (-11 to 21), `search` minus `fulltext` -27 (-43 to -10). GPT-6.2 Sol's grades: -4 (-14 to 6), 32 (19 to 47), 36 (19 to 54), 5 (-12 to 22), -31 (-45 to -16).

### Over 1,000 units

`--split 4000` splits each section at its subheadings, then at paragraph breaks, into parts of at most 4,000 characters (`splitCatalog` in [`bookshelf-lib.ts`](../../scripts/bookshelf-lib.ts)). A part's description is its first paragraph, cut at 400 characters, and its text is served from the catalog. Reads and citations of a part count as its section, so the answer key is unchanged. The shelf becomes 1,677 units in the same 56 groups, and the flat listing 101,058 words. First task set, 3 samples: sample 1 in the `-split4000` files and samples 2 and 3 in the `-split4000-s23` files, run with `--first-sample 2`.

| Arm | Read a key section | Correct, Sonnet | Correct, GPT-6.2 Sol | Median input tokens |
| :-- | --: | --: | --: | --: |
| `flat` | 99 | 93 | 81 | 492,889 |
| `groups` | 87 | 91 | 79 | 84,390 |
| `fulltext` | 93 | 91 | 82 | 7,480 |

Sonnet's grades: `flat` minus `groups` 2 (-5 to 9), `flat` minus `fulltext` 2 (-9 to 15), `groups` minus `fulltext` 0 (-16 to 16). GPT-6.2 Sol's grades: 2 (-10 to 14), -1 (-16 to 16), -3 (-20 to 14). A flat request carried about 240k input tokens.

- Median trial time was 5.5 seconds for `flat` (90th percentile 8.9), 6.8 for `groups` (10.3) and 5.1 for `fulltext` (6.9), from the runner's `ms` field. Cache reads were 98% of `flat`'s input tokens, 83% of `groups`' and 53% of `fulltext`'s.

Median share of a question's terms found in its key section: 6% in the title and description and 67% in the title and text on the first task set, 5% and 61% on the second.

### DeepSeek V4.1 Flash through fast-agent

`fa-flat` and `fa-chapters` with `--model hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research` through the Hugging Face router, fast-agent at `d3adfa553`, 3 samples.

| Model | Arm | Read a key section | Reads per trial | Correct, Sonnet | Correct, GPT-6.2 Sol | Median input tokens |
| :-- | :-- | --: | --: | --: | --: | --: |
| Haiku 5.5 | `fa-flat` | 88 | 2.9 | 84 | 69 | 141,347 |
| Haiku 5.5 | `fa-chapters` | 86 | 2.4 | 78 | 69 | 72,052 |
| DeepSeek V4.1 Flash | `fa-flat` | 98 | 3.8 | 97 | 79 | 90,452 |
| DeepSeek V4.1 Flash | `fa-chapters` | 98 | 3.6 | 97 | 86 | 47,784 |

`fa-flat` minus `fa-chapters` for DeepSeek: 0 (-7 to 6) with Sonnet's grades, -7 (-16 to 1) with GPT-6.2 Sol's. For Haiku: 6 (-3 to 16) and 0 (-11 to 13). `fa-flat` is the 2026-12-05 rerun at `7532765c9`.

DeepSeek's thinking setting is the provider default.

## Limits

- Both task writers read the section they wrote for, which favours `fulltext`. Sonnet 5.5 was also told to avoid the section's heading and first-paragraph wording, and the unit descriptions are those first paragraphs, which lowers the overlap `search` ranks on. GPT-6.2 Sol had no such rule. Its questions had about the same overlap with descriptions, and `search` trailed by about the same margin.
- Every cell has answers graded correct from trials that read no key section, 31 of the 89 such trials in four-book Haiku `search`. With no book (`closed`), 68 of 117 were graded correct by Sonnet and 45 by GPT-6.2 Sol. The grade and the read count measure different things.
- The key is one section per task plus alternates. Alternates were proposed from the listing's descriptions, then checked against the section text. They are not symmetric: two tasks are each other's alternates, and one section is an alternate for three tasks.
- Two graders, Sonnet 5.5 and GPT-6.2 Sol, with no human check of either. They saw the question, the reference answer and the reply, not the sections. A reply that adds a contradicting claim is graded partial. Each grader graded both task sets.
- Every task comes from the Handbook. The other three books add units to the listing, not tasks.
- Groups are the book's chapters. No other grouping was tried. Group descriptions are Claude-written chapter summaries and unit descriptions are the book's first paragraphs.
- `search` and `fulltext` are a local BM25, not a vendor's tool search. The Messages API's tool search indexes only deferred tools.
- Opus ran one sample per task. Everything after the first table ran Haiku 5.5 only, apart from the two DeepSeek cells.
- The split is the eval's, served from the catalog, not a server feature. One split size. The parts are pieces of the same sections, so a part's neighbours often hold related text.
- Three Opus `search` trials on the four-book catalog reached the 10-request limit, and two of them ended with no answer and are graded wrong. One Haiku `search` trial on each catalog reached the limit.
- Cache reads depended on the order the parallel trials ran in. 50% to 75% of input tokens in each first-round cell were cache reads.
- The model answers are not in the repository. In the first round, 100 of 966 repeat more than 12 words from a section, up to 28. They are in `.local.jsonl` files on the machine that ran them, so the grades can be checked by rerunning the trials and the grader.
- Four published texts repeated a run of 13 to 15 words from a section, over the bundle policy's 12-word limit: the reference answers for `ch01-h1_22` and `ch09-h1_347`, and grader reasons for `ch03-h1_52` sample 2 (GPT-graded `groups`, second task set) and `ch09-h1_363` sample 2 (Sonnet-graded `search`, second task set). One word in each was changed after grading, and five Sonnet reasons for `ch01-h1_22` were edited the same way. Meanings and verdicts are unchanged.
- Pilots are in the same folder, labelled `pilot`, and are not in the tables.

The limits that apply to every run are in [the index](../results.md#limits).

## Reproducing it

You need your own DRM-free copy of each book, the bookshelf at a pinned commit, Node 24, and an Anthropic API key.

| Book | Publisher, format | ISBN | Source file sha256 | Needed for |
| :-- | :-- | :-- | :-- | :-- |
| *MCP Engineering Handbook* | Packt, tagged PDF | 978-1-80602-583-1 | `d0556d5eebd892e64e16281a6c30decde810f18ea1e346640c5d7390ac730cf4` | Both catalogs |
| *Designing Data-Intensive Applications* (2nd ed.) | O'Reilly, EPUB | 978-1-098-11906-5 | `5dc11eecec36195911f3ac63268e175375a428251e67194b7ab309af068d42f5` | `--books all` |
| *AI Agents with MCP* | O'Reilly, EPUB | 979-8-341-63955-3 | `43875d4c9cbe396c8df688dc58d2bf6a19820c40e14c86aa1480b2974408c2d1` | `--books all` |
| *AI Agents: The Definitive Guide* | O'Reilly, EPUB | 979-8-341-66693-1 | `c49c40c6279eb5784695268461911c8c44e272b5f8a80c6f99cfaa6b77e734cf` | `--books all` |

1. Clone [olaservo/personal-bookshelf](https://github.com/olaservo/personal-bookshelf) at `547c75d`, run `npm install`, and put the book files in its `books/`. The runs used its private predecessor at `1991a85`, which has the same code. The public commit moved one planning note out and changed docs.
2. Start a second server on port 3011 with its own `MEMORY_ROOT`, as in [`docs/running.md`](../running.md#bookshelf-run).
3. Any bookshelf script here compares the served catalog with [`tasks/bookshelf-catalog.json`](../../tasks/bookshelf-catalog.json), a hash of each unit's description and text, and prints `The catalog matches` or the units that differ. A different printing of a book, or a different loader, shows up there.
4. Run the arms and the grader with the commands in `docs/running.md`. The tasks and reference answers are fixed, so `bookshelf-tasks.ts` does not need to run.

## Check

No model is called. Each command reads a trials file's `-judge.jsonl` for the grades, or `-judge-gpt-6.2-sol.jsonl` with `--grader gpt-6.2-sol`. Files are in [`results/bookshelf/`](../results-files.md#resultsbookshelf). A paired interval pairs tasks in the order of the first file given, so its bounds can move by one or two with the order. Give the arm the text names first as the first file. The differences against `closed` and `given`, across harnesses, and `search` against `fulltext` need their two files replayed together.

```bash
R=results/bookshelf/2026-12-02
npx tsx scripts/bookshelf-run.ts --replay $R-{haiku,opus}-{handbook,all}-{flat,groups,search}.jsonl
npx tsx scripts/bookshelf-run.ts --replay $R-haiku-all-{flat,groups,groups-thinking,groups-thinking-toollist,closed,given,fulltext}.jsonl
npx tsx scripts/bookshelf-run.ts --replay $R-fast-agent-haiku-all-{groups,chapters,chapters-off,chapters-titles}.jsonl results/bookshelf/2026-12-05-fast-agent-haiku-all-flat.jsonl
npx tsx scripts/bookshelf-run.ts --replay $R-fast-agent-deepseek-v4.1-flash-1017-all-chapters.jsonl results/bookshelf/2026-12-05-fast-agent-deepseek-v4.1-flash-1017-all-flat.jsonl
npx tsx scripts/bookshelf-run.ts --replay $R-haiku-all-{flat,groups,fulltext}-split4000{,-s23}.jsonl
npx tsx scripts/bookshelf-run.ts --tasks tasks/bookshelf-gpt-tasks.json --replay $R-gpt-tasks-haiku-all-{flat,groups,search,fulltext}.jsonl
```

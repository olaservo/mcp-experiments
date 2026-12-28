---
card_format: 1
tags:
  - experiment-card
  - topic/tool-discovery
  - extension/groups
  - harness/fast-agent
  - model/haiku-5-5
date: 2026-12-05
status: not-reviewed
published: false
question: How often does fast-agent answer a book question correctly with its own resource reader, with and without Groups?
---

# Bookshelf with fast-agent’s own tools, 2026-12-05 to 2026-12-06

[All experiments](../results.md) · [Terms](../terms.md) · [Original Bookshelf run](2026-12-02-bookshelf-resources.md) · [Groups versus Skills](2026-12-06-bookshelf-groups-and-skills.md)

## What was tested

```mermaid
flowchart TD
    setup["A reader asks an agent to answer a technical question from a four-book shelf."]
    setup --> flat["Follow the navigation links in the server instructions."] --> measure["Check the section read and grade the answer with the default reader and with whole resources plus a shell."]
    setup --> groups["Also offer a list of books and expandable chapters."] --> measure
    class flat baseline
```

## Card

| | |
| :-- | :-- |
| Topic | Tool discovery |
| Question | How often does fast-agent answer a book question correctly with its own resource reader, with and without Groups? |
| Compared | `flat` uses server instructions to reach each book’s contents. `groups` can also call `get_group`. First the default 4,000-character cut, then whole resources with shell and file tools. A follow-up removes server instructions. |
| Catalog | 344 sections served as resources in four books. The server’s tools are hidden. |
| Tasks and samples | 39 Handbook questions and 39 from three other books, three attempts per question in each full condition. Separate flat probe on 13 Handbook questions. |
| Models | Claude Haiku 5.5, low reasoning. Sonnet 5.5 and GPT-6.2 Sol graded independently. |
| Harness | [fast-agent runner](../../scripts/bookshelf_fast_agent.py) with `--stock`, at most 10 iterations |
| Measured | Section read, reference answer graded correct, partial or wrong, input tokens and requests |
| Versions | fast-agent Groups fork `42ebf1e06`. Bookshelf `d8e0f5f`, then `62bc4c3` without instructions. Evals source revisions `9a3e451`, `540e152` and `f3d1e76`. |
| Plan | Sequential reruns. No precommitted comparisons found. |
| Check | `python scripts/bookshelf-stock.py` recomputed the counts and means on 2026-12-28. |
| Raw data | [Trials and both grades](../../results/bookshelf/) · [File key](../results-files.md#resultsbookshelf) · [Answers and trace limits](../data-and-traces.md#bookshelf) |

Results:

- On the Handbook, Sonnet graded 74 of 117 Groups answers correct with the original custom reader, 46 with the default reader and 83 with whole resources and the shell.
- Flat scored 38 of 117 with the default reader and 86 with whole resources and the shell. In the latter comparison Sonnet graded 2 Groups answers and 12 flat answers wrong.
- On the other three books with whole resources, Groups read a key section in 72 of 117 trials and flat in 55. Correct counts were 81 and 79.

Main limits:

- The second configuration changed both the length limit and shell access. The original comparison also changed the prompt and client revision.
- Both arms could use the contents pages. In the whole-resource Handbook run only 64 of 117 Groups trials called `get_group`.

## Details

The original fast-agent arms used a runner-defined `read_resource`. The flat prompt also listed every section URI. Those results remain a record of that setup. In this rerun `get_resource` and `slash_command` came from the harness. The contents pages were 45,174 to 69,425 characters. The default cut hid most of each page. With `--resource-max-chars 0 --shell`, large results were available through files in an otherwise empty workspace.

### Recount from the trial rows

Each full row has 117 trials. S and G denote Sonnet and GPT. A key read includes accepted alternatives. The two reference rows use the original Groups run and the corrected December 5 flat run, without pooling the older flat run.

| Questions | Setup | Key read | Correct S/G | Wrong S/G | Mean input | Mean requests | Iteration caps |
| :-- | :-- | --: | --: | --: | --: | --: | --: |
| Handbook | Original Groups | 70 | 74/55 | 4/3 | 36,871 | 4.2 | 0 |
| Handbook | Original flat with listing | 88 | 84/69 | 2/0 | 149,871 | 2.1 | 0 |
| Handbook | Groups, default | 60 | 46/36 | 11/5 | 47,364 | 5.2 | 2 |
| Handbook | Flat, default | 14 | 38/29 | 17/12 | 38,164 | 5.8 | 0 |
| Handbook | Groups, whole and shell | 80 | 83/71 | 2/1 | 79,657 | 5.8 | 0 |
| Handbook | Flat, whole and shell | 82 | 86/69 | 12/10 | 89,733 | 7.1 | 6 |
| Three books | Groups, whole and shell | 72 | 81/70 | 10/5 | 82,266 | 6.2 | 5 |
| Three books | Flat, whole and shell | 55 | 79/63 | 11/4 | 83,686 | 6.9 | 3 |

### No server instructions

The same whole-resource Groups setup with server instructions off gave 83/68 correct on the Handbook and 82/77 on the other books. All 234 trials called `get_group`. These are the Groups trials used again in the [Skills comparison](2026-12-06-bookshelf-groups-and-skills.md).

The flat probe with no instructions read no key section in 13 trials. Sonnet still credited 6 answers and GPT 3. The probe used one sample on a subset and stopped there.

## Limits

The question writer saw the source section. A model may answer from prior knowledge. Only one answering model ran. Grades are model judgments. The probe allowed access outside the working folder and is unsuitable for an unrestricted rerun. No full message histories were retained.

## Check

```bash
python scripts/bookshelf-stock.py
```

The [script](../../scripts/bookshelf-stock.py) joins the grades by task and sample, validates coverage, and rounds means to the nearest displayed unit. Regrading would require the private answers. The command reads existing grades and calls no model.

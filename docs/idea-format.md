# Idea format

The format of every idea file in `<project>/docs/ideas/`. This page is the source of truth. A blank file to copy is at the end.

This is version 1 of the format, and it is a draft.

An idea is a question worth testing that nobody here has tested yet. It is shorter than a [planned experiment](card-format.md#planned-experiments), which has its arms, samples and scoring worked out. An idea needs only enough for a reader to judge whether the answer would be useful and how it might be found.

Anyone can propose one. The bar is the quality of the idea and of the writing.

## The bar

An idea is ready to share when:

- The question is clear to someone who has not followed the project. It asks one thing.
- It names who would use the answer, and what they would do differently.
- Some result would count against the expected answer, and the idea says which.
- The closest existing run has been read, and the idea says what that run leaves open.
- Every fact in it has a link or comes from a card in this repo.
- It says what is not known yet.

An idea that falls short is fixed or set aside. At most 20 ideas in the repo are `not-vetted` at a time. After that, improve, vet or set one aside before adding another.

## Frontmatter

| Property | Value |
| :-- | :-- |
| `idea_format` | The version of this format, a whole number |
| `tags` | `idea-card`, one `topic/` tag, and an `extension/` tag for each MCP extension or draft the question is about, as in the [card format](card-format.md#frontmatter) |
| `date` | The day the idea was written down |
| `status` | See below |
| `published` | `true` shares the idea on the site. New ideas start at `false`, and only Ola sets `true`. An idea can be shared before it is vetted, because its status says so. |
| `question` | The `Question` row on one line, without links or backticks |

| Status | Shown as | Meaning |
| :-- | :-- | :-- |
| `not-vetted` | Not vetted yet | Written down, and nobody has checked it closely |
| `vetted` | Vetted | Ola has read it and thinks it is worth running. Only Ola sets this. |
| `planned` | Planned | It has become a planned experiment. Link to that card under the title. |
| `set-aside` | Set aside | Not worth running, or already answered. Say why under the title, and keep the file so the idea is not proposed again. |

An idea is not evidence. It never counts as a test or a result in the evidence search.

## The card

The file is named `<slug>.md`, with no date. It has a plain title, a line that links to the closest run, and one table. Keep each row to a few sentences. Notes that do not fit go in an optional `## Notes` section after it.

| Row | What it says |
| :-- | :-- |
| Question | One question, ending in a question mark |
| Why it matters | Who would use the answer, and what they would do differently |
| What we know | What the closest runs found, with links, and what they leave open |
| Expected answer | A guess, and the result that would show it is wrong |
| Rough setup | What would be compared, on what task, and what would be counted. No sample sizes needed. |
| Not known yet | What has to be settled before this could be planned |
| Where it came from | The card, discussion or person it came from, with a link when there is one |

## From idea to experiment

1. Write the planned card in `docs/experiments/`, in the [card format](card-format.md#planned-experiments). Link the idea in its `Context` row.
2. Set the idea to `planned` and link the card under its title.

## Blank idea

```markdown
---
idea_format: 1
tags:
  - idea-card
  - topic/
date: YYYY-MM-DD
status: not-vetted
published: false
question:
---

# Plain title

Closest run: [title](../experiments/file.md)

| | |
| :-- | :-- |
| Question | |
| Why it matters | |
| What we know | |
| Expected answer | |
| Rough setup | |
| Not known yet | |
| Where it came from | |
```

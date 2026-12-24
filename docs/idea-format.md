# Idea format

The format of every idea file in `<project>/docs/ideas/`. This page is the source of truth. A blank file to copy is at the end.

This is version 1 of the format, and it is a draft.

An idea is a question that nobody here has tested yet. Most ideas here have not been reviewed either, and each one says so at the top. They are shared so that people can browse them, pick one up or say what is wrong with it.

An idea is shorter than a [planned experiment](card-format.md#planned-experiments), which has its arms, samples and scoring worked out. An idea needs only enough for a reader to judge whether the answer would be useful and how it might be found.

Anyone can propose one.

## What to include

- The question is clear to someone who has not followed the project. It asks one thing.
- It names who would use the answer, and what they would do differently.
- It says what result would count against the expected answer.
- It links the closest existing run and says what that run leaves open.
- Facts have a link or come from a card in this repo.
- It says what is not known yet.

At most 20 ideas in the repo are `not-reviewed` at a time. After that, review one or set one aside before adding another.

## Frontmatter

| Property | Value |
| :-- | :-- |
| `idea_format` | The version of this format, a whole number |
| `tags` | `idea-card`, one `topic/` tag, and an `extension/` tag for each MCP extension or draft the question is about, as in the [card format](card-format.md#frontmatter) |
| `date` | The day the idea was written down |
| `status` | See below |
| `published` | `true` shares the idea on the site. New ideas start at `false`, and only Ola sets `true`. An idea can be shared before it is reviewed, because it says so at the top. |
| `question` | The `Question` row on one line, without links or backticks |

| Status | Shown as | Meaning |
| :-- | :-- | :-- |
| `not-reviewed` | Not reviewed yet | Written down, and nobody has checked it closely. The line under the title says so. |
| `reviewed` | Reviewed | Ola has read it. Only Ola sets this. The line under the title is removed. |
| `planned` | Planned | It has become a planned experiment. Link to that card under the title. |
| `set-aside` | Set aside | Not worth running, or already answered. Say why under the title, and keep the file so the idea is not proposed again. |

An idea is not evidence. The room keeps ideas in the inbox, apart from the card index and its search. `node scripts/build-index.mjs` checks each file and lists the ideas in `cards.json`.

## The card

The file is named `<slug>.md`, with no date. It has a plain title, the line that says it is not reviewed, a line that links to the closest run, and one table. Keep each row to a few sentences. Notes that do not fit go in an optional `## Notes` section after it.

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
status: not-reviewed
published: false
question:
---

# Plain title

Not reviewed yet. This is an untested idea, and nobody has checked it closely.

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

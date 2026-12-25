# Card format

The format of every experiment file in `<project>/docs/experiments/`. This page is the source of truth. A blank file to copy is at the end.

This is version 1 of the format. See [Versions](#versions).

A question answered by reading what each client does, with no runs to compare, is a survey. See the [survey format](survey-format.md).

An experiment file is named `YYYY-MM-DD-<slug>.md`, dated by the day of the first run. [Planned experiments](#planned-experiments) use the day the plan was written. It has these parts, in this order:

1. Frontmatter
2. Title and links
3. `## What was tested`, a diagram
4. `## Card`, a table with the results and main limits under it
5. `## Details`, everything else

`node scripts/build-index.mjs` reads parts 1 to 4 to build `cards.json`, `llms.txt` and the experiment room. Run it after any change to an experiment file and commit what it writes. It stops with an error when the format version, the topic tag, the question or the diagram breaks the rules below.

A card has no revision field. The hosted room shows each card's last-changed date, read from git through GitHub's API, with a link to the card's history. When results or the plan change after a card was shared, say so in the card as well.

## Frontmatter

Obsidian reads these as properties, and [`Experiments.base`](../Experiments.base) lists the cards by them. The room's filters are the `topic/`, `extension/`, `harness/`, `mode/` and `model/` tags and the status.

| Property | Value |
| :-- | :-- |
| `card_format` | The version of this format the card was written to, a whole number. The build fails on a missing or unknown version. |
| `tags` | `experiment-card`, then the tags below |
| `date` | The date in the file name |
| `status` | See [Status](#status) |
| `published` | `true` shows the card in the hosted room and lists it in `llms.txt`. `false`, empty or missing keeps it off both. Any other value fails the build. New cards start at `false`, and only Ola sets `true`. |
| `question` | The card's `Question` row on one line, without links or backticks. Put it in double quotes if it contains a colon followed by a space. The build fails when the two differ. |

Tags:

- One `topic/` tag: `topic/tool-discovery`, `topic/client-behavior` or `topic/tasks-and-events`. It is the `Topic` row in lowercase with hyphens. The build fails when the two differ.
- An `extension/` tag for each MCP extension or draft that the arms compare or the run measures: `extension/groups`, `extension/skills`, `extension/tasks`, `extension/events`, `extension/interceptors`. None if the run tests no extension.
- A `harness/` tag for each thing that ran the model: `harness/claude-code`, `harness/codex`, `harness/opencode`, `harness/fast-agent`, `harness/goose`, `harness/pi`, or `harness/script` for a script of ours that calls a model API. None if no model ran.
- A `mode/ptc` tag when an arm ran with programmatic tool calling, where the model writes code that calls the tools. None otherwise.
- A `model/` tag for each model that ran, without the provider or snapshot date. None if no model ran. Obsidian tags cannot hold dots or spaces, so Haiku 5.5 is `model/haiku-5-5`.

### Status

| Value | Meaning |
| :-- | :-- |
| `planned` | Not run yet |
| `running` | Runs have started and are not finished |
| `not-reviewed` | The runs are finished and the card is written. Ola has not read it. |
| `reviewed` | Ola has read it |
| `abandoned` | Stopped before it could answer the question |
| `superseded` | A later experiment replaces it. Link to that one under the title. |

Only Ola sets `reviewed`. An agent that later changes the wording, figures or conclusions of a reviewed card sets it back to `not-reviewed`.

### Planned experiments

A card can be written before any run, with `status: planned`. It follows the same format, with these differences:

- The file name and `date` are the day the plan was written. When the first run starts, change both, and the date in the title, to that day.
- The tags and rows describe what is planned. Write what is not decided yet as "Not decided" in its row.
- `Results:` has one line, `- Planned. No runs yet.` Evidence search does not count that as a result.
- `Main limits:` lists the limits already known from the design.
- `Check` and `Raw data` say "None yet".
- The setup line and `Tasks and samples` name the use case before any run. Check that the task is a fair instance of it.
- When a pilot leads to a change in the task, texts or limits, record the change under Details with how it bears on the use case, such as whether it makes the task easier or harder than the real case.
- The details name the main comparisons and how they will be scored. Commit the card before the first run, and put that commit in the `Plan` row when the results are added.

## Title and links

The title is a plain name for the experiment. It can end with a comma and the date, or `<date> to <date>` when the runs took several days. The line under it links to the project's index of experiments, its terms page if it has one, and the experiment this one follows.

## What was tested

A Mermaid flowchart that names the real use case and the concrete task, shows the alternatives that ran, and says what was measured. The setup line says who wants what done and why, in plain words, for example "A user asks an agent to train a model and stop it if training diverges". GitHub and the room both draw it. For bundled studies, give each part its own measurement. Use one line per branch:

```mermaid
flowchart TD
    setup["Brew the same coffee"]
    setup --> glass["Store it in glass"] --> temperature["Measure the temperature after ten minutes"]
    setup --> steel["Store it in steel"] --> temperature
```

Use simple, unique node IDs and plain-text labels in double quotes. Define each measurement on its first branch and refer to its ID on later branches.

When a branch is one arm, use the arm's name from the card as its node ID, such as `none` or `coroutine_guided`. The room shows it as "Arm `none`". A branch that combines arms keeps an ID such as `test1`, and the room calls it a condition. To mark the baseline, the arm the others are compared against, add `class <id> baseline` on its own line after the branches. Branches with their own measurements are parts of a bundled study, and the room labels them as parts.

## Card

The card is short and stands on its own. Anything longer goes under Details, with a link. Spell out an arm name or a term the first time, or link to where it is defined.

### Table

Two columns with an empty header row. The rows, in order:

| Row | What goes in it |
| :-- | :-- |
| Topic | `Tool discovery`, `Client behavior` or `Tasks and events`. Picks the object in the room that opens the card. |
| Context | Optional. The draft, pull request or discussion this run informs, with a link. |
| Question | What the run set out to answer, as one or more questions |
| Compared | Each arm, with its name in the results and what sets it apart |
| Catalog, or Server and client | What the model worked against. `Catalog` for runs about a set of tools or resources: how many, from where, and whether calls were real. `Server and client` for runs about a server and client build: which ones, and what is custom. |
| Tasks and samples | First the real use case the task stands for, in one sentence. Then what the agent was asked to do, how many tasks, and how many samples of each. If any trials crashed, timed out or were left out, how many and whether they count as failures. |
| Models | Each model, with its provider and reasoning setting. "None" if no model ran. |
| Harness | What ran the model, with its version: an agent such as Claude Code or fast-agent, or a script of ours. Name the runner too if there was one, such as Harbor. "None" if no model ran. |
| Measured | Each outcome and the rule that scores it |
| Versions | The commit, tag or release of each piece of code that ran |
| Plan | What was written before the runs, such as predictions or named comparisons, and where it is. Say so if nothing was. |
| Check | The command that recomputes the card's figures without calling a model, and the date it was last rerun and whether the figures reproduced |
| Raw data | Links to the results files, and to the traces if they are published |

Keep each row on one line. Do not use the `|` character inside a row.

### Results

A line reading `Results:`, then a few bullets of one line each. Give counts as k of n and name the arm and model. Include comparisons that showed no difference. Leave out what the results mean for a draft or a decision, because this repo holds only what was run and what came out.

### Chart

Optional, on its own line between the results and `Main limits:`, with no heading. One image that shows the main comparison, for a reader who looks at nothing else. Use a bar or a point per arm and model, and print the count on each one, such as 83/92. Give the chart a one-line caption with the number of trials, the dates, the models and the harness versions. Start a bar chart's axis at zero. If the chart shows cost, use tokens.

Save the image in `docs/experiments/images/` with the experiment's file name, commit the script that draws it from the raw data, and give the image alt text that states the result.

### Main limits

A line reading `Main limits:`, then the two or three limits a reader needs most, one line each. Include the main way the task differs from the use case, when it does.

## Details

The setup, full tables and notes, under whatever headings the experiment needs. It ends with two sections:

- `Limits`: the full list.
- `Check`: the commands in a code block, and what they do not cover.

## What stays out

- Dollar amounts and prices. Report tokens.
- Raw agent traces, logs, and anything holding keys, account ids or local paths. Cleaned traces go in a Hugging Face dataset, linked from Raw data.
- Whole Harbor job folders. They hold traces, costs and saved settings. Commit a summary with one row per trial, and the script that reads it.

## Blank experiment file

````markdown
---
card_format: 1
tags:
  - experiment-card
  - topic/<tool-discovery, client-behavior or tasks-and-events>
  - extension/<name>
  - harness/<name>
  - mode/ptc, if an arm used programmatic tool calling
  - model/<name>
date: <YYYY-MM-DD>
status: not-reviewed
published: false
question: <the Question row, without links or backticks>
---

# <Name>, <YYYY-MM-DD>

[All experiments](../results.md)

## What was tested

```mermaid
flowchart TD
    setup["<The use case and the task>"]
    setup --> a["<First alternative>"] --> measure["<What was measured>"]
    setup --> b["<Second alternative>"] --> measure
```

## Card

| | |
| :-- | :-- |
| Topic | <Tool discovery, Client behavior or Tasks and events> |
| Question | <question> |
| Compared | <arms> |
| Catalog | <or a Server and client row> |
| Tasks and samples | <use case, tasks, samples of each, failed trials> |
| Models | <model, provider, reasoning setting> |
| Harness | <agent or script, with its version> |
| Measured | <outcomes and how they are scored> |
| Versions | <commit, tag or release of each piece> |
| Plan | <what was written before the runs, and where> |
| Check | <command, date last rerun, whether the figures reproduced> |
| Raw data | <links> |

Results:

- <one line per result>

Main limits:

- <one line per limit>

## Details

## Limits

- <every limit>

## Check

```bash
<command>
```
````

After adding a file, list it in the project's `docs/results.md`.

## Versions

Raise the version when a change would make an existing card wrong or read differently: a property, tag group, row or section added as required, removed, renamed or given a new meaning, or a change to the allowed values. Clearer wording and new optional parts do not need a new version.

To raise it:

1. Change this page, the blank file and the version named at the top.
2. Add the number to `CARD_FORMATS` in `scripts/build-index.mjs`, and teach the script to read it.
3. Either move every card to the new version in the same commit, or leave older cards on theirs and keep the script reading both. Only change a card's `card_format` when the card follows that version.
4. Add a row below. The older text of this page stays in git at the commit before the change.

| Version | From | Change |
| :-- | :-- | :-- |
| 1 | 2026-12-14 | First numbered version. Every card written before this date was moved to it. The optional `mode/ptc` tag was added the same day. |

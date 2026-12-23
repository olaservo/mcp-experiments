# Survey format

The format of every survey file in `<project>/docs/surveys/`. This page is the source of truth. A blank file to copy is at the end.

This is version 1 of the format. See [Versions](#versions).

A survey asks one question of a sample of clients and records what each one does. It suits behavior the MCP specification leaves open, such as how a client lists skills or which tools it gives the model for reading resources. Support for something the specification defines belongs in the matrix on [canimcp.io](https://canimcp.io). A comparison that runs a model belongs in an experiment, in the [card format](card-format.md).

canimcp owns the reading and probing of clients: the source notes, the probe records, the list of commits and their refresh. A survey is what we write from those. It states the question, the answers and the findings, and its Evidence cells link to the canimcp note for each client when there is one, or to the client's source when there is not.

A survey can also ask its question of a sample of servers. It follows the same format, with `## Servers` in place of `## Clients` and `Server` as the first column. The build reads the kind from that heading.

## How a survey differs from an experiment

| | Experiment | Survey |
| :-- | :-- | :-- |
| Unit | An arm | A client |
| Evidence | Trials that ran | Source code at a commit, documentation, or an observed session |
| Opens with | A diagram of the arms | The card, then one row per client |
| Outcome | Results as k of n | A fixed set of answers, with one per client |
| Check | A command that recomputes the figures | The file and line each row cites |
| Over time | Fixed once run | A dated snapshot, which can name a newer one |

The frontmatter, the status values, the Topic, Context and Question rows, the main limits and the rules on what stays out are the same in both.

A survey file is named `YYYY-MM-DD-<slug>.md`, dated by the day the clients were read. It has these parts, in this order:

1. Frontmatter
2. Title and links
3. `## Card`, a table with the findings and main limits under it
4. `## Clients`, a table with one row per client
5. `## Details`, everything else

`node scripts/build-index.mjs` reads parts 1 to 4 to build `cards.json`, `llms.txt` and the experiment room. Run it after any change to a survey file and commit what it writes. It stops with an error when the format version, the topic tag, the question, the answers or the client table breaks the rules below.

## Frontmatter

| Property | Value |
| :-- | :-- |
| `survey_format` | The version of this format the survey was written to, a whole number. The build fails on a missing or unknown version. |
| `tags` | `survey-card`, then the tags below |
| `date` | The date in the file name |
| `status` | `planned`, `running`, `not-reviewed`, `reviewed`, `abandoned` or `superseded`, with the meanings in the [card format](card-format.md#status). Only Ola sets `reviewed`. |
| `published` | `true` shows the survey in the hosted room and lists it in `llms.txt`, as in the [card format](card-format.md#frontmatter). New surveys start at `false`, and only Ola sets `true`. |
| `question` | The card's `Question` row on one line, without links or backticks. Put it in double quotes if it contains a colon followed by a space. The build fails when the two differ. |

Tags:

- One `topic/` tag, as in the card format. Most surveys are `topic/client-behavior`. The build fails when it differs from the `Topic` row.
- One or more `method/` tags: `method/source-read` for code read at a commit, `method/docs` for the project's documentation, `method/observed` for a tool list or request seen in a session, and `method/run` when the project's own code or tests were run.
- An `extension/` tag for each MCP extension or draft the question is about. None if it is about the core protocol or about no MCP feature.

## Title and links

The title is a plain name for the survey, ending with a comma and the date. The line under it links to the project's list of surveys and to the survey this one follows or is replaced by.

## Card

The card is short and stands on its own.

### Table

Two columns with an empty header row. The rows, in order:

| Row | What goes in it |
| :-- | :-- |
| Topic | `Tool discovery`, `Client behavior` or `Tasks and events` |
| Context | Optional. The draft, pull request or discussion this survey informs, with a link. |
| Question | What the survey asks of every client, as one question |
| Sample | The use case first: who needs to know this and why, in one sentence. Then which clients, how they were chosen, and which were looked at and left out. |
| Method | How each client was read, whether anything was run, and who checked the reading |
| Answers | The fixed set of answers, each name in backticks followed by what it means. Every client gets exactly one. Order them as the room should show them. |
| Versions | When the clients were read and where each commit or version is recorded |
| Kept current | `Snapshot` if this file will not be updated. Otherwise where canimcp keeps the reading current, and that this file is the reading of its date. |
| Check | How a reader confirms a row |
| Sources | Links to the per-client notes and the list of commits, on canimcp.io when the reading is kept there |

Keep each row on one line. Do not use the `|` character inside a row.

### Findings

A line reading `Findings:`, then a few bullets of one line each. Start with the count of clients for each answer, as k of n, and name them. Then what holds across the sample. Leave out what the findings mean for a draft or a decision.

### Main limits

A line reading `Main limits:`, then the two or three limits a reader needs most. Say what was read and not run, how old the reading is, and how the sample was chosen.

## Clients

One table, with these five columns in this order:

| Column | What goes in it |
| :-- | :-- |
| Client | The client's name |
| Answer | One name from the `Answers` row, without backticks. The build fails on any other value. |
| What it does | One or two sentences: tool names, defaults, flags and conditions |
| Evidence | The client's source note on canimcp.io when there is one. Otherwise the file and lines, as a link pinned to the commit. "Observed" with the date for a closed client. |
| Read at | The commit, tag or version, with a link |

List the clients in the order of the `Answers` row. A client whose answer depends on a setting gets the answer for a default install, and the setting goes in `What it does`.

## Details

Longer tables, quoted text and notes, under whatever headings the survey needs. It ends with two sections:

- `Limits`: the full list.
- `Check`: how to confirm a row, and what the check does not cover.

## What stays out

- What the findings mean for a draft or a decision.
- Dollar amounts and prices.
- Raw agent traces, logs, and anything holding keys, account ids or local paths.

## Blank survey file

````markdown
---
survey_format: 1
tags:
  - survey-card
  - topic/client-behavior
  - method/<source-read, docs, observed or run>
  - extension/<name>, if the question is about one
date: <YYYY-MM-DD>
status: not-reviewed
published: false
question: <the Question row, without links or backticks>
---

# <Name>, <YYYY-MM-DD>

[All surveys](../../README.md)

## Card

| | |
| :-- | :-- |
| Topic | Client behavior |
| Question | <question> |
| Sample | <use case, then which clients and how they were chosen> |
| Method | <how each was read, whether anything ran, who checked> |
| Answers | `<First answer>`: <what it means>. `<Second answer>`: <what it means>. |
| Versions | <when read, and where the commits are> |
| Kept current | <Snapshot, or where the current version is> |
| Check | <how a reader confirms a row> |
| Sources | <links> |

Findings:

- <one line per finding>

Main limits:

- <one line per limit>

## Clients

| Client | Answer | What it does | Evidence | Read at |
| :-- | :-- | :-- | :-- | :-- |
| <client> | <First answer> | <tools, defaults, flags> | <file and lines> | <commit> |

## Details

## Limits

- <every limit>

## Check

<how to confirm a row>
````

After adding a file, list it in the project's `README.md`.

## Versions

Raise the version under the same rule as the [card format](card-format.md#versions), and add the number to `SURVEY_FORMATS` in `scripts/build-index.mjs`.

| Version | From | Change |
| :-- | :-- | :-- |
| 1 | 2026-12-22 | First version. |

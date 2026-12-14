# Notes for agents reading this repo

This repo holds what was run and what came out: code, tasks, results and one file per experiment. Interpretation of the results is kept out of it.

Each project folder has its own `AGENTS.md`. Read it before working in that folder, and run commands from inside the folder.

Every experiment file in `<project>/docs/experiments/` opens with a setup diagram and a card. Read those first and the detail under `## Details` only if the question needs it. [`cards.json`](cards.json) holds every card in one file. After adding or changing an experiment file, run `node scripts/build-index.mjs` and commit the regenerated indexes (`cards.json`, `llms.txt` and `room/catalog.js`) with it. The optional `Topic` card row files a card in the room under `Tool discovery`, `Client behavior` or `Tasks and events`. Every card also appears in the plain index, including cards with a new or missing topic.

Every experiment file starts with frontmatter that Obsidian reads as properties, above the title:

```yaml
---
tags:
  - experiment-card
  - topic/client-behavior
  - extension/groups
  - model/haiku-5-5
date: 2026-12-06
status: not-reviewed
question: Do direct groups and groups under programmatic tool calling differ?
---
```

Use one `topic/` tag that matches the `Topic` row in lowercase with hyphens. The index build fails when they differ. Add an `extension/` tag (`groups`, `skills`, `tasks`, `events`) for each MCP extension or draft the arms compare or the run measures, and a `model/` tag for each model that ran, without provider or snapshot date. Obsidian tags cannot hold dots or spaces, so write `5-5` for 5.5.

`question` is the card's `Question` row on one line, without links or backticks. Put it in double quotes if it contains a colon followed by a space. The index build fails when the two differ, so change both together.

`status` is `not-reviewed` when the card is written, and `reviewed` once Ola has read it. Only Ola sets `reviewed`. An agent that later changes the wording, figures or conclusions of a reviewed card sets it back to `not-reviewed`.

Add a short `## What was tested` flowchart before `## Card` in every recap. Name the concrete task, show the alternatives that actually ran, and say what was measured. For bundled studies, give each part its own measurement. The room reads the same Mermaid block that GitHub renders. Use one line per branch, for example:

```mermaid
flowchart TD
    setup["Brew the same coffee"]
    setup --> glass["Store it in glass"] --> temperature["Measure the temperature after ten minutes"]
    setup --> steel["Store it in steel"] --> temperature
```

Use simple, unique node IDs and plain-text labels in double quotes. Define each measurement on its first branch and refer to its ID on later branches.

Raw agent traces, logs and anything holding keys, account ids or local paths stay out of git. Cleaned traces go in Hugging Face datasets, linked from the card. What runs cost to make (budgets, billing, spend totals) stays out too. Cost measured as a result stays.

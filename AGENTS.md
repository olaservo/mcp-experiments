# Notes for agents reading this repo

This repo holds what was run and what came out: code, tasks, results and one file per experiment. Interpretation of the results is kept out of it.

Each project folder has its own `AGENTS.md`. Read it before working in that folder, and run commands from inside the folder.

Every experiment file in `<project>/docs/experiments/` opens with a setup diagram and a card. Read those first and the detail under `## Details` only if the question needs it. [`cards.json`](cards.json) holds every card in one file. After adding or changing an experiment file, run `node scripts/build-index.mjs` and commit the regenerated indexes (`cards.json`, `llms.txt` and `room/catalog.js`) with it.

[`docs/card-format.md`](docs/card-format.md) defines the format: the frontmatter, the diagram, every card row and the status values, with a blank file to copy. It is versioned, and each card's `card_format` property says which version it follows. Read it before adding or changing an experiment file. Only Ola sets a card's `status` to `reviewed`.

A survey asks one question of a sample of clients and has no runs. Survey files are in `<project>/docs/surveys/`, and [`docs/survey-format.md`](docs/survey-format.md) defines their format: a card, then one row per client with its answer and the source it rests on. The same build command indexes them.

Raw agent traces, logs and anything holding keys, account ids or local paths stay out of git. Cleaned traces go in Hugging Face datasets, linked from the card. Dollar amounts and prices stay out too. Report tokens.

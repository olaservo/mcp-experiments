# Notes for agents reading this repo

This repo holds what was run and what came out: code, tasks, results and one file per experiment. Interpretation of the results is kept out of it.

Each project folder has its own `AGENTS.md`. Read it before working in that folder, and run commands from inside the folder.

Every experiment file in `<project>/docs/experiments/` opens with a card. Read the card first and the detail under `## Details` only if the question needs it. [`cards.json`](cards.json) holds every card in one file. After adding or changing an experiment file, run `node scripts/build-index.mjs` and commit the regenerated indexes (`cards.json`, `llms.txt` and `room/catalog.js`) with it. The optional `Topic` card row files a card in the room under `Tool discovery`, `Client behavior` or `Tasks and events`. Every card also appears in the plain index, including cards with a new or missing topic.

Raw agent traces, logs and anything holding keys, account ids or local paths stay out of git. Cleaned traces go in Hugging Face datasets, linked from the card. What runs cost to make (budgets, billing, spend totals) stays out too. Cost measured as a result stays.

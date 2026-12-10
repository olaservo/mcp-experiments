# Notes for agents reading this folder

This folder holds what was run and what came out for the Tasks and Events experiments: code, per-run summaries and one file per experiment. Interpretation of the results, such as what they mean for the Tasks extension or the Events drafts, is kept out of it.

Read the [README](README.md) first. Then open only what the question needs:

- One file in `docs/experiments/` per experiment or round, listed in [`docs/results.md`](docs/results.md). Each opens with a setup diagram and a card (a fixed table, headline results and main limits) and ends with its limits and a Check section with the command that recomputes its figures. Read the card first and the detail only if the question needs it.
- `runs/<experiment>/` holds that experiment's code and one `summary.json` per run. Full message histories, job logs and agent traces are not here. Cleaned traces are in the Hugging Face datasets each card links.

The Check commands read the committed summaries, call no model and need no key. Every other script starts HF Jobs or calls a model through the Hugging Face router, which costs money. Do not run those unless the person you are working for asked for a new run.

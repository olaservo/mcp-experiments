# Notes for agents reading this repo

This repo holds what was run and what came out: code, tasks, raw results and one file per run. Interpretation of the results, such as which hypotheses they support and what they mean for the Groups draft, is kept out of it.

Read the [README](README.md) first. Then open only what the question needs:

- One file in `docs/experiments/` per run, linked from the README's results and from the index in [`docs/results.md`](docs/results.md). Each opens with a setup diagram and a card (a fixed table, headline results and main limits) and ends with its limits and a Check section with the command that recomputes its figures. Read the card first and the detail only if the question needs it.
- [`docs/terms.md`](docs/terms.md) for shorthand such as arm letters and `opt2-rec`.
- [`docs/results-files.md`](docs/results-files.md) for what each file in `results/` holds, and which files a later file replaces.
- [`docs/running.md`](docs/running.md) to run anything.

The files in `results/` are the source. When the README or an experiment file disagrees with them, say so in an issue.

The Check commands call no model and need no key. Every other runner, and every script that sends requests, calls a paid API. Do not run those unless the person you are working for asked for a new run. They read keys from the environment or from a `.env` file passed as `--env`.

A proposal for a new run goes in an issue with the hypothesis template.

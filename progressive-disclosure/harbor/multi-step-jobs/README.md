# Multi-step jobs with groups and with tool search, in containers

Runs the trials of [the multi-step jobs card](../../docs/experiments/2026-12-25-multi-step-jobs.md) with the [container kit](../../../kit/README.md). Each trial has its own stand-in for the account, so trials run at the same time and nothing outside the container changes.

## What is here

- `standin.ts`: answers every tool of the catalog from its method, path and schema, over the state a job starts from. Its first lines give the rules.
- `trial.ts`: one trial. It serves the catalog over MCP with the stand-in behind it, and runs the loop on the Messages API in one of the four versions.
- `draw.mjs`: the seeded order of products the jobs were written about. `written-single.json` and `written-cross.json`: the jobs as their writers left them.
- `make_jobs.py`: adds each job's starting state, key and solution, and writes [`tasks/multi-step-jobs.json`](../../tasks/multi-step-jobs.json).
- `tasks.py`: the jobs and the scorer, for the kit. `check_key.py`: runs each solution, and broken forms of it, through the stand-in and the scorer. `routes.py`: other right ways through the jobs and near misses, which it runs too.
- `table.py`: the published rows and the card's tables.

## Build, check and run

`build/` is not committed. From `progressive-disclosure/`:

```bash
npm ci && npm run vendor:full                     # the full catalog. Do not commit what it changes in src/vendor
python harbor/multi-step-jobs/make_jobs.py        # tasks/multi-step-jobs.json
node harbor/multi-step-jobs/bundle.mjs            # build/trial.mjs, build/solve.mjs, build/worlds.json
python harbor/multi-step-jobs/check_key.py
python harbor/multi-step-jobs/table.py test
```

From the repo's root, on Linux with Docker:

```bash
uv run kit/run.py build  progressive-disclosure/harbor/multi-step-jobs/experiment.toml
uv run kit/run.py check  progressive-disclosure/harbor/multi-step-jobs/experiment.toml
uv run kit/run.py trials progressive-disclosure/harbor/multi-step-jobs/experiment.toml <out folder> --samples 1
```

`trials` needs `ANTHROPIC_API_KEY`, a key made for experiments with a spend limit. `check` calls no model.

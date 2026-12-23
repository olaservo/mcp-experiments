# Code mode over MCP Resources: runner

Card: [`docs/experiments/2026-12-19-code-mode-over-resources.md`](../../docs/experiments/2026-12-19-code-mode-over-resources.md). pi 1.10.0 with an MCP server's `exposure` set to `direct` against pi's default `codemode`, on two tasks over a plain core-Resources server.

- `fixtures.mjs`: tickets and log generated in memory from a seed. `node fixtures.mjs` prints the answer key.
- `server.mjs`: `resources/list` and `resources/read` only, with a wire log of every message and its size in `$WIRE_LOG`.
- `run.mjs <arm> <task> <id> [model]`: one trial in a fresh agent dir under `runs/<id>/`, from an empty working directory outside this folder. Needs `npm ci` and `OPENROUTER_API_KEY`.
- `batch.mjs <model> <tag> <reps>`: the clean runs.
- `summarize.mjs` scores every trial against the key into `results.json`. `cells.mjs` prints the per-cell table.

`runs/<id>/` holds `summary.json` and the wire log for each trial. The `pilot-*` trials are not counted. The raw pi sessions, stdout and stderr are not in the repo.

After the runs, dollar amounts and the batch's cost limit were removed from the scripts and summaries, along with the session file paths, and the key now comes from the environment.

Recompute the figures without a model call:

```bash
node summarize.mjs && node cells.mjs
```

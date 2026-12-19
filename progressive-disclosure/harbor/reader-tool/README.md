# Reader tool for long results, in containers

Runs the trials of [the reader tool card](../../docs/experiments/2026-12-19-reader-tool-for-long-results.md) with the [container kit](../../../kit/README.md). The pilot on that card did not use it.

Questions, data and the scorer are in [`runs/2026-12-19-reader-tool`](../../runs/2026-12-19-reader-tool/). `image/requirements.txt` is fast-agent's lock file at the client's commit, exported with `uv export --frozen --no-dev --no-emit-project --no-hashes --no-header`.

A trial makes at most 12 model calls. The pilot allowed 31.

# Open requests with tool search and with groups, in containers

Runs the trials of [the open requests card](../../docs/experiments/2026-12-23-open-requests-search-and-groups.md) with the [container kit](../../../kit/README.md). Every trial changes the dedicated eval account, so the kit runs one at a time and calls [`scripts/open/host.ts`](../../scripts/open/host.ts) on this machine before and after each: it resets the account, plants the task's problems, and checks the end state.

## What is here

- `server.ts`: one process inside the container with every MCP server of a trial. Cloudflare's 3,036 tools as the flat build, as the `opt2-rec` groups build, and as the flat build with the groups' names and descriptions in `instructions`. Calls go to the real API. The 20 other servers answer from `others/` and record each call.
- `others/`: the tool lists of 20 published MCP servers, with where each was read in `sources.tsv`.
- `image/trial.py`: one trial with fast-agent. `image/requirements.txt` is fast-agent's lock file at the client's commit, exported with `uv export --frozen --no-dev --no-emit-project --no-hashes --no-header`.
- `tasks.py`: the requests. The seeds, planted problems and checks are in [`tasks/open-requests.json`](../../tasks/open-requests.json) and never go in the image. [`tasks/open-fixture.json`](../../tasks/open-fixture.json) is a task for the scripted trials only.
- `search_probe.py`: plain queries through `search_tools`, no model. `listing_check.py`: compares the listing the two arms show.
- `analyze.py`: recomputes the card's figures from the collected rows, with no model.
- `harder_table.py`: recomputes the harder round's figures from the rows in [`results/open`](../../results/open/harder-one-sample.jsonl), with no model.
- `code_table.py`: the figures of [the round with a fault in the code](../../docs/experiments/2026-12-24-open-requests-code-faults.md), from its rows, with no model.
- `account_checks.py`: three facts about Cloudflare that verdicts rest on, tried on the eval account, with no model.

## Build

`build/` is not committed. Make its two files first, from `progressive-disclosure/`:

```bash
npm ci && npm run vendor:full              # the full catalog
node harbor/open-requests/bundle.mjs       # build/server.mjs
git -C <fast-agent checkout> archive --format=tar.gz --prefix=fast-agent/ \
  -o "$PWD/harbor/open-requests/build/fast-agent.tar.gz" <the commit in image/Dockerfile>
```

The image build stops if the archive was made from another commit.

## Check and run

`CLOUDFLARE_EVAL_API_TOKEN` and `CLOUDFLARE_EVAL_ACCOUNT_ID` must be set, for the eval account only. The token goes into each container, where the model could read it. `check` runs the scripted trials against that account with no model.

```bash
uv run kit/run.py build  progressive-disclosure/harbor/open-requests/experiment.toml
uv run kit/run.py check  progressive-disclosure/harbor/open-requests/experiment.toml
uv run kit/run.py trials progressive-disclosure/harbor/open-requests/experiment.toml <out folder> --samples 1
```

A trial makes at most 64 model calls. `ROUND=hidden` runs the harder requests in [`tasks/open-requests-hidden.json`](../../tasks/open-requests-hidden.json) with the pilot's two named tasks, and `round.py` runs such a round with a stop on spend and on the account's daily KV limit. `ROUND=code` does the same with [`tasks/open-requests-code.json`](../../tasks/open-requests-code.json). `ROUND=full` runs every task in place of the pilot's draw in [`tasks/open-pilot.json`](../../tasks/open-pilot.json).

# House rules for a company database, in containers

The card is [2026-12-24-house-rules.md](../../docs/experiments/2026-12-24-house-rules.md). The kit's own page is [kit/README.md](../../../kit/README.md).

- `procedures.json`: the 24 house procedures, one text for every version.
- `server.ts`: the database server in its six versions, in front of MCP Toolbox for Databases, and the other servers. `bundle.mjs` bundles it.
- `../../tasks/house-rules.json`: the requests, with the SQL that checks each job and rule, known fixes, and the triggers of the `enforced` tasks. It never goes in the image.
- `tasks.py`: the commands that prepare and check each trial's database, and the verdict.
- `reference_check.py`: tries the checks against the known fixes. No model.
- `table.py`: the published rows and the card's tables. No model.

## Build and check

`build/` is not in git. It needs two files:

```bash
npm ci
node harbor/house-rules/bundle.mjs                                          # build/server.mjs
git -C <fast-agent fork> archive --format=tar.gz -o "$PWD/harbor/house-rules/build/fast-agent.tar.gz" a85045e46f71393dfeddf4fdd0016eabbf1b8a62
uv run ../kit/run.py build harbor/house-rules/experiment.toml
uv run ../kit/run.py check harbor/house-rules/experiment.toml
```

The command that runs `reference_check.py` is at the top of that file.

## Rules with a downside

`downside.toml`, `downside-procedures.json`, `downside_tasks.py` and `downside_table.py` are a second experiment on the same image, client and scorer ([card](../../docs/experiments/2026-12-24-rules-with-a-downside.md)). Its tasks are in `tasks/rules-with-a-downside.json`. Run it with `round.py <out> --experiment downside.toml --tasks all --stop <dollars>`.

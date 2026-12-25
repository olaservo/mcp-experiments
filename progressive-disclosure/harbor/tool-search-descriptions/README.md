# Tool search with descriptions, in containers

The card is [2026-12-25-tool-search-with-descriptions.md](../../docs/experiments/2026-12-25-tool-search-with-descriptions.md). The tasks, checks, database and server are those of [house-rules](../house-rules/README.md), and the image is built on that of [one-mechanism](../one-mechanism/README.md), tagged `house-rules:v3`.

`build/` is not in git. It needs the client, beside the house-rules server bundle:

```bash
node harbor/house-rules/bundle.mjs
git -C <fast-agent fork> archive --format=tar.gz -o "$PWD/harbor/tool-search-descriptions/build/fast-agent.tar.gz" 203d159d63338ac676dde9390d390c82f49c8f72
uv run ../kit/run.py build harbor/tool-search-descriptions/experiment.toml
uv run ../kit/run.py check harbor/tool-search-descriptions/experiment.toml
```

Run it with `python harbor/house-rules/round.py <out> --experiment ../tool-search-descriptions/experiment.toml --tasks all --samples 4 --stop <dollars>`.

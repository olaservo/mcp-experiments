# One mechanism for groups and skills, in containers

The card is [2026-12-24-one-mechanism-for-groups-and-skills.md](../../docs/experiments/2026-12-24-one-mechanism-for-groups-and-skills.md). The tasks, checks, database and server are those of [house-rules](../house-rules/README.md), and the image is built on its image, tagged `house-rules:matched`.

- `experiment.toml`: the versions and the scripted trials.
- `image/Dockerfile`: the house-rules image with the merged client.
- `wire_check.py`: compares our server's Skills revision 2 with the working group's prototype. No model.
- `table.py`: the published rows and the card's tables. No model.

`build/` is not in git. It needs two files, beside the house-rules server bundle:

```bash
node harbor/house-rules/bundle.mjs
git -C <fast-agent fork> archive --format=tar.gz -o "$PWD/harbor/one-mechanism/build/fast-agent.tar.gz" 11a1ebb4061dbcf66d78a4b279df7d36615d94bc
git -C <progressive-disclosure-wg> archive --format=tar.gz -o "$PWD/harbor/one-mechanism/build/mcp-skills-v2.tar.gz" 5b235ea8a2b659dbed58623c0ad90d8060e442f9:sdk/python
uv run ../kit/run.py build harbor/one-mechanism/experiment.toml
uv run ../kit/run.py check harbor/one-mechanism/experiment.toml
```

Run it with `python harbor/house-rules/round.py <out> --experiment ../one-mechanism/experiment.toml --tasks all --stop <dollars>`.

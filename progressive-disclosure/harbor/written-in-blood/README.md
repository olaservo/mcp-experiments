# Written in Blood

The servers, trials, tasks and scorer of [Written in Blood](../../docs/experiments/2026-12-23-written-in-blood.md). Trials run with the [container kit](../../../kit/README.md).

- `tasks/`: 16 tasks and an example. `request.md` is what the agent is asked. `tests.blood` is hidden from it. `reference.blood` has to pass and `wrong/*.blood` has to fail. Several tests are adapted from Blood's own ([MIT](https://github.com/anomalyco/blood/blob/v0.0.20/LICENSE)), as `based_on` in `meta.json` says.
- `check.py`: runs those programs. `runner.py` is the part inside the container and `scorer.py` starts it.
- `probe.py`: one request for each task with no manuals and one with the pages it needs. No tools.

- `manuals/`: `products.json` has the pinned commit and the pages of each product, and `groups.json` our descriptions of the groups. `build.py` makes `build/manuals.json`, which every arm is served from, and `build/given.json`.
- `server.ts`: one process with every MCP server of a trial. `check-server.ts` reads every page through all three arms and compares them, with no model.
- `image/trial.py`: one trial with fast-agent. `image/program.py` takes the program out of an answer and gets the compiler's errors.
- `tasks.py`: the requests, and the score of an answer. `pilot.py`: runs trials in small batches up to a spend stop. `analyze.py`: tables from the collected trials.

The scorer needs an image built from the `Dockerfile` as `blood-scorer:local`, and `BLOOD_DIR` with the Blood v0.0.20 release and its repository at that tag.

## Build

`build/` is not committed. It needs a folder with each product's files at the commit in `products.json`, and for Blood also the two signature files of the release, as `blood/sigs/std.sig` and `blood/sigs/pkg.sig`. From `progressive-disclosure/`:

```bash
npm ci
python harbor/written-in-blood/manuals/build.py <that folder>
node harbor/written-in-blood/bundle.mjs
npx tsx harbor/written-in-blood/check-server.ts
```

Then put the release in `build/blood`, the repository's `pkg` folder in `build/pkg`, and fast-agent's archive in `build/fast-agent.tar.gz`, made as in [open requests](../open-requests/README.md#build).

## Check and run

```bash
export BLOOD_DIR=<release and repository>
uv run kit/run.py build  progressive-disclosure/harbor/written-in-blood/experiment.toml
uv run kit/run.py check  progressive-disclosure/harbor/written-in-blood/experiment.toml
cd progressive-disclosure/harbor/written-in-blood
python pilot.py <out folder> --stop <dollars> --models deepseek --tasks address-owners,name-votes
python analyze.py <out folder>
```

The trials need `HF_TOKEN`, a key limited to inference. The model could read it in the `compiler` arm.

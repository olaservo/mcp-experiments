# Container kit

Runs an experiment's trials in Docker containers through [Harbor](https://github.com/harbor-framework/harbor), so a model cannot reach the machine they run on. Each trial gets a fresh container with no network except the model provider.

Needs Linux with Docker, Docker's `buildx` plugin, and [uv](https://docs.astral.sh/uv/). `uv run` installs the pinned Harbor by itself.

## Commands

```bash
uv run kit/run.py build   <experiment.toml>
uv run kit/run.py check   <experiment.toml>
uv run kit/run.py trials  <experiment.toml> <out folder> --samples 1 --models deepseek
uv run kit/run.py collect <experiment.toml> <out folder>
```

- `build` makes the image. It stops if the file with the answers would go in.
- `check` tests the isolation from inside a container, then runs the scripted trials. It calls no model. Run it on each new machine and after each change to the image.
- `trials` runs every model, version, task and sample, then collects. `--models`, `--versions` and `--tasks` pick some of them.
- `collect` copies each finished trial to `<out folder>/rows` as `<model>-<version>-<task>-<sample>.json`, with its saved messages next to it. The experiment's own scorer reads that folder.

`<out folder>` holds raw traces. Keep it out of git.

## What an experiment supplies

[`progressive-disclosure/harbor/reader-tool`](../progressive-disclosure/harbor/reader-tool/) is a working example to copy.

- `experiment.toml`: the image name, versions, models with their key's name and provider host, samples, time limit, and scripted trials.
- `image/`: a Dockerfile that makes a user named `agent`, and the program that runs one trial.
- A tasks file, kept out of the image, with `TASKS` (name to a tuple whose first item is the question) and `correct(task, answer)`.

The trial program gets `VERSION`, `MODEL`, everything under `[env]` and the model's key as environment variables, and the question in `/logs/agent/question.txt`. It writes `/logs/agent/row.json` with at least `answer`, and `history.json` with the messages. It can drive any client.

## What the isolation covers

- The container runs as a user without root, with no folder from the host except its own logs.
- Network access is off. While a trial runs it can reach the hosts listed for its model and nothing else.
- Answers are scored outside the container, after the trial.

A model can still read what is in its own container: the server's data and the provider key. Use a key made for the experiment, limited to inference, with a spend limit. Search the traces for it before sharing them.

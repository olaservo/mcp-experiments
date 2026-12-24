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

- `build` makes the image. It stops if a file with the answers would go in.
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

## Tasks that change something outside the container

[`progressive-disclosure/harbor/open-requests`](../progressive-disclosure/harbor/open-requests/) is the example. Its trials change a real account, so each task's starting state is put in place from this machine and the end state is checked from it. These settings are all optional.

- `[host]`: commands run on this machine, in the folder `cwd` names. `prepare` runs before each trial that has a task to plant, with `{task}` and `{trial}` filled in. `score` runs after it, with `{task}`, `{trial}` and `{logs}` (the trial's log folder), and prints JSON with `pass`. The JSON is saved as `score.json` and copied into the trial's row. `teardown` runs after each job.
- `parallel = 1` is required with `[host]`, since the trials share what the commands change.
- `secrets`: names of environment variables passed to every trial's command, as a model's key is. They never go in a job file.
- `hosts`: hosts every trial can reach, besides its model's.
- `private`: more files that hold answers. `build` keeps them out of the image, and `check` looks for their content in a container.

A scripted trial can name the `task` to plant. `passes` is the verdict `score` must give for it, and each string in `shows` must be in the score's JSON. `expect` strings must be in `history.json` or `surface.json`, and `absent` strings in neither.

## Tasks that change something inside the container

[`progressive-disclosure/harbor/house-rules`](../progressive-disclosure/harbor/house-rules/) is the example. Each trial has its own database, so trials can run at the same time. The tasks file can define three functions, and then decides the score with them:

- `before(task)`: named shell commands that run in the container before the agent starts. What they print is kept in the trial's folder as `before.json`, outside the container.
- `after(task)`: named shell commands that run in the container once the agent has ended, so a check is never there for a model to read.
- `verdict(task, first, last, logs)`: gets what both printed and the log folder, and returns the score with `pass`.

A scripted trial's `task`, `passes` and `shows` work the same way as above.

## What the isolation covers

- The container runs as a user without root, with no folder from the host except its own logs.
- Network access is off. While a trial runs it can reach the hosts listed for its model and nothing else.
- Answers are scored outside the container, after the trial.

A model can still read what is in its own container: the server's data, the provider key and any `secrets`. Use keys made for the experiment: a provider key limited to inference, with a spend limit, and other keys limited to what the trials change. Search the traces for them before sharing them.

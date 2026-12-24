# Learning from a server or from the source

The trials of [Learning from a server or from the source](../../docs/experiments/2026-12-23-server-or-source.md). They use the servers, pages and scorer of [Written in Blood](../written-in-blood/README.md) and run with the [container kit](../../../kit/README.md).

- `tasks/`: the requests, with hidden tests, a reference program, wrong programs, and in `meta.json` the `facts` a right program needs.
- `image/`: `trial.py` is one trial. The compiler and the packages' source belong to the user `keeper`. `client.py` is the agent's `blood` command, which sends the package to `service.py`, and `starter.c` starts that service as `keeper`. The commands that print documentation or source are off.
- `build.py`: the pages, for the servers and as files, with Blood's own list of its packages.
- `reading.py`: the tokens and times of a trial, and where it first saw each fact. `analyze.py`: tables from the collected trials.
- `pilot.py`: every version of one task at a time, up to a spend stop.

## Build

Build Written in Blood first, and its image as `written-in-blood:local`. Then put a bare clone of Blood's repository, up to v0.0.20, in `build/blood.git`, and from this folder:

```bash
python build.py <a checkout of Blood's repository at v0.0.20>
uv run ../../../kit/run.py build experiment.toml
uv run ../../../kit/run.py check experiment.toml
```

The base image has to keep the `setuid` bit, so the containers cannot run with `no-new-privileges`.

## Run

```bash
export BLOOD_DIR=<release and repository>
python pilot.py <out folder> --stop <dollars>
python analyze.py <out folder> <Blood source> --rows <file>
```

The trials need `HF_TOKEN`, a key limited to inference. The model has a shell in every version and could read it.

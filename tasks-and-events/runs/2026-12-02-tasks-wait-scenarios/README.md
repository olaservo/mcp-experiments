# Code for the tasks wait scenarios, 2026-12-02

The runner and analysis scripts for [the experiment file](../../docs/experiments/2026-12-02-tasks-wait-scenarios.md), and `runs/<label>/summary.json` for each of the 48 runs. Run histories, job logs and cleaned traces are in the public dataset [olaservo/mcp-tasks-hf-jobs-traces](https://huggingface.co/datasets/olaservo/mcp-tasks-hf-jobs-traces/tree/main/tasks-wait-scenarios-2026-12-02), with the client changes as diffs in its `code/patches/`.

## Builds

- Server: server C of [the tasks arm](../2026-12-02-tasks-arm-hf-jobs/README.md), olaservo/hf-mcp-server `exp/job-tasks` at `0b0d183`, with `MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_SECRET=<secret> MCP_TASK_EVENT_SOURCE=log_lines WEB_APP_PORT=3919`.
- Clients, all on olaservo/fast-agent:
  - `base`: `56045c7b2` on [`exp/task-event-source-on-1141`](https://github.com/olaservo/fast-agent/tree/exp/task-event-source-on-1141): [evalstate/fast-agent#1129](https://github.com/evalstate/fast-agent/pull/1129) at `ccb40f9bd` (after #1140 was merged) plus the `eventSource` client.
  - `narrow`: `b2c3b9854` on [`exp/task-event-source`](https://github.com/olaservo/fast-agent/tree/exp/task-event-source), the `task_events_v2` client of the tasks arm.
  - `general`: `02cb42e9d`, `base` plus [evalstate/fast-agent#1141](https://github.com/evalstate/fast-agent/pull/1141), on the same branch as `base`.

## Files

- `run_scenario.py`: one run. `jobs.py`: the training, validation and data-prep job scripts. `wake.py` and `fastagent.config.yaml`: copied from the tasks arm. `run.sh`: one run with the client's worktree on `PYTHONPATH`. `batch.txt`: the 48 runs in launch order.
- `recover.py`: rebuilt every run's `summary.json` from fast-agent's saved session, the run log and the HF Jobs API, after the runner failed at its save step on labels that ended in a carriage return. Every summary here is a rebuilt one (`"recovered": true`).
- `aggregate.py`: means per scenario, model and client, with each cell's model cost.
- `runs/<label>/summary.json`: one per run, named `<model>-<scenario>-<client>-<repeat>`.

## Running

Runs call models through the HF router and start HF Jobs, so they cost money. The runner reads the HF token from `~/.cache/huggingface/token`.

- One run: `FAST_AGENT_DIR=<fast-agent checkout> SCENARIO_WORKTREES=<folder with base, narrow and general worktrees> ./run.sh SCENARIO CLIENT MODEL_KEY LABEL`. `run.sh` uses the checkout's venv. `run_scenario.py` checks that it imported fast-agent from a worktree named after the client inside a folder named `_fa-scenarios`.
- The batch: `xargs -P 6 -L 1 ./run.sh < batch.txt`, with `batch.txt` in LF line endings.
- `recover.py` reads the source folder's `logs/` and fast-agent's sessions, which are not in this repo.

Reading the results calls no model: `python aggregate.py` from this folder.

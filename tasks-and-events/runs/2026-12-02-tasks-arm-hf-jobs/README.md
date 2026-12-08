# Code for the tasks arm on HF jobs, 2026-12-02

The runner and analysis scripts for [the experiment file](../../docs/experiments/2026-12-02-tasks-arm-hf-jobs.md), and `runs/<label>/summary.json` for every run it counts. Run histories, job logs and cleaned traces are in the public dataset [olaservo/mcp-tasks-hf-jobs-traces](https://huggingface.co/datasets/olaservo/mcp-tasks-hf-jobs-traces) under `hf-jobs-2026-12-02/`, with the client and server changes as diffs in its `code/patches/`.

## Builds

- Client: olaservo/fast-agent. The first four arms ran at `2fecbba06` and `task_events_v2` at `b2c3b9854`, both on branch [`exp/task-event-source`](https://github.com/olaservo/fast-agent/tree/exp/task-event-source): [evalstate/fast-agent#1129](https://github.com/evalstate/fast-agent/pull/1129) at `1183e313d` plus an `eventSource` client for [ext-events#2](https://github.com/modelcontextprotocol/ext-events/pull/2) and the `tasks/get` fix proposed as [#1140](https://github.com/evalstate/fast-agent/pull/1140). `task_events_v3` ran at `02cb42e9d` on [`exp/task-event-source-on-1141`](https://github.com/olaservo/fast-agent/tree/exp/task-event-source-on-1141): #1129 after #1140 was merged into it, the same `eventSource` client, and [#1141](https://github.com/evalstate/fast-agent/pull/1141).
- Server: olaservo/hf-mcp-server branch [`exp/job-tasks`](https://github.com/olaservo/hf-mcp-server/tree/exp/job-tasks) at `0b0d183`: a `job.log_lines` event, SEP-2663 tasks for `hf_jobs run` and `uv`, and `eventSource` on those tasks.

## Servers

Build the server with `pnpm install`, `pnpm --filter @llmindset/hf-mcp build`, then `cd packages/app && pnpm run build:server`. Start each instance from `packages/app` with `TRANSPORT=streamableHttpJson WEB_APP_PORT=<port> node dist/server/streamableHttp.js` and:

| Name | Port | Environment | Arms |
|------|------|-------------|------|
| D | 3916 | `MCP_EVENTS_ENABLED=false` | poll |
| A | 3917 | `MCP_EVENTS_ENABLED=true` | status_events |
| B | 3918 | `MCP_EVENTS_ENABLED=false MCP_TASKS_ENABLED=true MCP_TASK_SECRET=<secret>` | task |
| C | 3919 | `MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_SECRET=<secret> MCP_TASK_EVENT_SOURCE=log_lines` | task_events, task_events_v2, task_events_v3 |

The secret signs task ids. Any long random string works.

## Files

- `run_arm.py`: one run. `job.py`: the simulated training script. `job_real.py`: the real training job, used when `JOB=real`. `wake.py`: wakes the model on events and counts `events/poll` and `tasks/get`. `fastagent.config.yaml`: the four servers.
- `batch.sh`: the first four arms on GLM and DeepSeek. `run_wt.sh`: one run with the matching client worktree on `PYTHONPATH`, used for the 2026-12-04 runs listed in `batch-minimax.txt`, `batch-qwen.txt` and `batch-real.txt`.
- `aggregate.py`: means per arm and model. `table.py`: one line per run. `calls.py`: a run's tool calls and results, which needs the run's `history.json` from the dataset.
- `repro/tasks_get_loop.py <fast-agent src>`: counts `tasks/get` during a foreground wait beside a sleeping background watcher.
- `runs/<label>/summary.json`: one per run, named `<model>-<arm>-<repeat>`, with `-real-` for the real job.

The source folder's `aggregate.py` also priced every saved run. That part is left out here.

## Running

Runs call models through the HF router and start HF Jobs, so they cost money. The runner reads the HF token from `~/.cache/huggingface/token`.

- One run: `uv run --project <fast-agent checkout> python run_arm.py ARM MODEL LABEL`.
- The first four arms of each model, in parallel per model: `FAST_AGENT_DIR=<fast-agent checkout> bash batch.sh REPEAT glm deepseek`.
- One 2026-12-04 run: `FAST_AGENT_DIR=<fast-agent checkout> CLIENT_WORKTREES=<folder with the arms and narrow worktrees> ./run_wt.sh ARM MODEL_KEY LABEL`, with `JOB=real` for the lines of `batch-real.txt`.

Reading the results calls no model: `python aggregate.py` and `python table.py [GLOB]` from this folder.

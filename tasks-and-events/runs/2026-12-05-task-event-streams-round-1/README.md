# Task event streams

Tests Luca's Task Event Streams draft at `f45b085` (ext-events#2) and the design questions raised on it since 2026-12-04: Peter's comment that a model should choose which streams reach it (r4803423115), Girish's normal stream end (ext-events#26), and Shaun's question in #tasks-events-wg about Tasks and programmatic tool calling. Follows [`../2026-12-02-tasks-arm-hf-jobs/`](../2026-12-02-tasks-arm-hf-jobs/), which this folder copies `job.py`, `job_real.py` and `wake.py` from. Wire shapes: `SPEC.md`. Write-up: [`../../docs/experiments/2026-12-05-task-event-streams-round-1.md`](../../docs/experiments/2026-12-05-task-event-streams-round-1.md).

An agent starts the real training job from `job_real.py` with `hf_jobs uv`. In the `diverge` task it must cancel the job if the eval loss rises twice in a row. In the `result` task it only reports the final loss and run token.

## Versions

- Server: [olaservo/hf-mcp-server](https://github.com/olaservo/hf-mcp-server) branch `exp/task-event-streams` at `e1f1a56` (from `exp/job-tasks` at `0b0d183`).
- Client: [olaservo/fast-agent](https://github.com/olaservo/fast-agent) branch `exp/task-event-streams` at `5c1e52df3` (from `02cb42e9d`, #1129 with #1140 and #1141). `tasks wait` returns on any background update.
- Models through the HF router: `deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra`, `MiniMaxAI/MiniMax-M3.1-Flash:together`, `Qwen/Qwen4-35B-A3B:morph`.

## Arms and servers

| Arm | Server | Where | Server mode | Client |
|---|---|---|---|---|
| logs | hf_e, port 3920 | Windows | `MCP_TASK_EVENT_STREAM=log_lines` | `task_event_streams: auto` |
| metrics | hf_f, 3921 | Windows | `metrics` | `auto` |
| choice | hf_g, 3922 | Windows | `choice` (`eventStreams` with both) | `choice` |
| ptc_task | hf_w1, 3930 | WSL | `metrics` | `auto`, `ptc.enabled: true` |
| ptc_plain | hf_w2, 3931 | WSL | tasks and events off | `ptc.enabled: true` |

fast-agent's programmatic tool calling refuses to start when `os.name != "posix"`, so the PTC arms ran in a WSL Ubuntu distro on the same Windows machine, from `/var/tmp/task-streams` (server clone, client clone, and a copy of this folder's runner in `exp/`). WSL could not reach the Windows servers through the firewall, so it ran its own.

Windows servers: `bash start_servers.sh <server checkout>/packages/app <secret file>`. All servers also need `TRANSPORT=streamableHttpJson MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_SECRET=<secret>`, except hf_w2. The secret stays local.

## Running

These start HF Jobs and call models through the HF router.

- One Windows run: `FAST_AGENT_DIR=<fast-agent checkout whose venv is used> CLIENT_WORKTREE=<client checkout at exp/task-event-streams> bash run.sh ARM TASK MODEL_KEY LABEL`.
- Windows batch: `xargs -P 5 -L 1 bash run.sh < batch.txt` (54 runs). PTC batch in WSL: `xargs -P 3 -L 1 ./run.sh < batch-ptc.txt` (36 runs), with `HF_TOKEN` passed in through `WSLENV`. `batch-ptc-rest.txt` holds the 13 PTC runs rerun after the first batch was stopped.
- `rescore.py` judges every job a run started, from each run's `history.json` and the HF Jobs API. It wrote `rescore.json`. The histories are not in this repo.

## Reading the results

These read only the files here.

- `python aggregate.py runs`: per arm, task and model, with the first judge's `answered_correctly` in the `ok` column.
- `python check.py`: the figures in the write-up, from `rescore.json` and the summaries.

## Files

- `runs/<label>/summary.json`: one per run. PTC runs were copied back from WSL. Histories, job logs and traces are not here. Cleaned traces are in the Hugging Face dataset linked from the write-up.
- `rescore.json`: the rescored outcome and every job of each run.
- `aggregate.py` had a spend line and read the smoke runs. Both were removed when it was copied here.

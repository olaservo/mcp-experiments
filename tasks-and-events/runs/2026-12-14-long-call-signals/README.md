# Long-call signals: runner

Card: [`docs/experiments/2026-12-14-long-call-signals.md`](../../docs/experiments/2026-12-14-long-call-signals.md). This folder holds the first step: `none` and `description`, both on the stock client.

## Builds

- Client: fast-agent v0.10.83 at `0dd10d9c0` in `/var/tmp/task-streams/fa-cg-stock`, the stock build of [plain coroutines with guidance](../2026-12-14-coroutines-with-guidance/), with its venv from `uv sync --frozen`. Code mode on, `protocol_mode: modern`, `task_foreground_timeout_seconds: 30`.
- Test server: `server_lcs.py`, on the MCP Python SDK in that venv (mcp 2.3.0), following the tasks wiring of fast-agent's `examples/mcp/tasks/playground/app.py` at `0dd10d9c0`. One process per run, on a free port.
- Models: DeepSeek V4.1 Flash 1017 and Qwen4 35B-A3B on deepinfra through the HF router, at fast-agent's default reasoning settings.

## Files

- `tasks_lcs.py`: the 8 first-step tasks, the fixed data and the answer keys. `python tasks_lcs.py` prints each task's prompt and key.
- `server_lcs.py`: four tools marked read-only, on fixed data. Each run's server is reached under a random path. `region_sales_report` and `store_audit` return a task in `working` and complete after 60 s. `store_status` and `list_regions` answer at once. With `LCS_DESCRIPTION=1` the two long tools' descriptions end with "This call can take minutes and may run as a task." It logs every call, `tasks/get`, `tasks/cancel` and task completion to the run's `calls.jsonl`.
- `run_lcs.py`: one run, one turn, 20-minute deadline, 40 model calls. Writes `summary.json` (with the agent's full instruction), `history.json`, `tools.json` and `calls.jsonl`. A run that ends in a provider error is marked for one rerun. `check` lists the tools and checks the arm's text with no model call. `probe` runs a fixed program through the passthrough model.
- `score_lcs.py RUNS BATCH`: all at once, together, wasted, checked first, correct, rejected and failed code, and the first-step rule, for the batch file's labels only. No model call.
- `make_batch.py` writes `batch.txt` (64 runs, shuffled with a fixed seed). `pilot.txt` holds the two pilot runs.
- `run.sh`, `lcs.sh`, `launch.sh`: one run, a batch, and the launch from Git Bash.
- `pilot-runs/`: the probe and the two pilot runs, without their histories.

## Running

From Git Bash on Windows with WSL: `bash launch.sh <batch file> <parallel>`. It passes the HF token into WSL by name. Runs land in `/var/tmp/task-streams/exp/long-call-signals/runs`. Then `python score_lcs.py runs batch.txt` there.

Each run has its own server, so runs share nothing but the model provider and can go several at a time.

# Task handles in code: runner

Card: [`docs/experiments/2026-12-14-task-handles-in-code.md`](../../docs/experiments/2026-12-14-task-handles-in-code.md). Two arms, three tasks (part 1 start runs, part 2 growing watch runs and later-message runs), five models. Adapted from [the previous experiment's runner](../2026-12-14-coroutines-with-guidance/).

## Builds

- Server: olaservo/hf-mcp-server `exp/coroutines-guidance` at `b55c4a0`, one instance on port 3930 with the stock `hf_jobs` text.
- Clients: olaservo/fast-agent `exp/cg-handle` at `529e72fa4` (v0.10.83 plus the `nested_tasks` commit) in `/var/tmp/task-streams/fa-cg-handle` for `undeclared`, and `exp/th-typed` in `fa-th-typed` for `typed`. Each has its own venv.
- Models: DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash on deepinfra, and Claude Haiku 5.5 and GPT-6 Luna on their own APIs, at fast-agent's default reasoning settings.

## Files

- `run_th.py` runs one trial. `run.sh` picks the arm's venv and the model. `th.sh` starts the server and runs a batch file.
- `judge_th.py` judges every run after the batch and writes `rerun.txt`. It is the previous experiment's `judge_cg.py`, with `later` runs judged as report runs and `start` runs left to the scorer.
- `labels_th.py` is the previous experiment's `labels_cg.py`: how each run's code started, found and cancelled its job, including `cancel_route`.
- `score_th.py` scores the card's measures and comparisons from the run directories (see its docstring). Tried on the previous experiment's handle runs and on round 5's `ptc_detach` runs, where it finds the same start failures as a count by hand.
- `make_batch.py` writes `batch.txt` (420 runs), `pilot.txt` (12 runs, not counted), `check.txt` and `probe.txt`.
- `provenance.py` records the exact source of both client builds, the server, the runner files and the job's unpinned parts, as in the previous experiment.
- `job.py`, `job_real.py`, `job_r3.py`, `wake_r4.py`, `judge_r4.py` and `cleanup_r4.py` are copied from the previous experiment unchanged.

## Running

From Git Bash on Windows with WSL: `PROVIDER_ENV=<path to a .env file> bash launch.sh <batch file> <parallel>`. Runs land in `/var/tmp/task-streams/exp/task-handles-in-code/runs`.

`pilot2.txt` (written by hand) is the second pilot: GLM, Haiku and Luna, both arms, start task only.

`check.txt` makes no model call and starts no job. It checks that both arms list the stock `hf_jobs` text and that only `typed` shows the Task class.

`probe.txt` makes no model call and starts one job per arm. The passthrough model runs a fixed program that starts a growing job, finds it, reads its log and cancels it through the task after the second rise.

After a batch: `python judge_th.py runs runs-replaced`, then `python labels_th.py runs`, `python score_th.py runs` and `python counts_th.py runs runs-replaced`. For each line of `rerun.txt`, remove `claims/<label>`, move `runs/<label>` and its log to `runs-replaced/`, then run `rerun.txt` as a batch and judge again. The `rerun.txt` here is the batch's 16 reruns.

`score_th.py scores.json` prints the planned comparisons from the saved scores. `counts_th.py` holds the card's other counts.

To export cleaned traces: `bash launch.sh <OUT_DIR as a WSL path> - export_traces_th.sh`, with `TRACE_FORBIDDEN` set to names that must not appear.

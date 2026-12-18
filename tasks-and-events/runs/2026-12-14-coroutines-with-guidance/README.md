# Plain coroutines with guidance: runner

Card: [`docs/experiments/2026-12-14-coroutines-with-guidance.md`](../../docs/experiments/2026-12-14-coroutines-with-guidance.md). Four arms, three tasks (growing and steady watch runs, report runs), three models. Adapted from [round 5's runner](../2026-12-07-task-event-streams-round-5/).

## Builds

- Server: olaservo/hf-mcp-server `exp/coroutines-guidance` at `b55c4a0`, which is `b85a6c7` (rounds 4 and 5) plus `MCP_EXP_TASK_NOTE=blocking`. Three instances: 3930 stock text, 3931 `blocking`, 3932 `true` (round 4's note).
- Clients: fast-agent v0.10.83 at `0dd10d9c0` (upstream moved the tag there from `501e7bc2`, two UI commits later) in `/var/tmp/task-streams/fa-cg-stock`, and the same plus the `nested_tasks` commit, olaservo/fast-agent `exp/cg-handle` at `529e72fa4`, in `fa-cg-handle`. Each has its own venv from `uv sync --frozen`.
- Models: DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each, and Claude Haiku 5.5 (`claude-haiku-5-5`) and GPT-6 Luna (`responses.gpt-6-luna`) on their own APIs, added on 2026-12-15 after the second pilot. All at fast-agent's default reasoning settings.

## Files

- `run_cg.py` runs one trial. `run.sh` picks the arm's venv and the model. `cg.sh` starts the three servers and runs a batch file.
- `judge_cg.py` judges every run after the batch and writes `rerun.txt`. It uses `judge_r4.py` unchanged for watch runs and adds the cross-run rules and the report outcomes (see its docstring).
- `make_batch.py` writes `batch.txt` (360 runs), `pilot.txt`, `pilot2.txt` and `pilot3.txt` (16, 14 and 8 runs, not counted), `check.txt` and `probe.txt`.
- `labels_cg.py` labels how each run's code started, watched, found and cancelled its job. `aggregate_cg.py` counts the card's comparisons. Run both after the judge.
- `provenance.py` records the exact source of everything a batch runs with, since nothing runs in a container: both client builds (commit, clean tree, installed package versions, that `fast_agent` imports from the build, `uv.lock` and the sandbox binary's hash), the server build, the runner files as copied, the remote branch heads, what the job's unpinned parts resolve to (the `uv` image digest, the newest CPU `torch` for Python 3.12, the dataset's hash) and the router's providers. `cg.sh` runs it before each batch and stops if it finds a problem. `provenance-probe.json` is its record from the probe.
- `job.py`, `job_real.py`, `job_r3.py`, `wake_r4.py`, `cleanup_r4.py`, `labels_r4.py` and `labels_r3.py` are copied from round 5 unchanged.

## Running

From Git Bash on Windows with WSL: `PROVIDER_ENV=<path to a .env file> bash launch.sh <batch file> 3`. It reads the HF token from its file and the Anthropic and OpenAI keys from that `.env` file and passes them into WSL by name. Runs land in `/var/tmp/task-streams/exp/coroutines-with-guidance/runs`. All runs of a batch go on this one machine, since the judge compares times across runs.

`check.txt` makes no model call and starts no job. It checks that each arm lists only its own `hf_jobs` text, on the right build. Passed on 2026-12-15.

`probe.txt` makes no model call and starts one job. The passthrough model runs a fixed program in `exec_sandbox` that does what `GUIDE_COROUTINE` says: `create_task`, find the job by name with `ps`, read its log, cancel with `tasks` after the second rise, and `await t` in `try`. On 2026-12-15 it cancelled 17.3 s after the second rise, `await t` raised `RuntimeError ... was cancelled`, the cancel was recorded in `times.tasks_cancel`, and the judge scored it on_time.

The job's `torch` version, the `uv` image and the dataset are not pinned. The job script is part of the user's request, so pinning them would change what the model sees. `provenance.py` records what they resolve to on the day.

To add workers to a running batch: `bash launch.sh <batch file> <N> more_workers.sh`. They use the same servers and take runs from the end of the batch. Each run is claimed in `claims/` before it starts, and the first batch's last runs wait for the added workers before `cg.sh` stops the servers. Used on 2026-12-15, about 2 hours into the main batch, to go from three runs at a time to six.

After a batch: `python judge_cg.py runs runs-replaced`. For each line of `rerun.txt`, remove `claims/<label>`, move `runs/<label>` to `runs-replaced/<label>-try<N>`, then run `rerun.txt` as a batch and judge again.

# Plain coroutines with guidance: runner

Card: [`docs/experiments/2026-12-14-coroutines-with-guidance.md`](../../docs/experiments/2026-12-14-coroutines-with-guidance.md). Four arms, three tasks (growing and steady watch runs, report runs), three models. Adapted from [round 5's runner](../2026-12-07-task-event-streams-round-5/).

## Builds

- Server: olaservo/hf-mcp-server `exp/coroutines-guidance` at `b55c4a0`, which is `b85a6c7` (rounds 4 and 5) plus `MCP_EXP_TASK_NOTE=blocking`. Three instances: 3930 stock text, 3931 `blocking`, 3932 `true` (round 4's note).
- Clients: fast-agent v0.10.83 at `0dd10d9c0` (upstream moved the tag there from `501e7bc2`, two UI commits later) in `/var/tmp/task-streams/fa-cg-stock`, and the same plus the `nested_tasks` commit, olaservo/fast-agent `exp/cg-handle` at `529e72fa4`, in `fa-cg-handle`. Each has its own venv from `uv sync --frozen`.
- Models: DeepSeek V4.1 Flash 1017, Qwen4 35B-A3B and GLM-5.3 Flash, all on deepinfra, which offers prompt caching for each.

## Files

- `run_cg.py` runs one trial. `run.sh` picks the arm's venv and the model. `cg.sh` starts the three servers and runs a batch file.
- `judge_cg.py` judges every run after the batch and writes `rerun.txt`. It uses `judge_r4.py` unchanged for watch runs and adds the cross-run rules and the report outcomes (see its docstring).
- `make_batch.py` writes `batch.txt` (216 runs), `pilot.txt` (16 runs, not counted) and `check.txt`.
- `job.py`, `job_real.py`, `job_r3.py`, `wake_r4.py`, `cleanup_r4.py`, `labels_r4.py` and `labels_r3.py` are copied from round 5 unchanged.
- Not written yet: the script that counts the comparisons under the card's Analysis, and labels for how code started, found and cancelled its job.

## Running

From Git Bash on LEGION7: `HF_TOKEN="$(cat ~/.cache/huggingface/token)" WSLENV=HF_TOKEN MSYS_NO_PATHCONV=1 wsl -e bash "<this folder, as a /mnt path>/cg.sh" <batch file> 3`. Runs land in `/var/tmp/task-streams/exp/coroutines-with-guidance/runs`. All runs of a batch go on this one machine, since the judge compares times across runs.

`check.txt` makes no model call and starts no job. It checks that each arm lists only its own `hf_jobs` text, on the right build. Passed on 2026-12-15.

After a batch: `python judge_cg.py runs runs-replaced`. For each line of `rerun.txt`, move `runs/<label>` to `runs-replaced/<label>-try<N>`, then run `rerun.txt` as a batch and judge again.

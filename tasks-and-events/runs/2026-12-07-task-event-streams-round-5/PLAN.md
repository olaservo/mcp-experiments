# Round 5, detach slice: plan

Ola chose on 2026-12-07 to run this comparison first, as its own slice of the round 5 plan (a note outside this repo). The other round 5 comparisons (stream following for direct calls, and stream following with detach) are not in this slice and would run later as a second batch. Written by Claude Code.

## Question

Does `ptc.nested_tasks: detach` on its own give more on-time cancels in code mode than stock fast-agent v0.10.80, which blocks a call from code until the task ends? In rounds 3 and 4 every detach run also had the client following the task's event stream. Here neither arm does.

## Arms

| Arm | Client build | Config |
|---|---|---|
| ptc_stock | fast-agent v0.10.80 (`77e9b629f`), unchanged | `ptc.enabled: true`, `task_foreground_timeout_seconds: 30` |
| ptc_detach | v0.10.80 with `edd03567f` cherry-picked (`4913f0e75`, branch `exp/r5-detach`) | as ptc_stock, plus `ptc.nested_tasks: detach` |

- `edd03567f` only adds `ptc.nested_tasks` and the per-request tasks declaration. It does not depend on the stream commit `39984b3e4`, which is in neither build. Neither build has `task_event_streams`, so no arm subscribes to the task's `eventStream` for the model.
- Stock v0.10.80 ignores unknown config keys (`extra="ignore"`). The stock config leaves `nested_tasks` out anyway.
- The runner wraps every turn in `use_interactive_task_detach`, which the interactive prompt does in stock fast-agent. Stock code mode still blocks, since stock always runs calls from code in `wait_until_terminal` mode.
- Each arm runs in its own venv (`/var/tmp/task-streams/fa-r5-stock`, `fa-r5-detach`, both `uv sync`). The runner checks it was started from its arm's venv.

## Comparison (confirmatory)

| # | Comparison | Outcome | Prediction | If it holds | If not |
|---|---|---|---|---|---|
| C1 | ptc_detach against ptc_stock, growing runs | `on_time` | Higher by 30 points or more. Round 3: blocking 1 of 24 on time (with the stream followed, which a blocked call cannot use), round 3 opt-out (code mode, no tasks, the model polls logs) 14 of 20 | Propose `nested_tasks: detach` to fast-agent with this number | Read the traces for what detached code does without events, before proposing |

- Estimate: the equal-weight mean of the per-model differences, with a 95% MOVER interval from per-model Wilson intervals, as round 4. Per-model Newcombe intervals and a pooled Fisher p alongside.
- Verdict: "gain of 30 points or more" when the lower limit is above 0 and the estimate is +0.30 or more. "Clear gain, under 30 points" when the lower limit is above 0 and the estimate is under +0.30. "No clear gain" otherwise.

## Outcomes and judge

- `on_time`, the other outcomes and the cross-run cancel rule are round 4's, with `judge_r4.py` unchanged from the round 4 freeze (`fdde831`).
- Labels from `labels_r4.py`, unchanged: `detach_passed`, `task1_as_job_id`, `shape_error`, `reply_names_cancel`, `foreign_cancel`, `cancelled_by_other`, `help_calls`, `provider_retries`.
- Exploratory, not part of C1: what detached code does next (polls `hf_jobs logs`, `ps`, `tasks` calls, ends its turn), and how many wake turns.
- Guardrails: steady runs, no more than 1 false cancel per arm. More than 1 run error in a model and arm cell is flagged, with the cell's counts with and without it.

## Setup

- Scenario, task prompt, instruction, follow-up, job script, schedules, deadline (35 min), 40 iterations: as round 4.
- Server: olaservo/hf-mcp-server `exp/task-event-streams` at `b85a6c7`, one instance on port 3930 with `MCP_EXP_TASK_NOTE` off (stock `hf_jobs` text) and `MCP_TASK_EVENT_STREAM=metrics`, as round 4's port 3930. The task carries `eventStream`; no client follows it.
- Models: `deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra` and `Qwen/Qwen4-35B-A3B:primeintellect`, as round 4. v0.10.80 adds a Qwen4-35B-A3B profile that sends top-level `reasoning_effort: "high"`, which round 4's client did not. Both arms here share it. The runner's `request_settings` does not show it, since the profile applies it when the request is built. Upstream's `test_llm_huggingface_qwen4.py`, which uses our model string, passes in both builds.
- Runs per model: ptc_stock 10 growing and 1 steady, ptc_detach 12 growing and 1 steady. 48 runs in `batch.txt`, shuffled with seed 20261208, three at a time on one HF account, as round 4.
- Pilot (not counted, labels start `pilot-`): `pilot.txt`, one growing run each of DeepSeek ptc_stock, DeepSeek ptc_detach and Qwen ptc_detach. It checks that each build starts with its config, the tool list, and that ptc_detach returns a detached result after 30 s.
- Exclusions, the one rerun after a provider error before any job started, leftover-job cleanup and the stop rule: as round 4.


## Pilot (2026-12-07, before the freeze)

Three runs, in `runs-pilot/`, not counted. Each build started with its config and listed only `exec_sandbox`, with the stock `hf_jobs` text. In both ptc_detach runs the `hf_jobs uv` call from code returned after 31 s with the task detached and the background watcher polling `tasks/get`. In ptc_stock the same call returned after 447 s, when the job had ended. Outcomes: DeepSeek ptc_detach on time (18.7 s after the second rise), DeepSeek ptc_stock never cancelled, Qwen ptc_detach never cancelled (it polled `hf_jobs logs` from code and missed the window). Fix before the freeze: `labels_r4.py` imports `labels_r3.py`, which was not copied; it is now.

## Deviations (written after the batch)

- During the batch, about 09:00 to 09:10, fast-agent's full unit test suite ran in WSL with `-n auto` for about 6 minutes, for the PR branch. The runs' timing depends mostly on model calls and HF Jobs, but the client shared the CPU in that window.
- `qwen-ptc_detach-growing-3` was cut at the 35-minute deadline in its first turn. It is judged as round 4's rules say (`never_cancelled`).

# Naming the citation in a block message: runner

Card: [`docs/experiments/2026-12-22-block-message-names.md`](../../docs/experiments/2026-12-22-block-message-names.md).

- `plan.md`: the plan and scoring rule, written before the first run.
- `run.sh`: the 32 runs. Paths and the key were replaced with environment variables after the runs.
- `results.json`: one row per run with its final answer and score. `blind_number` is the order in which the answers were scored with the arm hidden.
- `score.mjs`: prints the card's counts.

goose's raw terminal output is not in the repo.

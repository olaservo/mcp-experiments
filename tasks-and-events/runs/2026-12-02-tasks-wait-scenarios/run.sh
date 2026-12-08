#!/bin/bash
# Run one scenario with the given client worktree on PYTHONPATH.
# usage: run.sh SCENARIO CLIENT MODEL_KEY LABEL
set -u
D="$(cd "$(dirname "$0")" && pwd)"
FA="${FAST_AGENT_DIR:?set FAST_AGENT_DIR to the fast-agent checkout whose venv is used}"
WT="${SCENARIO_WORKTREES:?set SCENARIO_WORKTREES to the folder holding base, narrow and general}"
declare -A MODELS=(
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra"
  [glm]="hf.zai-org/GLM-5.3-Flash:fireworks-ai"
)
LABEL="${4%$'\r'}"
cd "$D"; mkdir -p logs
PYTHONUTF8=1 PYTHONPATH="$WT/$2/src" uv run --project "$FA" python run_scenario.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1

#!/bin/bash
# One run with the client worktree that matches the arm on PYTHONPATH.
# usage: run_wt.sh ARM MODEL_KEY LABEL
set -u
D="$(cd "$(dirname "$0")" && pwd)"
FA="${FAST_AGENT_DIR:?set FAST_AGENT_DIR to the fast-agent checkout whose venv is used}"
WT="${CLIENT_WORKTREES:?set CLIENT_WORKTREES to the folder holding the arms (2fecbba06) and narrow (b2c3b9854) worktrees}"
declare -A MODELS=(
  [minimax]="hf.MiniMaxAI/MiniMax-M3.1-Flash:together"
  [qwen]="hf.Qwen/Qwen4-35B-A3B:morph"
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra"
)
LABEL="${3%$'\r'}"
case "$1" in task_events_v2) TREE=narrow ;; poll|status_events|task|task_events) TREE=arms ;; *) echo "no worktree for $1"; exit 2 ;; esac
cd "$D"; mkdir -p logs
JOB="${JOB:-}" PYTHONUTF8=1 PYTHONPATH="$WT/$TREE/src" uv run --project "$FA" python run_arm.py "$1" "${MODELS[$2]}" "$LABEL" > "logs/$LABEL.log" 2>&1

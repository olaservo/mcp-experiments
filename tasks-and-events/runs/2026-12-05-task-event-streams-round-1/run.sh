#!/bin/bash
# One run on the streams client worktree. usage: run.sh ARM TASK MODEL_KEY LABEL
set -u
D="$(cd "$(dirname "$0")" && pwd)"
FA="${FAST_AGENT_DIR:?set FAST_AGENT_DIR to the fast-agent checkout whose venv is used}"
WT="${CLIENT_WORKTREE:?set CLIENT_WORKTREE to the exp/task-event-streams worktree}"
declare -A MODELS=(
  [minimax]="hf.MiniMaxAI/MiniMax-M3.1-Flash:together"
  [qwen]="hf.Qwen/Qwen4-35B-A3B:morph"
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra"
)
LABEL="${4%$'\r'}"
cd "$D"; mkdir -p logs
PYTHONUTF8=1 PYTHONPATH="$WT/src" uv run --project "$FA" python run_stream.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1

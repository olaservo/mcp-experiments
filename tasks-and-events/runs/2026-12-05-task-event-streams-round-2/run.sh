#!/bin/bash
# One round-2 run in WSL. usage: run.sh ARM SCHEDULE MODEL_KEY LABEL (HF_TOKEN comes in through WSLENV)
set -u
cd /var/tmp/task-streams/exp/round2
declare -A MODELS=(
  [qwen]="hf.Qwen/Qwen4-35B-A3B:morph"
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra"
)
LABEL="${4%$'\r'}"
: "${HF_TOKEN:?HF_TOKEN not passed in}"
mkdir -p logs
PYTHONUTF8=1 /var/tmp/task-streams/fa/.venv/bin/python run_r2.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1

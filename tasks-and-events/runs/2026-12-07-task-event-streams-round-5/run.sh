#!/bin/bash
# One round-5 run in WSL, with one rerun after a provider error before any job started, then a leftover-job check.
# usage: run.sh ARM SCHEDULE MODEL_KEY LABEL (HF_TOKEN comes in through WSLENV)
set -u
cd /var/tmp/task-streams/exp/round5
declare -A MODELS=(
  [qwen]="hf.Qwen/Qwen4-35B-A3B:primeintellect"
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:deepinfra"
)
declare -A BUILDS=(
  [ptc_stock]=/var/tmp/task-streams/fa-r5-stock
  [ptc_detach]=/var/tmp/task-streams/fa-r5-detach
)
LABEL="${4%$'\r'}"
: "${HF_TOKEN:?HF_TOKEN not passed in}"
PY="${BUILDS[$1]}/.venv/bin/python"
mkdir -p logs runs-failed
PYTHONUTF8=1 $PY run_r5.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
$PY cleanup_r4.py "$LABEL" >> "logs/$LABEL.log" 2>&1
if [ -f "runs/$LABEL/summary.json" ] && grep -q '"rerun_eligible": true' "runs/$LABEL/summary.json"; then
  mv "runs/$LABEL" "runs-failed/$LABEL-try1"; mv "logs/$LABEL.log" "runs-failed/$LABEL-try1.log"
  PYTHONUTF8=1 $PY run_r5.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
  $PY cleanup_r4.py "$LABEL" >> "logs/$LABEL.log" 2>&1
fi

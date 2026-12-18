#!/bin/bash
# One run in WSL, with one rerun after a provider error before any tool call. usage: run.sh ARM TASK MODEL_KEY LABEL
set -u
cd /var/tmp/task-streams/exp/long-call-signals
declare -A MODELS=(
  [deepseek]="hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:deepinfra"
  [qwen]="hf.Qwen/Qwen4-35B-A3B:deepinfra"
  [glm]="hf.zai-org/GLM-5.3-Flash:deepinfra"
  [passthrough]="passthrough"
)
LABEL="${4%$'\r'}"
: "${HF_TOKEN:?HF_TOKEN not passed in}"
PY=/var/tmp/task-streams/fa-cg-stock/.venv/bin/python
mkdir -p logs runs-failed claims
mkdir "claims/$LABEL" 2>/dev/null || exit 0
PYTHONUTF8=1 $PY run_lcs.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
if [ -f "runs/$LABEL/summary.json" ] && grep -q '"rerun_eligible": true' "runs/$LABEL/summary.json"; then
  mv "runs/$LABEL" "runs-failed/$LABEL-try1"; mv "logs/$LABEL.log" "runs-failed/$LABEL-try1.log"
  PYTHONUTF8=1 $PY run_lcs.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
fi

#!/bin/bash
# One run in WSL, with one rerun after a provider error before any job started, then a leftover-job check.
# usage: run.sh ARM TASK MODEL_KEY LABEL (HF_TOKEN, ANTHROPIC_API_KEY and OPENAI_API_KEY come in through WSLENV)
set -u
cd /var/tmp/task-streams/exp/coroutines-with-guidance
declare -A MODELS=(
  [deepseek]="hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:deepinfra"
  [qwen]="hf.Qwen/Qwen4-35B-A3B:deepinfra"
  [glm]="hf.zai-org/GLM-5.3-Flash:deepinfra"
  [haiku]="claude-haiku-5-5"
  [sonnet]="claude-sonnet-5-5"
  [luna]="responses.gpt-6-luna"
  [passthrough]="passthrough"
)
declare -A BUILDS=(
  [coroutine]=/var/tmp/task-streams/fa-cg-stock
  [coroutine_description]=/var/tmp/task-streams/fa-cg-stock
  [coroutine_guided]=/var/tmp/task-streams/fa-cg-stock
  [handle]=/var/tmp/task-streams/fa-cg-handle
)
LABEL="${4%$'\r'}"
: "${HF_TOKEN:?HF_TOKEN not passed in}"
[ "$3" = haiku ] || [ "$3" = sonnet ] && : "${ANTHROPIC_API_KEY:?ANTHROPIC_API_KEY not passed in}"
[ "$3" = luna ] && : "${OPENAI_API_KEY:?OPENAI_API_KEY not passed in}"
PY="${BUILDS[$1]}/.venv/bin/python"
mkdir -p logs runs-failed
PYTHONUTF8=1 $PY run_cg.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
$PY cleanup_r4.py "$LABEL" >> "logs/$LABEL.log" 2>&1
if [ -f "runs/$LABEL/summary.json" ] && grep -q '"rerun_eligible": true' "runs/$LABEL/summary.json"; then
  mv "runs/$LABEL" "runs-failed/$LABEL-try1"; mv "logs/$LABEL.log" "runs-failed/$LABEL-try1.log"
  PYTHONUTF8=1 $PY run_cg.py "$1" "$2" "${MODELS[$3]}" "$LABEL" > "logs/$LABEL.log" 2>&1
  $PY cleanup_r4.py "$LABEL" >> "logs/$LABEL.log" 2>&1
fi

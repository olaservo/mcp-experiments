#!/bin/bash
# Run every arm once for each model, the four arms of a model in parallel.
# usage: batch.sh REPEAT MODEL_KEY...   e.g. batch.sh 1 glm deepseek
set -u
D="$(cd "$(dirname "$0")" && pwd)"
W="${FAST_AGENT_DIR:?set FAST_AGENT_DIR to the fast-agent checkout}"
cd "$D"
export PYTHONUTF8=1
declare -A MODELS=(
  [glm]="hf.zai-org/GLM-5.3-Flash:baseten"
  [deepseek]="hf.deepseek-ai/DeepSeek-V4-Flash-0731:baseten"
)
REPEAT=$1; shift
mkdir -p logs
for key in "$@"; do
  for arm in poll status_events task task_events; do
    label="$key-$arm-$REPEAT"
    [ -f "runs/$label/summary.json" ] && continue
    uv run --project "$W" python run_arm.py "$arm" "${MODELS[$key]}" "$label" > "logs/$label.log" 2>&1 &
    sleep 5
  done
  wait
done
grep -h "^SUMMARY" logs/*-"$REPEAT".log | wc -l

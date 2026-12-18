#!/bin/bash
# Runs pilot tasks through Harbor in Hugging Face sandboxes. Needs the Harbor checkout named in the card.
# usage: scripts/run.sh <job name> <model spec> <attempts> <task dir name>... [-- extra harbor flags]
# The model spec is fast-agent's, such as hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:relace. `?ptc=off` is added here.
set -u
export PATH="$HOME/.local/bin:$PATH"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
HARBOR="${HARBOR_DIR:-/var/tmp/harbor-test/harbor}"
WORK="${PILOT_WORK:-/var/tmp/harbor-test/pilot}"
NAME="$1"; SPEC="$2"; ATTEMPTS="$3"; shift 3
TASKS=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do TASKS+=("$1"); shift; done; [ $# -gt 0 ] && shift
export HF_TOKEN="${HF_TOKEN:-$(cat "${HF_TOKEN_FILE:-$HOME/.cache/huggingface/token}")}"
rm -rf "$WORK/tasks-$NAME" && mkdir -p "$WORK/tasks-$NAME" "$WORK/jobs"
for t in "${TASKS[@]}"; do cp -r "$HERE/tasks/$t" "$WORK/tasks-$NAME/"; chmod +x "$WORK/tasks-$NAME/$t/tests/test.sh"; done
cd "$HARBOR"
# Harbor's --model wants provider/name. The fast-agent spec, with PTC off, goes through the adapter's option.
MODEL="huggingface/${SPEC#hf.}"
uv run --no-sync harbor run --path "$WORK/tasks-$NAME" --agent fast-agent --model "$MODEL" \
  --ak "fast_agent_model=${SPEC}?ptc=off" --env hf-sandbox --jobs-dir "$WORK/jobs" --job-name "$NAME" \
  --n-attempts "$ATTEMPTS" --yes --quiet "$@" 2>&1 | sed "s/$HF_TOKEN/hf_REDACTED/g"

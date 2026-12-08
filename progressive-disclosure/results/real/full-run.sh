#!/bin/bash
# Full Cloudflare run: 3 arms x 2 models x 26 tasks x 3 samples, serial. Keys come from the environment.
cd ~/Documents/GitHub/mcp-experiments/progressive-disclosure || exit 1
export PYTHONUTF8=1
DS="hf.deepseek-ai/DeepSeek-V4.1-Flash-1017:pearl-research"
for m in haiku deepseek; do
  for arm in direct-groups ptc-groups ptc-search; do
    echo "=== $m $arm $(date -u +%FT%TZ)"
    if [ "$m" = haiku ]; then model=(); else model=(--model "$DS"); fi
    ~/.local/bin/uv run --project ../fast-agent-groups python scripts/real_fast_agent.py --arm "$arm" "${model[@]}" --samples 3 --label "full-$m-$arm" --cap 9
  done
done
echo "=== done $(date -u +%FT%TZ)"

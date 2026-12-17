#!/bin/bash
# From Git Bash on LEGION7: bash launch.sh BATCH_FILE PARALLEL [SCRIPT]   SCRIPT is cg.sh (default) or more_workers.sh
# Reads the HF token and the Anthropic and OpenAI keys from their files and passes them into WSL by name only.
set -eu
ENV_FILE=/c/Users/johnn/OneDrive/Documents/GitHub/_research/research-hub/mcp/tool-schemas/companion-space/.env
key() { grep "^$1=" "$ENV_FILE" | head -1 | cut -d= -f2- | tr -d '\r"'"'"; }
HF_TOKEN="$(cat ~/.cache/huggingface/token)"
ANTHROPIC_API_KEY="$(key ANTHROPIC_API_KEY)"
OPENAI_API_KEY="$(key OPENAI_API_KEY)"
export HF_TOKEN ANTHROPIC_API_KEY OPENAI_API_KEY
export WSLENV=HF_TOKEN:ANTHROPIC_API_KEY:OPENAI_API_KEY:TRACE_FORBIDDEN:EXP_DIR MSYS_NO_PATHCONV=1
exec wsl -e bash "/mnt/c/Users/johnn/OneDrive/Documents/GitHub/mcp-experiments/tasks-and-events/runs/2026-12-14-coroutines-with-guidance/${3:-cg.sh}" "$1" "$2"

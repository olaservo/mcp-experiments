#!/bin/bash
# From Git Bash on Windows with WSL: PROVIDER_ENV=<.env file> bash launch.sh BATCH_FILE PARALLEL [SCRIPT]   SCRIPT is cg.sh (default) or more_workers.sh
# Reads the HF token and the Anthropic and OpenAI keys from their files and passes them into WSL by name only.
set -eu
ENV_FILE="${PROVIDER_ENV:?set PROVIDER_ENV to the .env file with ANTHROPIC_API_KEY and OPENAI_API_KEY}"
key() { grep "^$1=" "$ENV_FILE" | head -1 | cut -d= -f2- | tr -d '\r"'"'"; }
HF_TOKEN="$(cat ~/.cache/huggingface/token)"
ANTHROPIC_API_KEY="$(key ANTHROPIC_API_KEY)"
OPENAI_API_KEY="$(key OPENAI_API_KEY)"
export HF_TOKEN ANTHROPIC_API_KEY OPENAI_API_KEY
export WSLENV=HF_TOKEN:ANTHROPIC_API_KEY:OPENAI_API_KEY:TRACE_FORBIDDEN:EXP_DIR MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")" && pwd -W)"
exec wsl -e bash -c 'exec bash "$(wslpath -u "$0")/$3" "$1" "$2"' "$HERE" "$1" "$2" "${3:-cg.sh}"

#!/bin/bash
# From Git Bash on LEGION7: bash launch.sh BATCH_FILE PARALLEL. Passes the HF token into WSL by name only.
set -eu
HF_TOKEN="$(cat ~/.cache/huggingface/token)"
export HF_TOKEN WSLENV=HF_TOKEN MSYS_NO_PATHCONV=1
exec wsl -e bash "/mnt/c/Users/johnn/OneDrive/Documents/GitHub/mcp-experiments/tasks-and-events/runs/2026-12-14-long-call-signals/lcs.sh" "$1" "$2"

#!/bin/bash
# From Git Bash on Windows with WSL: bash launch.sh BATCH_FILE PARALLEL. Passes the HF token into WSL by name only.
set -eu
HF_TOKEN="$(cat ~/.cache/huggingface/token)"
export HF_TOKEN WSLENV=HF_TOKEN MSYS_NO_PATHCONV=1
HERE="$(cd "$(dirname "$0")" && pwd -W)"
exec wsl -e bash -c 'exec bash "$(wslpath -u "$0")/lcs.sh" "$1" "$2"' "$HERE" "$1" "$2"

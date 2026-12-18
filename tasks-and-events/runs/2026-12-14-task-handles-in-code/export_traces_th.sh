#!/bin/bash
# From Git Bash: bash launch.sh <OUT_DIR as a /mnt path> - export_traces_th.sh   (launch.sh passes the keys in)
# Set TRACE_FORBIDDEN to the local user, machine and account names to check for, comma-separated.
PYTHONUTF8=1 /var/tmp/task-streams/fa-cg-handle/.venv/bin/python "$(dirname "$0")/export_traces_th.py" "$1"

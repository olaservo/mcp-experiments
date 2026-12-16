#!/bin/bash
# From Git Bash: bash launch.sh <OUT_DIR as a /mnt path> - export_traces_cg.sh   (launch.sh passes the keys in)
TRACE_FORBIDDEN="johnny,johnn,olahungerford,legion7,dandelion" PYTHONUTF8=1 \
  /var/tmp/task-streams/fa-cg-stock/.venv/bin/python "$(dirname "$0")/export_traces_cg.py" "$1"

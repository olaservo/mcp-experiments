#!/bin/bash
# Copy the scripts into WSL, record provenance, run a batch file. usage: lcs.sh BATCH_FILE PARALLEL
set -eu
E=/var/tmp/task-streams/exp/long-call-signals
SRC="$(cd "$(dirname "$0")" && pwd)"
mkdir -p $E
cp "$SRC"/{tasks_lcs.py,server_lcs.py,run_lcs.py,score_lcs.py,run.sh,"$1"} $E/
chmod +x $E/run.sh
cd $E
{ echo "client $(git -C /var/tmp/task-streams/fa-cg-stock rev-parse HEAD)"; echo "scripts $(git -C "$SRC" rev-parse HEAD) $(git -C "$SRC" status --porcelain -- . | wc -l) changed"; date -u; } > provenance-$(basename "$1" .txt).txt
xargs -P "$2" -L 1 ./run.sh < "$(basename "$1")"
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

#!/bin/bash
# grid.sh <fast-agent worktree> <out folder> [samples] [parallel]   Needs HF_TOKEN in the environment.
# Runs every version x task x sample that has no result yet, in an order shuffled with a fixed seed.
cd "$(dirname "$0")" || exit 1
FA=$1; OUT=$2; N=${3:-3}; P=${4:-6}; mkdir -p "$OUT"
for s in $(seq 1 "$N"); do for t in t1 t2 t3 t4 t5 t6; do for v in params less read_result closed; do
  [ -f "$OUT/$v-$t-$s.json" ] || echo "$v $t $s"
done; done; done | shuf --random-source=<(yes 1219) |
  xargs -r -P "$P" -L 1 bash -c 'timeout 480 "$0/.venv/bin/python" run_one.py "$2" "$3" "$4" "$1" > "$1/$2-$3-$4.log" 2>&1 || echo "failed: $2 $3 $4"' "$FA" "$OUT"

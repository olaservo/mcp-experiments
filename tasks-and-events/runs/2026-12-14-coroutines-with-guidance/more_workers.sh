#!/bin/bash
# Add workers to a batch that cg.sh is already running, on the same servers. usage: more_workers.sh BATCH_FILE PARALLEL
# Claims the runs already started, installs the claiming run.sh, then works through the batch from the end.
set -u
E=/var/tmp/task-streams/exp/coroutines-with-guidance
SRC="$(cd "$(dirname "$0")" && pwd)"
cd $E
mkdir -p claims
for f in logs/*.log; do l=$(basename "$f" .log); mkdir -p "claims/$l"; done
cp "$SRC/run.sh" run.sh.new && chmod +x run.sh.new && mv run.sh.new run.sh
echo "$1" > more_workers.batch
tac "$1" > "more-$1"
MORE_WORKER=1 xargs -P "$2" -L 1 ./run.sh < "more-$1" &
echo $! > more_workers.pid
wait
rm -f more_workers.pid more_workers.batch
echo "more workers on $1 done"

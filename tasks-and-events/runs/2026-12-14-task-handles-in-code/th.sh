# Start the stock-text server in WSL, run a batch file, stop the server. usage: th.sh BATCH_FILE PARALLEL
# Port 3930: stock hf_jobs text, the server both arms use.
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"
W=/var/tmp/task-streams
E=$W/exp/task-handles-in-code
SRC="$(cd "$(dirname "$0")" && pwd)"  # this folder
mkdir -p $E $W/schedules $W/logs
cp "$SRC"/{job.py,job_real.py,job_r3.py,run_th.py,wake_r4.py,judge_r4.py,judge_th.py,labels_th.py,score_th.py,cleanup_r4.py,provenance.py,run.sh,"$1"} $E/
chmod +x $E/run.sh
RUNNER_DIR="$SRC" $W/fa-cg-handle/.venv/bin/python $E/provenance.py $E/provenance-$(basename "$1" .txt).json || { echo "provenance failed, not starting"; exit 1; }
SECRET="$(cat $W/.task-secret)"
cd $W/hf-server-cg/packages/app
COMMON="TRANSPORT=streamableHttpJson MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_EVENT_STREAM=metrics MCP_EXP_SCHEDULE_DIR=$W/schedules"
env $COMMON MCP_TASK_SECRET="$SECRET" WEB_APP_PORT=3930 node dist/server/streamableHttp.js >> $W/logs/th-stock.log 2>&1 &
S1=$!
for i in $(seq 30); do curl -s -o /dev/null localhost:3930/ && break; sleep 1; done
echo "server up: $(git -C $W/hf-server-cg rev-parse --short HEAD), clients: undeclared $(git -C $W/fa-cg-handle rev-parse --short HEAD), typed $(git -C $W/fa-th-typed rev-parse --short HEAD)"
cd $E
xargs -P "$2" -L 1 ./run.sh < "$1"
kill $S1
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

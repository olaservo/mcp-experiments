# Start the round-2 server in WSL, run a batch file, stop the server. usage: r2.sh BATCH_FILE PARALLEL
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"
W=/var/tmp/task-streams
SRC="$(cd "$(dirname "$0")" && pwd)"  # this folder
mkdir -p $W/exp/round2 $W/schedules
cp "$SRC"/{job.py,job_real.py,wake.py} $W/exp/
cp "$SRC"/{run_r2.py,job_r2.py,run.sh,"$1"} $W/exp/round2/
chmod +x $W/exp/round2/run.sh
SECRET="$(cat $W/.task-secret)"
cd $W/hf-server/packages/app
TRANSPORT=streamableHttpJson WEB_APP_PORT=3930 MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_SECRET="$SECRET" MCP_TASK_EVENT_STREAM=metrics MCP_EXP_SCHEDULE_DIR=$W/schedules node dist/server/streamableHttp.js >> $W/logs/W1-r2.log 2>&1 &
S=$!
for i in $(seq 30); do curl -s -o /dev/null localhost:3930/ && break; sleep 1; done
echo "server up"
cd $W/exp/round2
xargs -P "$2" -L 1 ./run.sh < "$1"
kill $S
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

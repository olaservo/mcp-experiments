# Start both round-4 servers in WSL, run a batch file, stop the servers. usage: r4.sh BATCH_FILE PARALLEL
# Port 3930: stock hf_jobs text. Port 3931: the task note (MCP_EXP_TASK_NOTE=true). Otherwise identical.
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"
W=/var/tmp/task-streams
SRC="$(cd "$(dirname "$0")" && pwd)"  # this folder
mkdir -p $W/exp/round4 $W/schedules $W/logs
cp "$SRC"/{job.py,job_real.py,run_r4.py,wake_r4.py,judge_r4.py,job_r3.py,cleanup_r4.py,run.sh,"$1"} $W/exp/round4/
chmod +x $W/exp/round4/run.sh
SECRET="$(cat $W/.task-secret)"
cd $W/hf-server/packages/app
COMMON="TRANSPORT=streamableHttpJson MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_EVENT_STREAM=metrics MCP_EXP_SCHEDULE_DIR=$W/schedules"
env $COMMON MCP_TASK_SECRET="$SECRET" WEB_APP_PORT=3930 node dist/server/streamableHttp.js >> $W/logs/r4-stock.log 2>&1 &
S1=$!
env $COMMON MCP_TASK_SECRET="$SECRET" WEB_APP_PORT=3931 MCP_EXP_TASK_NOTE=true node dist/server/streamableHttp.js >> $W/logs/r4-note.log 2>&1 &
S2=$!
for p in 3930 3931; do for i in $(seq 30); do curl -s -o /dev/null localhost:$p/ && break; sleep 1; done; done
echo "servers up: $(git -C $W/hf-server rev-parse --short HEAD), WSL clock minus HF Date header: $(python3 -c "
import email.utils,time,urllib.request
r=urllib.request.urlopen(urllib.request.Request('https://huggingface.co/api/models?limit=1',method='HEAD'),timeout=10)
print(round(time.time()-email.utils.parsedate_to_datetime(r.headers['Date']).timestamp(),1))")s"
cd $W/exp/round4
xargs -P "$2" -L 1 ./run.sh < "$1"
kill $S1 $S2
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

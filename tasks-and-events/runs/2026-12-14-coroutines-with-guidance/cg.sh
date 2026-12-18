# Start the three servers in WSL, run a batch file, stop the servers. usage: cg.sh BATCH_FILE PARALLEL
# Port 3930: stock hf_jobs text. 3931: MCP_EXP_TASK_NOTE=blocking. 3932: MCP_EXP_TASK_NOTE=true (round 4's note).
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"
W=/var/tmp/task-streams
E=$W/exp/coroutines-with-guidance
SRC="$(cd "$(dirname "$0")" && pwd)"  # this folder
mkdir -p $E $W/schedules $W/logs
cp "$SRC"/{job.py,job_real.py,job_r3.py,run_cg.py,wake_r4.py,judge_r4.py,judge_cg.py,labels_cg.py,aggregate_cg.py,cleanup_r4.py,provenance.py,run.sh,"$1"} $E/
chmod +x $E/run.sh
RUNNER_DIR="$SRC" $W/fa-cg-stock/.venv/bin/python $E/provenance.py $E/provenance-$(basename "$1" .txt).json || { echo "provenance failed, not starting"; exit 1; }
SECRET="$(cat $W/.task-secret)"
cd $W/hf-server-cg/packages/app
COMMON="TRANSPORT=streamableHttpJson MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_EVENT_STREAM=metrics MCP_EXP_SCHEDULE_DIR=$W/schedules"
env $COMMON MCP_TASK_SECRET="$SECRET" WEB_APP_PORT=3930 node dist/server/streamableHttp.js >> $W/logs/cg-stock.log 2>&1 &
S1=$!
env $COMMON MCP_TASK_SECRET="$SECRET" MCP_EXP_TASK_NOTE=blocking WEB_APP_PORT=3931 node dist/server/streamableHttp.js >> $W/logs/cg-blocking.log 2>&1 &
S2=$!
env $COMMON MCP_TASK_SECRET="$SECRET" MCP_EXP_TASK_NOTE=true WEB_APP_PORT=3932 node dist/server/streamableHttp.js >> $W/logs/cg-note.log 2>&1 &
S3=$!
for p in 3930 3931 3932; do for i in $(seq 30); do curl -s -o /dev/null localhost:$p/ && break; sleep 1; done; done
echo "servers up: $(git -C $W/hf-server-cg rev-parse --short HEAD), clients: stock $(git -C $W/fa-cg-stock rev-parse --short HEAD), handle $(git -C $W/fa-cg-handle rev-parse --short HEAD), WSL clock minus HF Date header: $(python3 -c "
import email.utils,time,urllib.request
r=urllib.request.urlopen(urllib.request.Request('https://huggingface.co/api/models?limit=1',method='HEAD'),timeout=10)
print(round(time.time()-email.utils.parsedate_to_datetime(r.headers['Date']).timestamp(),1))")s"
cd $E
xargs -P "$2" -L 1 ./run.sh < "$1"
kill $S1 $S2 $S3
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

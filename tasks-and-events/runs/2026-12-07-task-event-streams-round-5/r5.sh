# Start the round-5 server in WSL, run a batch file, stop the server. usage: r5.sh BATCH_FILE PARALLEL
# Port 3930: stock hf_jobs text, as round 4's port 3930.
export NVM_DIR="$HOME/.nvm"; . "$NVM_DIR/nvm.sh"
W=/var/tmp/task-streams
SRC="$(cd "$(dirname "$0")" && pwd)"  # this folder
mkdir -p $W/exp/round5 $W/schedules $W/logs
cp "$SRC"/{job.py,job_real.py,run_r5.py,wake_r4.py,judge_r4.py,job_r3.py,cleanup_r4.py,run.sh,"$1"} $W/exp/round5/
chmod +x $W/exp/round5/run.sh
SECRET="$(cat $W/.task-secret)"
cd $W/hf-server/packages/app
COMMON="TRANSPORT=streamableHttpJson MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_EVENT_STREAM=metrics MCP_EXP_SCHEDULE_DIR=$W/schedules"
env $COMMON MCP_TASK_SECRET="$SECRET" WEB_APP_PORT=3930 node dist/server/streamableHttp.js >> $W/logs/r5-stock.log 2>&1 &
S1=$!
for i in $(seq 30); do curl -s -o /dev/null localhost:3930/ && break; sleep 1; done
echo "server up: $(git -C $W/hf-server rev-parse --short HEAD), clients: stock $(git -C $W/fa-r5-stock rev-parse --short HEAD), detach $(git -C $W/fa-r5-detach rev-parse --short HEAD), WSL clock minus HF Date header: $(python3 -c "
import email.utils,time,urllib.request
r=urllib.request.urlopen(urllib.request.Request('https://huggingface.co/api/models?limit=1',method='HEAD'),timeout=10)
print(round(time.time()-email.utils.parsedate_to_datetime(r.headers['Date']).timestamp(),1))")s"
cd $W/exp/round5
xargs -P "$2" -L 1 ./run.sh < "$1"
kill $S1
echo "batch $1 done: $(ls runs/*/summary.json 2>/dev/null | wc -l) summaries"

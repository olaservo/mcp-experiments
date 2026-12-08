#!/bin/bash
# Start servers E, F and G (Windows) from the exp/task-event-streams build. usage: start_servers.sh SERVER_APP_DIR SECRET_FILE
set -u
APP="$1"; SECRET="$(cat "$2")"; D="$(cd "$(dirname "$0")" && pwd)"
cd "$APP"
for spec in "E 3920 log_lines" "F 3921 metrics" "G 3922 choice"; do
  set -- $spec
  TRANSPORT=streamableHttpJson WEB_APP_PORT=$2 MCP_EVENTS_ENABLED=true MCP_TASKS_ENABLED=true MCP_TASK_SECRET="$SECRET" MCP_TASK_EVENT_STREAM=$3 \
    nohup node dist/server/streamableHttp.js > "$D/server-logs/$1-$3.log" 2>&1 &
  echo "$1 port $2 mode $3 pid $!"
done

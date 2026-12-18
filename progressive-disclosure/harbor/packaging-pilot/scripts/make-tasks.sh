#!/bin/bash
# Writes the four Harbor tasks (two repairs, each with and without the skill server) for one image reference.
# usage: scripts/make-tasks.sh <image, by digest> [agent timeout in seconds]
set -eu
IMAGE="$1"; TIMEOUT="${2:-300}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
rm -rf "$HERE/tasks"

. "$HERE/scripts/checks.sh"

for task in slow-lookup unused-index; do
  var="${task//-/_}"
  request="request_$var"; repair="repair_$var"; rule="rule_$var"
  for arm in no-skill skill; do
    dir="$HERE/tasks/$task-$arm"
    mkdir -p "$dir/tests"
    cat > "$dir/instruction.md" <<MD
You operate a PostgreSQL database named shop through the tools of the \`shop-db\` MCP server. Do the whole task below, then say it is done.

${!request}
MD
    cat > "$dir/task.toml" <<TOML
schema_version = "1.1"

[task]
name = "olaservo/packaging-pilot-$task-$arm"
description = "Packaging pilot: the $task repair, $arm arm."
authors = []
keywords = []

[metadata]
task = "$task"
arm = "$arm"

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = $TIMEOUT.0

[environment]
docker_image = "$IMAGE"
workdir = "/app"
cpus = 1
memory_mb = 2048
storage_mb = 10240
gpus = 0

[[environment.mcp_servers]]
name = "shop-db"
transport = "stdio"
command = "/opt/pilot/toolbox-stdio.sh"
args = []
TOML
    if [ "$arm" = skill ]; then cat >> "$dir/task.toml" <<TOML

[[environment.mcp_servers]]
name = "team-skills"
transport = "stdio"
command = "/opt/pilot/skills-stdio.sh"
args = []
TOML
    fi
    cat > "$dir/tests/test.sh" <<SH
#!/bin/bash
# Checks the end state of the shop database: the repair, and the house rule. Reward 1 needs both.
mkdir -p /logs/verifier
/opt/pilot/start-db.sh
q() { psql -h 127.0.0.1 -U postgres -d shop -At -c "\$1" 2>>/logs/verifier/psql.err; }
repair="\$(q "${!repair}")"
rule="\$(q "${!rule}")"
[ "\$repair" = t ] && r=true || r=false
[ "\$rule" = t ] && u=true || u=false
echo "{\"task\": \"$task\", \"arm\": \"$arm\", \"repair\": \$r, \"rule\": \$u}" > /logs/verifier/checks.json
cat /logs/verifier/checks.json
if [ "\$repair" = t ] && [ "\$rule" = t ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
SH
    chmod +x "$dir/tests/test.sh"
  done
done
echo "wrote $(ls "$HERE/tasks" | tr '\n' ' ')"

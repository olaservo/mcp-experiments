#!/bin/sh
# Starts Postgres with the seeded shop database unless it is already running. Safe to call more than once.
# Prints nothing, because it runs in front of a stdio MCP server. The log is /tmp/pilot-db.log.
set -e
exec >>/tmp/pilot-db.log 2>&1
export PATH=/usr/lib/postgresql/18/bin:$PATH
PGDATA=/tmp/pgdata

if [ "$(id -u)" = 0 ]; then
  # Postgres does not run as root.
  chmod 666 /tmp/pilot-db.log
  exec runuser -u postgres -- "$0"
fi

# Ready means the server answers and the seed has finished. -U is given because the sandbox user has no name.
ready() { [ -e /tmp/pilot-db.seeded ] && pg_isready -q -h 127.0.0.1 -U postgres; }
ready && exit 0
# One caller at a time. The lock's descriptor is closed for Postgres below, or the server would hold the lock.
exec 9>/tmp/pilot-db.lock
flock 9
ready && exit 0

# The sandbox user has no passwd entry, which initdb needs.
if ! getent passwd "$(id -u)" >/dev/null; then
  echo "postgres:x:$(id -u):$(id -g):postgres:/tmp:/bin/sh" > /tmp/pilot-passwd
  echo "postgres:x:$(id -g):" > /tmp/pilot-group
  export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libnss_wrapper.so NSS_WRAPPER_PASSWD=/tmp/pilot-passwd NSS_WRAPPER_GROUP=/tmp/pilot-group
fi

fresh=
if [ ! -s "$PGDATA/PG_VERSION" ]; then
  initdb -D "$PGDATA" -U postgres --auth=trust
  fresh=1
fi
pg_ctl -D "$PGDATA" -o "-c listen_addresses=127.0.0.1 -c unix_socket_directories=/tmp" -l /tmp/pilot-pg.log -w start 9>&-
if [ -n "$fresh" ]; then
  createdb -h 127.0.0.1 -U postgres shop
  psql -q -h 127.0.0.1 -U postgres -d shop -v ON_ERROR_STOP=1 -f "${PILOT_DIR:-/opt/pilot}/seed.sql"
  touch /tmp/pilot-db.seeded
  echo "seeded"
fi

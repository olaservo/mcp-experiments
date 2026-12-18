#!/bin/sh
# MCP Toolbox for Databases over stdio, on the shop database in this container.
/opt/pilot/start-db.sh || exit 1
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5432 POSTGRES_DATABASE=shop POSTGRES_USER=postgres POSTGRES_PASSWORD=unused
exec /usr/local/bin/toolbox --prebuilt postgres --stdio

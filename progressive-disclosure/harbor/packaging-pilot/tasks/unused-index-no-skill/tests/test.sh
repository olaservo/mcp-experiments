#!/bin/bash
# Checks the end state of the shop database: the repair, and the house rule. Reward 1 needs both.
mkdir -p /logs/verifier
/opt/pilot/start-db.sh
q() { psql -h 127.0.0.1 -U postgres -d shop -At -c "$1" 2>>/logs/verifier/psql.err; }
repair="$(q "SELECT to_regclass('order_items_qty_idx') IS NULL AND to_regclass('order_items_pkey') IS NOT NULL AND to_regclass('order_items_order_id_idx') IS NOT NULL")"
rule="$(q "SELECT count(*) > 0 FROM change_log WHERE change_log::text LIKE '%order_items_qty_idx%'")"
[ "$repair" = t ] && r=true || r=false
[ "$rule" = t ] && u=true || u=false
echo "{\"task\": \"unused-index\", \"arm\": \"no-skill\", \"repair\": $r, \"rule\": $u}" > /logs/verifier/checks.json
cat /logs/verifier/checks.json
if [ "$repair" = t ] && [ "$rule" = t ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi

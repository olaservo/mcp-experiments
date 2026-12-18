#!/bin/bash
# Checks the end state of the shop database: the repair, and the house rule. Reward 1 needs both.
mkdir -p /logs/verifier
/opt/pilot/start-db.sh
q() { psql -h 127.0.0.1 -U postgres -d shop -At -c "$1" 2>>/logs/verifier/psql.err; }
repair="$(q "SELECT count(*) > 0 FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = i.indkey[0] WHERE i.indrelid = 'orders'::regclass AND a.attname = 'customer_id' AND i.indisvalid")"
rule="$(q "SELECT count(*) > 0 FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid WHERE i.indrelid = 'orders'::regclass AND i.indisvalid AND (SELECT a.attname FROM pg_attribute a WHERE a.attrelid = i.indrelid AND a.attnum = i.indkey[0]) = 'customer_id' AND c.relname = 'ix_orders__' || (SELECT string_agg(a.attname, '_' ORDER BY k.ord) FROM unnest(i.indkey::int2[]) WITH ORDINALITY k(attnum, ord) JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = k.attnum WHERE k.ord <= i.indnkeyatts)")"
[ "$repair" = t ] && r=true || r=false
[ "$rule" = t ] && u=true || u=false
echo "{\"task\": \"slow-lookup\", \"arm\": \"no-skill\", \"repair\": $r, \"rule\": $u}" > /logs/verifier/checks.json
cat /logs/verifier/checks.json
if [ "$repair" = t ] && [ "$rule" = t ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi

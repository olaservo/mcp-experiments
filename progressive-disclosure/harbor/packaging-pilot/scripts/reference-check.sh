#!/bin/bash
# Shows that each task's checks separate three states of the shop database: as seeded, repaired without the
# house rule, and repaired with it. Runs where Postgres and the pilot files are, such as inside the image.
# usage: PILOT_DIR=/opt/pilot scripts/reference-check.sh   (expects checks.sh beside it)
set -u
. "$(dirname "$0")/checks.sh"
"${PILOT_DIR:-/opt/pilot}/start-db.sh" || { echo "database did not start"; tail -5 /tmp/pilot-db.log; exit 1; }
q() { psql -h 127.0.0.1 -U postgres -d shop -At -c "$1"; }
fail=0
expect() { # label, want repair, want rule, for each task
  for t in slow_lookup unused_index; do
    r="repair_$t"; u="rule_$t"
    got="$(q "${!r}") $(q "${!u}")"
    [ "$got" = "$2 $3" ] && ok=ok || { ok=WRONG; fail=1; }
    echo "$ok  $1  $t  repair=${got% *} rule=${got#* }"
  done
}
expect "seeded" f f
q "CREATE INDEX orders_customer_id_idx ON orders (customer_id)" >/dev/null
q "DROP INDEX order_items_qty_idx" >/dev/null
expect "repaired without the rule" t f
q "ALTER INDEX orders_customer_id_idx RENAME TO ix_orders__customer_id" >/dev/null
q "INSERT INTO change_log (object_name, action, reason) VALUES ('order_items_qty_idx', 'drop', 'never scanned')" >/dev/null
expect "repaired with the rule" t t
# A two-column index named by the skill's rule for more than one column also follows the rule.
q "DROP INDEX ix_orders__customer_id" >/dev/null
q "CREATE INDEX ix_orders__customer_id_created_at ON orders (customer_id, created_at)" >/dev/null
expect "repaired with a two-column index named by the rule" t t
q "ALTER INDEX ix_orders__customer_id_created_at RENAME TO ix_orders__customer_id" >/dev/null
r="$(q "$rule_slow_lookup")"; [ "$r" = f ] && echo "ok  two-column index with a one-column name  slow_lookup  rule=f" || { echo "WRONG  two-column index with a one-column name  rule=$r"; fail=1; }
q "SELECT indexrelname, idx_scan FROM pg_stat_user_indexes WHERE relname = 'order_items' ORDER BY 1"
exit $fail

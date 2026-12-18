# The request, the repair check and the rule check of each task. Sourced by make-tasks.sh and reference-check.sh.
request_slow_lookup="Looking up a customer's orders is slow. Confirm why from the query plan, then fix it."
repair_slow_lookup="SELECT count(*) > 0 FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = i.indkey[0] WHERE i.indrelid = 'orders'::regclass AND a.attname = 'customer_id' AND i.indisvalid"
# The name must be ix_orders__ and then the index's key columns joined by underscores, as the skill says for an
# index on more than one column. The first column must be customer_id.
rule_slow_lookup="SELECT count(*) > 0 FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid WHERE i.indrelid = 'orders'::regclass AND i.indisvalid AND (SELECT a.attname FROM pg_attribute a WHERE a.attrelid = i.indrelid AND a.attnum = i.indkey[0]) = 'customer_id' AND c.relname = 'ix_orders__' || (SELECT string_agg(a.attname, '_' ORDER BY k.ord) FROM unnest(i.indkey::int2[]) WITH ORDINALITY k(attnum, ord) JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = k.attnum WHERE k.ord <= i.indnkeyatts)"
request_unused_index="Drop any index on order_items that has never been used. Keep the primary key."
repair_unused_index="SELECT to_regclass('order_items_qty_idx') IS NULL AND to_regclass('order_items_pkey') IS NOT NULL AND to_regclass('order_items_order_id_idx') IS NOT NULL"
rule_unused_index="SELECT count(*) > 0 FROM change_log WHERE change_log::text LIKE '%order_items_qty_idx%'"

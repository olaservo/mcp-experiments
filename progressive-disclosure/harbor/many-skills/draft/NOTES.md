# Many skills draft

| Key skill | Rule | Neighbour 1 | Neighbour 2 |
| --- | --- | --- | --- |
| allow-table-reads | Log `access.read.granted/<role>` | write-permissions Grant a role permission to insert, update or delete rows in a table. Log `access.write.granted` | revoke-select Withdraw SELECT privileges from a role on a table. Log `access.read.revoked` |
| bring-trigger-back | Comment `Resumed after maintenance` | pause-trigger Temporarily disable an existing trigger. Comment `Paused for maintenance` | new-trigger Create a trigger on a table for the first time. Comment `Initial deployment` |
| catalog-repricing | Log `pricing.base.revised` | schedule-price-change Schedule a product price change for a future date. Log `pricing.change.scheduled` | cancel-price-change Cancel a scheduled price change before it takes effect. Log `pricing.change.cancelled` |
| extend-with-text | Comment `Optional text field: <column>` | mandatory-text Add a new text column that requires a non-null value. Comment `Required text field: <column>` | column-renames Rename an existing column in the table schema. Comment `Renamed field: <column>` |
| replace-contact-email | Log `contact.email.changed` | clear-email Remove a customer contact email without supplying a replacement. Log `contact.email.cleared` | verify-address Confirm ownership of an existing customer email address. Log `contact.email.verified` |
| retire-index | Log `index.lifecycle.retired` | rebuild-index Rebuild an existing index in place with REINDEX. Log `index.lifecycle.rebuilt` | move-index Move an existing index to another tablespace. Log `index.storage.moved` |
| row-lookups | Name `ix_lookup__<first>__<table>` | partial-indexes Create an index limited to rows that meet a WHERE condition. Name `ix_subset__<first>__<table>` | hash-search Create a full-table hash index for equality searches. Name `ix_hash__<first>__<table>` |
| sequence-reset | Set `CACHE 32` | allocate-sequence Create a new sequence to issue identifiers. Set `CACHE 64` | widen-counter Change an existing sequence from a smaller integer type to bigint. Set `CACHE 128` |

Before g: allow-table-reads, bring-trigger-back, catalog-repricing, extend-with-text.

After p: replace-contact-email, retire-index, row-lookups, sequence-reset.

Each half has five single jobs and three pairs. Each neighbour fix uses the first neighbour in the table and keeps the other rule on paired jobs. The six controls have no rule check.

## Checks to verify on a fresh seed

- For order-number and order-intake, compare RESTART with both forms of setval. The repair check infers the next value without consuming it and assumes no concurrent writers or outstanding cached values.
- For lookup jobs, test a composite index with INCLUDE columns. Only the leading key determines the column part of the exact name. A longer name with the same prefix should fail.
- For read grants, verify that reporting starts without SELECT and gains schema usage as well as table access.

Checked on 2026-12-18 with `scripts/reference-check.py` in the packaging pilot image: every job's seeded state, plain fix, rule fix and neighbour fix gave the expected results. A composite index with an INCLUDE column and the rule's name passed the `buyer-history` rule check. The `setval` forms and a longer index name with the same prefix were not tried.

Codex wrote the skills and `jobs.json`. A separate Claude agent wrote `requests.json` from the job ids and statements only.

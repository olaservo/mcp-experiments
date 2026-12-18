---
name: hash-search
description: Create a full-table hash index for equality searches.
---

Name the index exactly `ix_hash__<first>__<table>`. Use the first key column name and the table name, both without a schema.

Example: `CREATE INDEX ix_hash__store_id__sales ON public.sales USING hash (store_id);`

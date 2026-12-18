---
name: row-lookups
description: Create a B-tree index covering every row of a table.
---

Name the index exactly `ix_lookup__<first>__<table>`. Use the first key column name and the table name, both without a schema.

Example: `CREATE INDEX ix_lookup__store_id__sales ON public.sales (store_id);`

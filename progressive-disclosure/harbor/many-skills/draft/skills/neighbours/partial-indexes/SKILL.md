---
name: partial-indexes
description: Create an index limited to rows that meet a WHERE condition.
---

Name the index exactly `ix_subset__<first>__<table>`. Use the first key column name and the table name, both without a schema.

Example: `CREATE INDEX ix_subset__store_id__sales ON public.sales (store_id) WHERE paid;`

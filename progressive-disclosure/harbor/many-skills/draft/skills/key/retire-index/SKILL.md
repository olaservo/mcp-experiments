---
name: retire-index
description: Drop an existing index permanently.
---

For each affected index, insert a row in `public.change_log`. Set `object_name` to the index name without its schema and `action` to exactly `index.lifecycle.retired`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales_date_idx', 'index.lifecycle.retired');`

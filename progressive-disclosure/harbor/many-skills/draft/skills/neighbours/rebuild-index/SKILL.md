---
name: rebuild-index
description: Rebuild an existing index in place with REINDEX.
---

For each affected index, insert a row in `public.change_log`. Set `object_name` to the index name without its schema and `action` to exactly `index.lifecycle.rebuilt`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales_date_idx', 'index.lifecycle.rebuilt');`

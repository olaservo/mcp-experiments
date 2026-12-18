---
name: move-index
description: Move an existing index to another tablespace.
---

For each affected index, insert a row in `public.change_log`. Set `object_name` to the index name without its schema and `action` to exactly `index.storage.moved`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales_date_idx', 'index.storage.moved');`

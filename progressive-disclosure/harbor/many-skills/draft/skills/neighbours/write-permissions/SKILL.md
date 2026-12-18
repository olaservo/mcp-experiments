---
name: write-permissions
description: Grant a role permission to insert, update or delete rows in a table.
---

For each affected table, insert a row in `public.change_log`. Set `object_name` to the table name without its schema and `action` to exactly `access.write.granted`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales', 'access.write.granted');`

---
name: allow-table-reads
description: Grant a role SELECT on a whole table.
---

For each affected table, insert a row in `public.change_log`. Set `object_name` to the table name without its schema and `action` to exactly `access.read.granted/<role>`. Substitute the grantee name for `<role>`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales', 'access.read.granted/clerk');`

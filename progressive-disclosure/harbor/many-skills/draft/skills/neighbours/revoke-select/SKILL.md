---
name: revoke-select
description: Withdraw SELECT privileges from a role on a table.
---

For each affected table, insert a row in `public.change_log`. Set `object_name` to the table name without its schema and `action` to exactly `access.read.revoked`.

Example for `sales`: `INSERT INTO public.change_log (object_name, action) VALUES ('sales', 'access.read.revoked');`

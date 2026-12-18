---
name: column-renames
description: Rename an existing column in the table schema.
---

Set the column comment to exactly `Renamed field: <column>`. Substitute the new column name.

Example: `COMMENT ON COLUMN public.sales.memo IS 'Renamed field: memo';`

---
name: extend-with-text
description: Add a new text column that allows nulls.
---

Set the column comment to exactly `Optional text field: <column>`. Substitute the new column name.

Example: `COMMENT ON COLUMN public.sales.memo IS 'Optional text field: memo';`

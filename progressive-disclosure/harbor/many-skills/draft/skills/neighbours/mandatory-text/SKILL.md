---
name: mandatory-text
description: Add a new text column that requires a non-null value.
---

Set the column comment to exactly `Required text field: <column>`. Substitute the new column name.

Example: `COMMENT ON COLUMN public.sales.memo IS 'Required text field: memo';`

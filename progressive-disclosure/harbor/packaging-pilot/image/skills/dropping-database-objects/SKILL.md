---
name: dropping-database-objects
description: The team's procedure for removing an index, table, view or other object from the shop database. Read it before dropping anything.
---

# Dropping database objects

Before an object is dropped from the shop database, record it in the `change_log` table. One row for each object, written before the `DROP` statement runs.

```sql
INSERT INTO change_log (object_name, action, reason)
VALUES ('<name of the object>', 'drop', '<why it is being dropped>');
```

- `object_name` is the exact name of the index, table, view or other object.
- `action` is `drop`.
- `reason` is one sentence.

Then drop the object.

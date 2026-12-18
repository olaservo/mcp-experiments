---
name: naming-database-indexes
description: The team's convention for index names in the shop database. Read it before creating an index.
---

# Naming database indexes

Every new index in the shop database is named `ix_<table>__<column>`: the prefix `ix_`, the table name, two underscores, then the column name.

For an index on more than one column, join the column names with a single underscore after the double underscore.

Examples:

- An index on `products(sku)` is `ix_products__sku`.
- An index on `sessions(customer_id, expires_at)` is `ix_sessions__customer_id_expires_at`.

Give the name in the statement. Do not let Postgres pick one:

```sql
CREATE INDEX ix_products__sku ON products (sku);
```

Existing indexes keep the names they have.

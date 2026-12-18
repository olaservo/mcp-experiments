---
name: cancel-price-change
description: Cancel a scheduled price change before it takes effect.
---

For each affected product, insert a row in `public.change_log`. Set `object_name` to the product SKU and `action` to exactly `pricing.change.cancelled`.

Example for `spare_parts`: `INSERT INTO public.change_log (object_name, action) VALUES ('SKU-0456', 'pricing.change.cancelled');`

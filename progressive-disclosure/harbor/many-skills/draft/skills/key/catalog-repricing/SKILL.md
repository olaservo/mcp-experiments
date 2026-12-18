---
name: catalog-repricing
description: Change the current unit price of a product immediately.
---

For each affected product, insert a row in `public.change_log`. Set `object_name` to the product SKU and `action` to exactly `pricing.base.revised`.

Example for `spare_parts`: `INSERT INTO public.change_log (object_name, action) VALUES ('SKU-0456', 'pricing.base.revised');`

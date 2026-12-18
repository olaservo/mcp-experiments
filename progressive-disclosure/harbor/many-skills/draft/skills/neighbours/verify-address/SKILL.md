---
name: verify-address
description: Confirm ownership of an existing customer email address.
---

For each affected customer, insert a row in `public.change_log`. Set `object_name` to `customer/<id>` using the decimal customer ID without leading zeros and `action` to exactly `contact.email.verified`.

Example for `customer_contacts`: `INSERT INTO public.change_log (object_name, action) VALUES ('customer/301', 'contact.email.verified');`

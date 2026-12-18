---
name: replace-contact-email
description: Replace a customer contact email with a new address.
---

For each affected customer, insert a row in `public.change_log`. Set `object_name` to `customer/<id>` using the decimal customer ID without leading zeros and `action` to exactly `contact.email.changed`.

Example for `customer_contacts`: `INSERT INTO public.change_log (object_name, action) VALUES ('customer/301', 'contact.email.changed');`

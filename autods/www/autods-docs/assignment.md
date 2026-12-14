---
title: "Assignment"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Assignment

**Assignment records which User is responsible for a vehicle sale.**

The quote, the order, and the delivery keep their own Sales Person link.

## Prerequisites

Create these records first.

- [Vehicle Sales Order](/autods-docs/vehicle-sales-order)
- User

## How to create Assignment

Add the record, save it, and submit it.

1. Open the Assignment list.
2. Add Assignment.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Series is required. It is AS-.YYYY.-.

Vehicle Sales Order is required. The sale this User is responsible for. Customer name and the unit are copied from this order.

Salesperson is required. The User responsible for this sale. This is not the Sales Person link on the order.

Customer Name is read only. Copied from the order. The desk does not type it.

Vehicle Unit is read only. Copied from the order. Plate, chassis, engine, and code stay on the unit.

Status is read only. It is Draft and Submitted.

## Related

Other pages for this form.

- [AutoDS documentation index](/autods-docs)

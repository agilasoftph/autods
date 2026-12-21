---
title: "Warranty Claim"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Warranty Claim

**Warranty Claim records a warranty claim for a sold unit and a repair order.**

The Sales Invoice link is where warranty money is invoiced.

## Prerequisites

Create these records first.

- [Vehicle Unit](/autods-docs/vehicle-unit)
- [Repair Order](/autods-docs/repair-order)

## How to create Warranty Claim

Add the record, save it, and submit it.

1. Open the Warranty Claim list.
2. Add Warranty Claim.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Series is required. It is WC-.YYYY.-.

Vehicle Unit is required. Vehicle Sales Vehicle Unit. The unit must be Sold. Plate, engine, and chassis stay on the unit.

Repair Order is required. Must name the same Vehicle Unit.

Status is Draft and Submitted.

Sales Invoice. Warranty money stays on this Sales Invoice. This claim stores no amount and posts no ledger.

Principal Decision is read only. Shown from the Repair Order. The decision is stored on that order.

Company is read only. Shown from the Repair Order.

Connection is read only. It is filled on this form.

Remote Name is read only. It is filled on this form.

Last Synced On is read only. It is filled on this form.

## Related

Other pages for this form.

- Sales Invoice
- [AutoDS documentation index](/autods-docs)

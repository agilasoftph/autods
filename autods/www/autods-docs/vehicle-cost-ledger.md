---
title: "Vehicle Cost Ledger"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Vehicle Cost Ledger

**Vehicle Cost Ledger is the automotive cost subledger for one unit.**

The row names its voucher. General ledger posting stays on the Journal Entry and the other ERPNext documents.

## Prerequisites

Create these records first.

- [Vehicle Unit](/autods-docs/vehicle-unit)
- Company

## How to create Vehicle Cost Ledger

Add the record, save it, and submit it.

1. Open the Vehicle Cost Ledger list.
2. Add Vehicle Cost Ledger.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Naming Series is required. It is VCL-.YYYY.-.

Vehicle Unit is required. It names [Vehicle Unit](/autods-docs/vehicle-unit).

Company is required. It names Company.

Posting Date is required. It is filled on this form.

Voucher Type is required. It is Vehicle Receiving, Vehicle Delivery Note, Job Card, Stock Entry, Purchase Invoice, Sales Invoice, and Manual.

Voucher No follows Voucher Type, the field that holds the document type.

Cost Type is required. It is Base, Freight, Landed Cost, Accessory, Installation, Adjustment, COGS, and Opening.

## Amount and Account

Amount is required. Positive for additions to the vehicle's inventory cost. Negative (or COGS) reduces it.

GL Account names Account.

Cost Center names Cost Center.

Journal Entry is read only. It names Journal Entry.

Is Opening Entry is a tick on this form.

Remarks is filled on this form.

Amended From is read only. It names [Vehicle Cost Ledger](/autods-docs/vehicle-cost-ledger).

## Related

Other pages for this form.

- [Vehicle Receiving](/autods-docs/vehicle-receiving)
- [Vehicle Delivery Note](/autods-docs/vehicle-delivery-note)
- [AutoDS documentation index](/autods-docs)

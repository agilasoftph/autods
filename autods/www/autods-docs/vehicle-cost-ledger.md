---
title: "Vehicle Cost Ledger"
sitemap: 0
no_cache: 1
---

# Vehicle Cost Ledger

The automotive cost subledger for one unit. The row names its voucher. General ledger posting stays on the Journal Entry and the other ERPNext documents.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Naming Series** (required). Choices: VCL-.YYYY.-.
- **Vehicle Unit** (required). Link to Vehicle Unit.
- **Company** (required). Link to Company.
- **Posting Date** (required). Date.
- **Voucher Type** (required). Choices: Vehicle Receiving, Vehicle Delivery Note, Job Card, Stock Entry, Purchase Invoice, Sales Invoice, Manual.
- **Voucher No**. Dynamic link. The document type is taken from Voucher Type.
- **Cost Type** (required). Choices: Base, Freight, Landed Cost, Accessory, Installation, Adjustment, COGS, Opening.
- **Amount** (required). Currency. Positive for additions to the vehicle's inventory cost. Negative (or COGS) reduces it.
- **GL Account**. Link to Account.
- **Cost Center**. Link to Cost Center.
- **Journal Entry** (read only). Link to Journal Entry.
- **Is Opening Entry**. Checkbox.
- **Remarks**. Text.
- **Amended From** (read only). Link to Vehicle Cost Ledger.

All forms are listed on the [AutoDS documentation index](/autods-docs).

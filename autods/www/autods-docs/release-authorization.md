---
title: "Release Authorization"
sitemap: 0
no_cache: 1
---

# Release Authorization

Records that the unit on an order may be released. The checklist, the odometer, and the gate pass on handover stay on the Vehicle Delivery Note.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: RA-.YYYY.-.
- **Vehicle Sales Order** (required). Link to Vehicle Sales Order. The deal authorized for release. Customer name and the unit are copied from this order.
- **Customer Name** (read only). Text. Copied from the order. The salesperson does not type it.
- **Vehicle Unit** (read only). Link to Vehicle Unit. Copied from the order. Plate, chassis, engine, and code stay on the unit.
- **Status** (read only). Choices: Draft, Submitted.

All forms are listed on the [AutoDS documentation index](/autods-docs).

---
title: "Assignment"
sitemap: 0
no_cache: 1
---

# Assignment

Records which User is responsible for a vehicle sale. The quote, the order, and the delivery keep their own Sales Person link.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: AS-.YYYY.-.
- **Vehicle Sales Order** (required). Link to Vehicle Sales Order. The sale this User is responsible for. Customer name and the unit are copied from this order.
- **Salesperson** (required). Link to User. The User responsible for this sale. This is not the Sales Person link on the order.
- **Customer Name** (read only). Text. Copied from the order. The desk does not type it.
- **Vehicle Unit** (read only). Link to Vehicle Unit. Copied from the order. Plate, chassis, engine, and code stay on the unit.
- **Status** (read only). Choices: Draft, Submitted.

All forms are listed on the [AutoDS documentation index](/autods-docs).

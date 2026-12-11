---
title: "Discount Approval"
sitemap: 0
no_cache: 1
---

# Discount Approval

Records approval of a discount already stored on the quote or the order. The Sales Invoice link is where that money is invoiced.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: DA-.YYYY.-.
- **Vehicle Sales Quote**. Link to Vehicle Sales Quote. The quote that already stores the discount. Set this or the order, not both.
- **Vehicle Sales Order**. Link to Vehicle Sales Order. The order that already stores the discount. Set this or the quote, not both.
- **Customer Name** (read only). Text. Copied from the quote or the order. The salesperson does not type it.
- **Vehicle Unit** (read only). Link to Vehicle Unit. Copied from the quote or the order. Plate, chassis, engine, and code stay on the unit.
- **Status** (read only). Choices: Draft, Submitted.
- **Sales Invoice**. Link to Sales Invoice. Discount money stays on this Sales Invoice. This record stores no amount.

All forms are listed on the [AutoDS documentation index](/autods-docs).

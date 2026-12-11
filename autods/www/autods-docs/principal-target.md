---
title: "Principal Target"
sitemap: 0
no_cache: 1
---

# Principal Target

Records a unit quantity for a vehicle make. The Sales Invoice link is where principal money is invoiced.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: PT-.YYYY.-.
- **Vehicle Make** (required). Link to Vehicle Make. The principal. The make's code is not copied. Any money stays on the Sales Invoice.
- **Quantity**. Whole number. Units in the target. Blank is allowed. Incentive and holdback stay on the Sales Invoice.
- **Status** (read only). Choices: Draft, Submitted.
- **Sales Invoice**. Link to Sales Invoice. Principal money stays on this Sales Invoice. This record stores no amount and posts no ledger.

All forms are listed on the [AutoDS documentation index](/autods-docs).

---
title: "Trade In"
sitemap: 0
no_cache: 1
---

# Trade In

Records the used unit taken against a sale, with the appraisal facts. The Sales Invoice link is where the allowance is invoiced.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: TI-.YYYY.-.
- **Vehicle Sales Order** (required). Link to Vehicle Sales Order. The sale. The order must name the Vehicle Unit being sold.
- **Acquired Vehicle Unit** (required). Link to Vehicle Unit. The used unit. It must be a different Vehicle Unit from the one on the sale. Plate, engine, and chassis stay on the unit.
- **Odometer**. Whole number. Reading on the acquired unit at appraisal. The delivery odometer is a different reading. Blank is allowed.
- **Condition**. Choices: Good, Fair, Poor. The appraiser's grade of the acquired unit. Blank is allowed.
- **Encumbered**. Checkbox. The incoming registration carries a security interest. This is not an amount.
- **Incoming Registration**. Text. The incoming registration reference. Blank is allowed.
- **Transfer Document**. Text. The transfer document reference. Blank is allowed.
- **Status**. Choices: Draft, Submitted.
- **Sales Invoice**. Link to Sales Invoice. The allowance stays on this Sales Invoice. This trade-in stores no amount and posts no ledger.

All forms are listed on the [AutoDS documentation index](/autods-docs).

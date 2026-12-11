---
title: "Trade In"
sitemap: 0
no_cache: 1
---

# Trade In

Records the used unit taken against a sale, with the appraisal facts.

The Sales Invoice link is where the allowance is invoiced.

## Prerequisites

- [Vehicle Sales Order](/autods-docs/vehicle-sales-order)
- [Vehicle Unit](/autods-docs/vehicle-unit)

## How to create Trade In

1. Open the Trade In list.
2. Add Trade In.
3. Fill the form.
4. Save.
5. Submit.

Series is required. It is TI-.YYYY.-.

Vehicle Sales Order is required. The sale. The order must name the Vehicle Unit being sold.

Acquired Vehicle Unit is required. The used unit. It must be a different Vehicle Unit from the one on the sale. Plate, engine, and chassis stay on the unit.

Odometer. Reading on the acquired unit at appraisal. The delivery odometer is a different reading. Blank is allowed.

Condition. The appraiser's grade of the acquired unit. Blank is allowed.

Encumbered. The incoming registration carries a security interest. This is not an amount.

Incoming Registration. The incoming registration reference. Blank is allowed.

Transfer Document. The transfer document reference. Blank is allowed.

Status is Draft and Submitted.

Sales Invoice. The allowance stays on this Sales Invoice. This trade-in stores no amount and posts no ledger.

## Related

- Sales Invoice
- [AutoDS documentation index](/autods-docs)

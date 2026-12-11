---
title: "Vehicle Sales Settings"
sitemap: 0
no_cache: 1
---

# Vehicle Sales Settings

Vehicle Sales Settings is the single settings record for Vehicle Sales.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Vehicle Sales Quote Naming Series**. Text.
- **Vehicle Sales Order Naming Series**. Text.
- **Vehicle Delivery Note Naming Series**. Text.
- **Vehicle Receiving Naming Series**. Text.
- **Vehicle Cost Ledger Naming Series**. Text.
- **Block Vehicle Items in Standard Selling/Buying Flow**. Checkbox. If checked, vehicle-tagged items cannot be used in standard Quotation, Sales Order, Delivery Note, or Purchase Receipt; they must be routed through Vehicle Sales Quote / Order / Delivery / Receiving.
- **Auto-post Journal Entry on Submit**. Checkbox. If checked, Vehicle Receiving and Vehicle Delivery Note will auto-create and submit Journal Entries for GL posting on submit.
- **Auto-create Vehicle Unit on Receiving**. Checkbox. If checked, Vehicle Receiving will create a Vehicle Unit master automatically when one does not already exist for the chassis/VIN.
- **Per-Company GL Defaults**. Table of [Vehicle Sales Company Settings](/autods-docs/vehicle-sales-company-settings).

All forms are listed on the [AutoDS documentation index](/autods-docs).

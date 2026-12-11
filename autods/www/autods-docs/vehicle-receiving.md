---
title: "Vehicle Receiving"
sitemap: 0
no_cache: 1
---

# Vehicle Receiving

Receipt of a unit from a supplier. This form names the Journal Entry and the Vehicle Cost Ledger row when those exist. The supplier bill stays on the buying documents.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Naming Series** (required). Choices: VRC-.YYYY.-.
- **Supplier** (required). Link to Supplier.
- **Supplier Name** (read only). Text.
- **Purchase Order**. Link to Purchase Order.
- **Posting Date** (required). Date.
- **Posting Time**. Time.
- **Company** (required). Link to Company.
- **Status** (read only). Choices: Draft, Received, Cancelled.
- **Vehicle Unit (VIN/Serial)**. Link to Vehicle Unit. Leave blank to auto-create from chassis/VIN.
- **Vehicle Item** (required). Link to Item.
- **Item Name** (read only). Text.
- **Chassis Number / VIN** (required). Text.
- **Engine Number**. Text.
- **Make**. Link to Vehicle Make.
- **Model**. Link to Vehicle Model.
- **Variant**. Link to Vehicle Variant.
- **Year Model**. Whole number.
- **Edition**. Link to Vehicle Edition.
- **Color**. Text.
- **Transmission Type**. Link to Transmission Type.
- **Drive Type**. Link to Drive Type.
- **Fuel Type**. Link to Fuel Type.
- **Body Type**. Link to Body Type.
- **Received Qty** (read only). Number.
- **Base Cost** (required). Currency.
- **Freight**. Currency.
- **Other Landed Cost**. Currency.
- **Total Cost** (read only). Currency.
- **Currency**. Link to Currency.
- **Exchange Rate**. Number.
- **Vehicle Inventory Account**. Link to Account.
- **Stock Received But Not Billed**. Link to Account.
- **Cost Center**. Link to Cost Center.
- **Supplier (Creditors) Account**. Link to Account.
- **Display Warehouse**. Link to Warehouse. Display-only physical location. Stock movements are not posted to ERPNext Stock Ledger.
- **Remarks**. Text.
- **Journal Entry** (read only). Link to Journal Entry.
- **Vehicle Cost Ledger Entry** (read only). Link to Vehicle Cost Ledger.
- **Amended From** (read only). Link to Vehicle Receiving.

All forms are listed on the [AutoDS documentation index](/autods-docs).

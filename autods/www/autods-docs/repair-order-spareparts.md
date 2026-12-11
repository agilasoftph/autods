---
title: "Repair Order Spareparts"
sitemap: 0
no_cache: 1
---

# Repair Order Spareparts

Repair Order Spareparts is a child table.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Item**. Link to Item.
- **Item Name** (read only). Text.
- **Item Type**. Choices: Mechanical Part, Body Part, Paint Material, Other.
- **Qty**. Number.
- **UOM**. Link to UOM.
- **Rate**. Currency.
- **Service Template** (read only). Link to Service Template.
- **Service row #**. Whole number. Row index (idx) of the service line under Services this part belongs to. Use 0 for unassigned.
- **Amount** (read only). Currency.
- **Bill Type**. Choices: Customer, Insurance, Warranty.
- **Bill To**. Link to Customer.
- **Warehouse**. Link to Warehouse.
- **Color Code**. Text.
- **Paint Type**. Choices: Base, Clear, Primer, Other.
- **Description**. Text.

All forms are listed on the [AutoDS documentation index](/autods-docs).

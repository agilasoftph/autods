---
title: "Repair Order Overhead"
sitemap: 0
no_cache: 1
---

# Repair Order Overhead

Repair Order Overhead is a child table.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Item**. Link to Item.
- **Item Name** (read only). Text.
- **Description**. Text.
- **Qty**. Number.
- **UOM**. Link to UOM.
- **Rate**. Currency.
- **Service Template** (read only). Link to Service Template.
- **Service row #**. Whole number. Row index (idx) of the service line under Services this overhead line belongs to. Use 0 for unassigned.
- **Amount** (read only). Currency.
- **Bill Type**. Choices: Customer, Insurance, Warranty.
- **Bill To**. Link to Customer.

All forms are listed on the [AutoDS documentation index](/autods-docs).

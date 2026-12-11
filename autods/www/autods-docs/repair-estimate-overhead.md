---
title: "Repair Estimate Overhead"
sitemap: 0
no_cache: 1
---

# Repair Estimate Overhead

Repair Estimate Overhead is a child table.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Item**. Link to Item.
- **Item Name** (read only). Text.
- **Description**. Text.
- **Qty**. Number.
- **UOM**. Link to UOM.
- **Rate**. Currency.
- **Amount** (read only). Currency.
- **Bill To**. Choices: Customer, Insurance, Warranty.
- **Bill To Party**. Link to Customer.
- **Item Tax Template**. Link to Item Tax Template.
- **Service Template** (read only). Link to Service Template.
- **Service row #**. Whole number. Row index (idx) of the service line under Services this overhead line belongs to. Use 0 for unassigned.

All forms are listed on the [AutoDS documentation index](/autods-docs).

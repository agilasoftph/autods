---
title: "Discount Approval"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Discount Approval

**Discount Approval records approval of a discount already stored on the quote or the order.**

The Sales Invoice link is where that money is invoiced.

## Prerequisites

No other record is required.

## How to create Discount Approval

Add the record, save it, and submit it.

1. Open the Discount Approval list.
2. Add Discount Approval.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Series is required. It is DA-.YYYY.-.

Vehicle Sales Quote. The quote that already stores the discount. Set this or the order, not both.

Vehicle Sales Order. The order that already stores the discount. Set this or the quote, not both.

Customer Name is read only. Copied from the quote or the order. The salesperson does not type it.

Vehicle Unit is read only. Copied from the quote or the order. Plate, chassis, engine, and code stay on the unit.

Status is read only. It is Draft and Submitted.

Sales Invoice. Discount money stays on this Sales Invoice. This record stores no amount.

## Related

Other pages for this form.

- Sales Invoice
- [AutoDS documentation index](/autods-docs)

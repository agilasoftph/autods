---
title: "Financing"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Financing

**Financing records the lender, the decision, and the policy for an order.**

The Sales Invoice link is where financing money is invoiced.

## Prerequisites

Create these records first.

- [Vehicle Sales Order](/autods-docs/vehicle-sales-order)
- [Financing Institution](/autods-docs/financing-institution)

## How to create Financing

Add the record, save it, and submit it.

1. Open the Financing list.
2. Add Financing.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Series is required. It is FN-.YYYY.-.

Vehicle Sales Order is required. The order must name a Vehicle Unit. That unit is not copied here.

Financing Institution is required. The lender. Down payment and proceeds stay on the Sales Invoice. This link stores no amount.

Decision. The lender's answer. Blank is allowed. Approval, Condition, and Decline are not amounts.

Policy. The cover the lender requires. Links to Insurance. This link stores no premium.

Security Interest. The security interest on this financing. Blank is allowed. This is not an amount and not a second invoice.

Status is read only. It is Draft and Submitted.

Sales Invoice. Financing money stays on this Sales Invoice. This record stores no amount and posts no ledger.

## Related

Other pages for this form.

- [Registration](/autods-docs/registration)
- Sales Invoice
- [AutoDS documentation index](/autods-docs)

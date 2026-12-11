---
title: "Financing"
sitemap: 0
no_cache: 1
---

# Financing

Records the lender, the decision, and the policy for an order.

The Sales Invoice link is where financing money is invoiced.

## Prerequisites

- [Vehicle Sales Order](/autods-docs/vehicle-sales-order)
- [Financing Institution](/autods-docs/financing-institution)

## How to create Financing

1. Open the Financing list.
2. Add Financing.
3. Fill the form.
4. Save.
5. Submit.

Series is required. It is FN-.YYYY.-.

Vehicle Sales Order is required. The order must name a Vehicle Unit. That unit is not copied here.

Financing Institution is required. The lender. Down payment and proceeds stay on the Sales Invoice. This link stores no amount.

Decision. The lender's answer. Blank is allowed. Approval, Condition, and Decline are not amounts.

Policy. The cover the lender requires. Links to Insurance. This link stores no premium.

Status is read only. It is Draft and Submitted.

Sales Invoice. Financing money stays on this Sales Invoice. This record stores no amount and posts no ledger.

## Related

- Sales Invoice
- [AutoDS documentation index](/autods-docs)

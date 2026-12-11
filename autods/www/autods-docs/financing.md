---
title: "Financing"
sitemap: 0
no_cache: 1
---

# Financing

Records the lender, the decision, and the policy for an order. The Sales Invoice link is where financing money is invoiced.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Series** (required). Choices: FN-.YYYY.-.
- **Vehicle Sales Order** (required). Link to Vehicle Sales Order. The order must name a Vehicle Unit. That unit is not copied here.
- **Financing Institution** (required). Link to Financing Institution. The lender. Down payment and proceeds stay on the Sales Invoice. This link stores no amount.
- **Decision**. Choices: Approval, Condition, Decline. The lender's answer. Blank is allowed. Approval, Condition, and Decline are not amounts.
- **Policy**. Link to Insurance. The cover the lender requires. Links to Insurance. This link stores no premium.
- **Status** (read only). Choices: Draft, Submitted.
- **Sales Invoice**. Link to Sales Invoice. Financing money stays on this Sales Invoice. This record stores no amount and posts no ledger.

All forms are listed on the [AutoDS documentation index](/autods-docs).

---
title: "Repair Order"
sitemap: 0
no_cache: 1
---

# Repair Order

The workshop order. Invoice lines come from the charges table. The invoice is a Sales Invoice.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Dashboard**. Shown on the form.
- **Naming Series**. Choices: GR.#########.
- **Estimate Date**. Date.
- **Validity Date**. Date.
- **Repair Date**. Date.
- **Service Type**. Link to Service Type.
- **Repair Type**. Link to Repair Type.
- **Service Advisor**. Link to Employee.
- **Customer**. Link to Customer.
- **Vehicle Unit**. Link to Vehicle Unit.
- **Plate No**. Text.
- **Vehicle ID No**. Text.
- **Odometer**. Text.
- **Engine Number** (read only). Text.
- **Chassis Number** (read only). Text.
- **Status**. Choices: Draft, Submitted, Completed, Cancelled.
- **Expected Completion Date**. Date and time. Shop local time (system timezone)
- **Service Description**. Text.
- **Make** (read only). Link to Vehicle Make.
- **Model** (read only). Link to Vehicle Model.
- **Variant** (read only). Link to Vehicle Variant.
- **Year Model** (read only). Whole number.
- **Edition** (read only). Link to Vehicle Edition.
- **Color** (read only). Text.
- **Transmission Type** (read only). Link to Transmission Type.
- **Drive Type** (read only). Link to Drive Type.
- **Fuel Type** (read only). Link to Fuel Type.
- **Body Type** (read only). Link to Body Type.
- **Warehouse** (read only). Link to Warehouse.
- **Purchase Date** (read only). Date.
- **Purchase Price** (read only). Currency.
- **Current Cost** (read only). Currency.
- **Insurance**. Link to Customer.
- **Insurance Claim No**. Text.
- **Insurance Company**. Link to Customer.
- **Warranty**. Link to Customer.
- **Failure Date**. Date. When the failure happened. Blank is allowed.
- **Coverage**. Text. The coverage that applies. Blank is allowed.
- **Campaign**. Text. The campaign that applies. Blank is allowed.
- **Failed Part Return**. Checkbox. Checked when the failed part goes back.
- **Principal Decision**. Choices: Accepted, Partial, Rejected. Accepted, Partial, or Rejected. Blank is allowed. Partial stores no amount. This is not Status.
- **Insurance — Services** (read only). Currency.
- **Insurance — Parts** (read only). Currency.
- **Insurance — Overhead** (read only). Currency.
- **Insurance Billed Subtotal** (read only). Currency.
- **Participation Fee**. Currency.
- **Depreciation Fee**. Currency.
- **Other Fees (Customer)**. Currency.
- **Other Fees Description**. Text.
- **Customer Collectibles Total** (read only). Currency.
- **Concerns**. Table of [Repair Order Concerns](/autods-docs/repair-order-concerns).
- **diagnostics**. Table of [Repair Order Diagnostics](/autods-docs/repair-order-diagnostics).
- **Service Inspections**. Table of [Repair Order Service Inspection](/autods-docs/repair-order-service-inspection).
- **Items / Charges**. Table of [Repair Order Charges](/autods-docs/repair-order-charges).
- **Total — Service** (read only). Currency.
- **Total — Spareparts** (read only). Currency.
- **Total — Overhead** (read only). Currency.
- **Services (summary_customer_services)** (read only). Currency.
- **Spareparts (summary_customer_parts)** (read only). Currency.
- **Overhead (summary_customer_overhead)** (read only). Currency.
- **Net (summary_customer_net)** (read only). Currency.
- **Tax (allocated) (summary_customer_tax)** (read only). Currency.
- **Total (summary_customer_grand)** (read only). Currency.
- **Services (summary_insurance_services)** (read only). Currency.
- **Spareparts (summary_insurance_parts)** (read only). Currency.
- **Overhead (summary_insurance_overhead)** (read only). Currency.
- **Net (summary_insurance_net)** (read only). Currency.
- **Tax (allocated) (summary_insurance_tax)** (read only). Currency.
- **Total (summary_insurance_grand)** (read only). Currency.
- **Services (summary_warranty_services)** (read only). Currency.
- **Spareparts (summary_warranty_parts)** (read only). Currency.
- **Overhead (summary_warranty_overhead)** (read only). Currency.
- **Net (summary_warranty_net)** (read only). Currency.
- **Tax (allocated) (summary_warranty_tax)** (read only). Currency.
- **Total (summary_warranty_grand)** (read only). Currency.
- **Total — Customer (net)** (read only, hidden). Currency.
- **Total — Insurance (net)** (read only, hidden). Currency.
- **Total — Warranty (net)** (read only, hidden). Currency.
- **Company**. Link to Company.
- **Currency**. Link to Currency.
- **Exchange Rate**. Number.
- **Tax Category**. Link to Tax Category.
- **Sales Taxes and Charges Template**. Link to Sales Taxes and Charges Template.
- **Sales Taxes and Charges**. Table of Sales Taxes and Charges.
- **Net Total** (read only). Currency.
- **Customer Total Responsibility** (read only). Currency.
- **Total Taxes and Charges** (read only). Currency.
- **Grand Total** (read only). Currency.
- **Customer Bill**. Table of [RO Customer Bill](/autods-docs/ro-customer-bill).
- **Insurance Bill To**. Link to Customer.
- **Insurance Bill**. Table of [RO Insurance Bill](/autods-docs/ro-insurance-bill).
- **Photos**. Table of [Repair Order Photos](/autods-docs/repair-order-photos).
- **Service Level Agreement**. Link to Service Level Agreement.
- **sla_notes**. Text.
- **Terms and Conditions**. Link to Terms and Conditions.
- **tc_notes**. Text.
- **Service Appointment** (read only). Link to Service Appointment.
- **Repair Estimate** (read only). Link to Repair Estimate.
- **Amended From** (read only). Link to Repair Order.

All forms are listed on the [AutoDS documentation index](/autods-docs).

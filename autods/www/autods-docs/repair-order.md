---
title: "Repair Order"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Repair Order

**Repair Order is the workshop order.**

Invoice lines come from the charges table. The invoice is a Sales Invoice.

## Prerequisites

No other record is required.

## How to create Repair Order

Add the record, save it, and submit it.

1. Open the Repair Order list.
2. Add Repair Order.
3. Fill the form.
4. Save.
5. Submit.

## Dashboard

Dashboard (dashboard_html) is shown on the form.

## Details

Naming Series is GR.#########.

Estimate Date is filled on this form.

Validity Date is filled on this form.

Repair Date is filled on this form.

Next PMS Date is the next preventive-maintenance date. It is filled on this form.

Service Type names [Service Type](/autods-docs/service-type).

Repair Type names [Repair Type](/autods-docs/repair-type).

Service Advisor names Employee.

Customer names Customer.

Vehicle Unit names [Vehicle Unit](/autods-docs/vehicle-unit).

Plate No is filled on this form.

Vehicle ID No is filled on this form.

Odometer is filled on this form.

Engine Number is read only. It is filled on this form.

Chassis Number is read only. It is filled on this form.

Status is Draft, Submitted, Completed, and Cancelled.

Expected Completion Date. Shop local time (system timezone).

Service Description is filled on this form.

### Vehicle Unit Information

Make is read only. It names [Vehicle Make](/autods-docs/vehicle-make).

Model is read only. It names [Vehicle Model](/autods-docs/vehicle-model).

Variant is read only. It names [Vehicle Variant](/autods-docs/vehicle-variant).

Year Model is read only. It is filled on this form.

Edition is read only. It names [Vehicle Edition](/autods-docs/vehicle-edition).

Color is read only. It is filled on this form.

Transmission Type is read only. It names [Transmission Type](/autods-docs/transmission-type).

Drive Type is read only. It names [Drive Type](/autods-docs/drive-type).

Fuel Type is read only. It names [Fuel Type](/autods-docs/fuel-type).

Body Type is read only. It names [Body Type](/autods-docs/body-type).

Warehouse is read only. It names Warehouse.

Purchase Date is read only. It is filled on this form.

Purchase Price is read only. It is filled on this form.

Current Cost is read only. It is filled on this form.

## Insurance

### Insurance Details

Insurance names Customer.

Insurance Claim No is filled on this form.

Insurance Company names Customer.

Warranty names Customer.

Failure Date. When the failure happened. Blank is allowed.

Coverage. The coverage that applies. Blank is allowed.

Campaign. The campaign that applies. Blank is allowed.

Failed Part Return. Checked when the failed part goes back.

Principal Decision. Accepted, Partial, or Rejected. Blank is allowed. Partial stores no amount. This is not Status.

### Charges Billed to Insurance

Insurance — Services is read only. It is filled on this form.

Insurance — Parts is read only. It is filled on this form.

Insurance — Overhead is read only. It is filled on this form.

Insurance Billed Subtotal is read only. It is filled on this form.

### Customer Collectibles (Insurance Job)

Participation Fee is filled on this form.

Depreciation Fee is filled on this form.

Other Fees (Customer) is filled on this form.

Other Fees Description is filled on this form.

Customer Collectibles Total is read only. It is filled on this form.

## Concerns

### Cause and Concerns

Concerns names [Repair Order Concerns](/autods-docs/repair-order-concerns).

### Diagnostics

Diagnostics (diagnostics) names [Repair Order Diagnostics](/autods-docs/repair-order-diagnostics).

## Inspection

Service Inspections names [Repair Order Service Inspection](/autods-docs/repair-order-service-inspection).

## Items / Charges

### Services, Spareparts, and Overhead Items

Items / Charges names [Repair Order Charges](/autods-docs/repair-order-charges).

### Totals by Service Item Type

Total — Service is read only. It is filled on this form.

Total — Spareparts is read only. It is filled on this form.

Total — Overhead is read only. It is filled on this form.

### Customer Summary

Services in Customer Summary is read only. It is filled on this form.

Spareparts in Customer Summary is read only. It is filled on this form.

Overhead in Customer Summary is read only. It is filled on this form.

Net in Customer Summary is read only. It is filled on this form.

Tax (allocated) in Customer Summary is read only. It is filled on this form.

Total in Customer Summary is read only. It is filled on this form.

### Insurance Summary

Services in Insurance Summary is read only. It is filled on this form.

Spareparts in Insurance Summary is read only. It is filled on this form.

Overhead in Insurance Summary is read only. It is filled on this form.

Net in Insurance Summary is read only. It is filled on this form.

Tax (allocated) in Insurance Summary is read only. It is filled on this form.

Total in Insurance Summary is read only. It is filled on this form.

### Warranty Summary

Services in Warranty Summary is read only. It is filled on this form.

Spareparts in Warranty Summary is read only. It is filled on this form.

Overhead in Warranty Summary is read only. It is filled on this form.

Net in Warranty Summary is read only. It is filled on this form.

Tax (allocated) in Warranty Summary is read only. It is filled on this form.

Total in Warranty Summary is read only. It is filled on this form.

### Summary & Taxes

Company names Company.

Currency names Currency.

Exchange Rate is filled on this form.

Tax Category names Tax Category.

Sales Taxes and Charges Template names Sales Taxes and Charges Template.

### Sales Taxes and Charges

Sales Taxes and Charges names Sales Taxes and Charges.

### Totals

Net Total is read only. It is filled on this form.

Customer Total Responsibility is read only. It is filled on this form.

Total Taxes and Charges is read only. It is filled on this form.

Grand Total is read only. It is filled on this form.

## Billing

### Customer Billing

Customer Bill names [RO Customer Bill](/autods-docs/ro-customer-bill).

### Insurance Billing

Insurance Bill To names Customer.

Insurance Bill names [RO Insurance Bill](/autods-docs/ro-insurance-bill).

## Photos

Photos names [Repair Order Photos](/autods-docs/repair-order-photos).

## Other Information

### Service Level Agreement

Service Level Agreement in Service Level Agreement names Service Level Agreement.

Service Level Agreement (sla_notes) in Service Level Agreement is filled on this form.

### Terms and Conditions

Terms and Conditions in Terms and Conditions names Terms and Conditions.

Terms and Conditions (tc_notes) in Terms and Conditions is filled on this form.

### Links

Service Appointment is read only. It names [Service Appointment](/autods-docs/service-appointment).

Repair Estimate is read only. It names [Repair Estimate](/autods-docs/repair-estimate).

Amended From is read only. It names [Repair Order](/autods-docs/repair-order).

Total — Customer (net) is read only. It is not shown on the form.

Total — Insurance (net) is read only. It is not shown on the form.

Total — Warranty (net) is read only. It is not shown on the form.

## Related

Other pages for this form.

- [Repair Order Concerns](/autods-docs/repair-order-concerns)
- [Repair Order Diagnostics](/autods-docs/repair-order-diagnostics)
- [Repair Order Service Inspection](/autods-docs/repair-order-service-inspection)
- [Repair Order Charges](/autods-docs/repair-order-charges)
- [RO Customer Bill](/autods-docs/ro-customer-bill)
- [RO Insurance Bill](/autods-docs/ro-insurance-bill)
- [Repair Order Photos](/autods-docs/repair-order-photos)
- [Job Card](/autods-docs/job-card)
- [Gate Pass](/autods-docs/gate-pass)
- [ShopFloor Schedule](/autods-docs/shopfloor-schedule)
- [Spareparts Request](/autods-docs/spareparts-request)
- [Service Inspection](/autods-docs/service-inspection)
- [Repair Estimate](/autods-docs/repair-estimate)
- [Service Appointment](/autods-docs/service-appointment)
- [Warranty Claim](/autods-docs/warranty-claim)
- Sales Invoice
- [AutoDS documentation index](/autods-docs)

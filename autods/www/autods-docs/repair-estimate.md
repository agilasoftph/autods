---
title: "Repair Estimate"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Repair Estimate

**Repair Estimate is a workshop estimate before the repair order.**

Approval is stored by the Approve button on this document.

## Prerequisites

Create these records first.

- [Vehicle Unit](/autods-docs/vehicle-unit)

## How to create Repair Estimate

Add the record, save it, and submit it.

1. Open the Repair Estimate list.
2. Add Repair Estimate.
3. Fill the form.
4. Save.
5. Submit.

### Also on this form

Actions → Approve is on the form while the estimate is submitted and status is Submitted. Service Manager and System Manager can approve.

Create → Repair Order is on the form while the estimate is submitted, status is Submitted or Approved, and no repair order is linked. The form asks for at least one charge line before it creates the order. The new Repair Order receives the valid Concern and Diagnostic rows from this estimate.

When a repair order is linked, the form shows View → Open Repair Order.

## Dashboard

Dashboard (dashboard_html) is shown on the form.

## Details

Naming Series is RE-.#########.

Estimate Date is filled on this form.

Validity Date is filled on this form.

Service Type names [Service Type](/autods-docs/service-type).

Repair Type names [Repair Type](/autods-docs/repair-type).

Service Advisor names Employee.

Customer names Customer.

Vehicle Unit is required. It names [Vehicle Unit](/autods-docs/vehicle-unit).

Plate No is filled on this form.

Vehicle ID No is filled on this form.

Odometer is filled on this form.

Engine Number is read only. It is filled on this form.

Chassis Number is read only. It is filled on this form.

Status is read only. It is Draft, Submitted, Approved, Rejected, and Converted to RO. Submit, Approve, and Create Repair Order set it. Approved comes from the Approve button.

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

Purchase Price is read only. It is not shown on the form.

Current Cost is read only. It is not shown on the form.

## Insurance

### Insurance Details

Insurance Claim No is filled on this form.

Insurance Company names Customer.

Warranty names Customer.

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

Repair Concerns names [Repair Estimate Concerns](/autods-docs/repair-estimate-concerns).

### Diagnostics

Diagnostics names [Repair Estimate Diagnostics](/autods-docs/repair-estimate-diagnostics).

## Inspection

Service Inspections names [Repair Estimate Service Inspection](/autods-docs/repair-estimate-service-inspection).

## Charges

### Line items

Charges names [Repair Estimate Charges](/autods-docs/repair-estimate-charges).

### Totals (all lines)

Total Services is read only. It is filled on this form.

Total Spareparts is read only. It is filled on this form.

Total Overhead is read only. It is filled on this form.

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

## Photos

Photos names [Repair Estimate Photos](/autods-docs/repair-estimate-photos).

## Other Information

### Service Level Agreement

Service Level Agreement in Service Level Agreement names Service Level Agreement.

Service Level Agreement (sla_notes) in Service Level Agreement is filled on this form.

### Terms and Conditions

Terms and Conditions in Terms and Conditions names Terms and Conditions.

Terms and Conditions (tc_notes) in Terms and Conditions is filled on this form.

### Links

Service Appointment names [Service Appointment](/autods-docs/service-appointment).

Repair Order names [Repair Order](/autods-docs/repair-order).

Amended From is read only. It names [Repair Estimate](/autods-docs/repair-estimate).

Total Customer (net) is read only. It is not shown on the form.

Total Insurance (net) is read only. It is not shown on the form.

Total Warranty (net) is read only. It is not shown on the form.

## Related

Other pages for this form.

- [Repair Estimate Concerns](/autods-docs/repair-estimate-concerns)
- [Repair Estimate Diagnostics](/autods-docs/repair-estimate-diagnostics)
- [Repair Estimate Service Inspection](/autods-docs/repair-estimate-service-inspection)
- [Repair Estimate Charges](/autods-docs/repair-estimate-charges)
- [Repair Estimate Photos](/autods-docs/repair-estimate-photos)
- [Service Appointment](/autods-docs/service-appointment)
- [Repair Order](/autods-docs/repair-order)
- [AutoDS documentation index](/autods-docs)

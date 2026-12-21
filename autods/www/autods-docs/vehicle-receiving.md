---
title: "Vehicle Receiving"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Vehicle Receiving

**Vehicle Receiving is for receipt of a unit from a supplier.**

This form names the Journal Entry and the Vehicle Cost Ledger row when those exist. The supplier bill stays on the buying documents.

## Prerequisites

Create these records first.

- Supplier
- Company
- Item

## How to create Vehicle Receiving

Add the record, save it, and submit it.

1. Open the Vehicle Receiving list.
2. Add Vehicle Receiving.
3. Fill the form.
4. Save.
5. Submit.

## Fields

Naming Series is required. It is VRC-.YYYY.-.

Supplier is required. It names Supplier.

Supplier Name is read only. It is filled on this form.

Purchase Order names Purchase Order.

Posting Date is required. It is filled on this form.

Posting Time is filled on this form.

Company is required. It names Company.

Status is read only. It is Draft, Received, and Cancelled.

## Vehicle

Vehicle Unit (VIN/Serial). Leave blank to auto-create a Dealership-owned unit for this Company from the chassis/VIN.

Vehicle Item is required. It names Item.

Item Name is read only. It is filled on this form.

Chassis Number / VIN is required. It is filled on this form.

Engine Number is filled on this form.

Make names [Vehicle Make](/autods-docs/vehicle-make).

Model names [Vehicle Model](/autods-docs/vehicle-model).

Variant names [Vehicle Variant](/autods-docs/vehicle-variant).

Year Model is filled on this form.

Edition names [Vehicle Edition](/autods-docs/vehicle-edition).

Color is filled on this form.

## Specifications

Transmission Type names [Transmission Type](/autods-docs/transmission-type).

Drive Type names [Drive Type](/autods-docs/drive-type).

Fuel Type names [Fuel Type](/autods-docs/fuel-type).

Body Type names [Body Type](/autods-docs/body-type).

## Cost

Received Qty is read only. It is filled on this form.

Base Cost is required. It is filled on this form.

Freight is filled on this form.

Other Landed Cost is filled on this form.

Total Cost is read only. It is filled on this form.

Currency names Currency.

Exchange Rate is filled on this form.

## Accounting

Vehicle Inventory Account names Account.

Stock Received But Not Billed names Account.

Cost Center names Cost Center.

Supplier (Creditors) Account names Account.

## Warehouse / Notes

Display Warehouse. Display-only physical location. Stock movements are not posted to ERPNext Stock Ledger.

Remarks is filled on this form.

## Linked Documents

Journal Entry is read only. It names Journal Entry.

Vehicle Cost Ledger Entry is read only. It names [Vehicle Cost Ledger](/autods-docs/vehicle-cost-ledger).

Amended From is read only. It names [Vehicle Receiving](/autods-docs/vehicle-receiving).

## Related

Other pages for this form.

- [Vehicle Unit](/autods-docs/vehicle-unit)
- [Vehicle Cost Ledger](/autods-docs/vehicle-cost-ledger)
- [AutoDS documentation index](/autods-docs)

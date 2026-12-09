---
description: Use at the start of every AutoDS panel round for modules, doctypes, statuses, desk screens, and the quality bar.
---

# AutoDS domain

AutoDS is a Frappe app for automotive dealers. Modules in `autods/modules.txt`: AutoDS, Vehicle Sales, Service, Spareparts, Sales and Pricing.

The canonical vehicle record is the Vehicle Sales Vehicle Unit. `autods/autods/doctype/vehicle_unit` is a duplicate stub. Do not extend it.

## Vehicle Sales

Quotation to delivery uses Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, and Sales Invoice. Vehicle Receiving posts a purchased unit. Standard Quotation, Sales Order, Delivery Note, and Purchase Receipt reject vehicle items while `Vehicle Sales Settings.block_vehicle_items_in_standard_flow` is on. Submitting a Vehicle Delivery Note marks the Vehicle Unit Sold.

Vehicle items are non-stock Items (`custom_vehicle_item`). Cost is kept on Vehicle Cost Ledger, with an optional Journal Entry. It is not a Stock Ledger serial balance.

Vehicle Unit status options: Available, Reserved, Sold, In Service.

Key doctypes: Vehicle Sales Quote, Vehicle Sales Order, Vehicle Unit, Vehicle Receiving, Vehicle Delivery Note, Vehicle Cost Ledger, Vehicle Variant.

Current flow: `docs/project/BUSINESS_PROCESS_FLOWS.md`. `docs/vehicle-sales-quotation-to-delivery-flow.md` is an earlier design and is not the implementation.

## Service

The desk path runs through Service Appointment, Repair Estimate, Repair Order, and Job Card. Repair Estimate and Repair Order both use status options Draft, Submitted, Approved, Rejected, and Converted to RO.

Related doctypes: Repair Order Charges, Service Inspection, Gate Pass, Job Card, ShopFloor Schedule. RO Customer Bill and RO Insurance Bill are still on the form and are not the invoice source. The invoice source is Repair Order Charges.

Service advisor and job card dashboards: `docs/ro_dashboard_css_style_guide.md`. Styles live in `autods/public/js/repair_service_dashboard.js` (`.autods-sa`) and `autods/public/js/job_card_dashboard.js` (`.autods-jc-dash`).

## Spareparts

Parts Compatibility links a part to a vehicle. Parts Supersession has original part, superseded part, supersession type, two-way flag, and status Active or Inactive.

## Quality bar

- pre-commit: ruff, eslint, prettier, pyupgrade
- GitHub Actions: unit tests on pushes to `develop`
- Pull requests: Frappe Semgrep rules and pip-audit

## Design rule

A proposal names the module, the doctype, and the status option it changes. A new doctype or status is marked new. Leave ERPNext stock and accounts behavior in place unless the brief asks to change it.

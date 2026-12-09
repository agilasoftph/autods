---
description: Use at the start of every AutoDS panel round for modules, doctypes, statuses, desk screens, and the quality bar.
---

# AutoDS domain

AutoDS is a Frappe app for automotive dealers. Modules in `autods/modules.txt`: AutoDS, Vehicle Sales, Service, Spareparts.

## Vehicle Sales

Quotation to delivery uses ERPNext Quotation, Sales Order, Delivery Note, and Sales Invoice, with Vehicle Sales fields. The specific Vehicle Unit is chosen when the Delivery Note sets the serial number. On submit, that Vehicle Unit is marked Sold.

Vehicle Unit status options: Available, Reserved, Sold, In Service.

Key doctypes: Vehicle Sales Quote, Vehicle Sales Order, Vehicle Unit, Vehicle Receiving, Vehicle Variant.

Flow write-up: `docs/vehicle-sales-quotation-to-delivery-flow.md`.

## Service

The desk path runs through Service Appointment, Repair Estimate, Repair Order, and Job Card. Repair Estimate and Repair Order both use status options Draft, Submitted, Approved, Rejected, and Converted to RO.

Related doctypes: Repair Order Concern, Repair Order Service, Repair Order Sparepart, Service Inspection, Gate Pass, RO Customer Bill, RO Insurance Bill.

Service advisor and job card dashboards: `docs/ro_dashboard_css_style_guide.md`. Styles live in `autods/public/js/repair_service_dashboard.js` (`.autods-sa`) and `autods/public/js/job_card_dashboard.js` (`.autods-jc-dash`).

## Spareparts

Parts Compatibility links a part to a vehicle. Parts Supersession has original part, superseded part, supersession type, two-way flag, and status Active or Inactive.

## Quality bar

- pre-commit: ruff, eslint, prettier, pyupgrade
- GitHub Actions: unit tests on pushes to `develop`
- Pull requests: Frappe Semgrep rules and pip-audit

## Design rule

A proposal names the module, the doctype, and the status option it changes. A new doctype or status is marked new. Leave ERPNext stock and accounts behavior in place unless the brief asks to change it.

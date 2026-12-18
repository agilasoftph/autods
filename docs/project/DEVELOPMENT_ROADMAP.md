# Development roadmap

Phases follow the mandate. Dates are not estimates. A phase starts when the previous phase's critical and high defects are closed or explicitly deferred in the decision log.

## Phase 0 — Assessment

Done in this cycle as documentation plus the reversible corrections in `RELEASE_NOTES.md`.

Exit: architecture decisions recorded, duplicate Vehicle Unit left in place, no ledger rewrite.

## Phase 1 — Core operations

Goal: a dealership can receive a vehicle, quote it, reserve it, invoice it, deliver it, and repair it, with reports that match those documents.

Included:

- Administration settings already present, plus company account checks that fail clearly when missing
- Vehicle Unit identity cleanup that does not require the destructive migration
- CRM stays on ERPNext, with the lead-to-quote path actually on the form
- Vehicle sales statuses and the delivery-cancel rule
- Inventory status left as the current Select until ownership and condition are specified
- Procurement posting rule agreed with finance before any Journal Entry change
- Workshop: estimate approval, repair-order status, Material Request submit or a documented manual step
- Parts: the supersession master rejects an invalid chain (ADR-094) and is still not applied on a selling or stock document; compatibility stays
- Financial integration repairs listed as high in the risk register
- Permissions for sales and service roles, after the matrix is approved
- Reports and the three workspaces only

Excluded: warranty claim, financing application, trade-in, portal, manufacturer API.

## Phase 2 — Full dealership

Warranty and recall, finance and insurance transactions, used vehicles, principal targets, customer reminders, and the management reports whose formulas are marked measurable. New DocTypes only after the business process in this folder is updated.

## Phase 3 — Digital channels

Customer portal, online reservation, online booking, and external integrations. Each integration is idempotent and stores its own credentials in site config, not in the app.

## Phase 4 — Intelligence

Forecasting, retention, and document extraction. None of it starts while Phase 1 financial defects are open.

## Version support

Before Phase 1 feature work, pin the Frappe and ERPNext branches CI installs. The app cannot claim compatibility with an unpinned `bench init`.

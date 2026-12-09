# Release notes

## Phase 0 assessment — 9 December 2026 (Asia/Manila)

This is not a dealership release. It is the assessment baseline and a small set of reversible corrections.

### Documentation

`docs/project/` holds the charter, architecture, gap analysis, process flows, data model, DocType dictionary, financial notes, permissions, backlog, test plan, and this cycle's quality and risk records. `AGENTS.md` and `.cursor/rules/autods-architecture.mdc` point later sessions at those decisions.

### Corrections

- Vehicle Sales Summary, Vehicle Sales Trend, and Vehicle Sales by Make Model count a sold unit delivered on a Vehicle Delivery Note, and still count a legacy Delivery Note.
- Vehicle Sales Order billing status sums Sales Invoices linked by `vehicle_sales_order`. It no longer treats an ERPNext Sales Order line as a vehicle order.
- Vehicle Sales workspace shortcuts and the sidebar open Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, and Vehicle Receiving. Sales Invoice stays.
- `modules.txt` includes Sales and Pricing, so those four DocTypes sync on migrate.
- Service Appointment grants System Manager the same rights Service User already had.
- Vehicle Sales Settings, Spareparts Settings, and Sales and Pricing Settings use the DocType field `issingle`.
- The Cursor design agent and the panel domain skill describe the vehicle documents the code uses. The older flow write-up is marked superseded and kept.
- The legacy Vehicle Unit controller now says not to extend it. The file is not deleted.

### Not in this release

Warranty, finance applications, trade-in, portals, manufacturer integrations, role redesign, and any patch that drops tables or rewrites submitted invoices.

### Upgrade note

`bench migrate` will import the Sales and Pricing DocTypes and refresh the standard workspace. Take a database backup first. No patch in `patches.txt` was added.

# Agent roles

Phase 0 review of `origin/develop` at `b1dda31`, 9 December 2026 (Asia/Manila). Each role inspected the repository. None of them changed application code in this cycle.

The Cursor council in `.cursor/agents/` (`design`, `experience`, `quality`, `develop`) is a smaller implementation council. It is governed by `.cursor/rules/autods-council.mdc`. The eleven roles below are the Phase 0 review panel. They are not new subagents.

## Chairperson / Chief Product Architect

**Mandate:** One product story, one vehicle, ERPNext as the system of record for money and parts quantity. Protect Phase 0 from feature work.

**Findings:** The app already runs a vehicle sale and a workshop. It is not yet the twelve-area platform. `docs/project/` already holds an accepted Phase 0 set and twelve decisions (ADR-001 through ADR-012). This folder is a second inspection of the same tree, placed at `docs/autods/` because this assignment named that path. ADR-P0R-010 names `docs/autods/` as the set `AGENTS.md` and the always-apply rule cite. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`.

**Action this cycle:** Documentation only.

## Automotive Industry and Business Process Specialist

**Mandate:** Describe the dealership processes the code can execute, and the processes with no document.

**Findings:** New-unit flow is Purchase Order (`is_vehicle_po`) → Vehicle Receiving → Vehicle Unit → Vehicle Sales Quote → Vehicle Sales Order → Vehicle Delivery Note, with revenue on Sales Invoice. Workshop flow is Service Appointment → Repair Estimate → Repair Order → Job Card, with Gate Pass and ShopFloor Schedule beside it. Parts quantity is ERPNext stock. Bill types Customer, Insurance, and Warranty exist on Repair Order Charges. No DocType was found for test drive, LTO / OR / CR, trade-in appraisal, warranty claim submission, financing application, principal target, or a customer booking portal. Flows: [BUSINESS_PROCESS_FLOWS.md](BUSINESS_PROCESS_FLOWS.md).

## UX / UI Designer

**Mandate:** Desk navigation, form status language, and any customer-facing surface.

**Findings:** Workspaces and sidebars exist for Vehicle Sales, Service, and Spareparts. Vehicle Sales links open Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, Vehicle Receiving, and Sales Invoice (`autods/vehicle_sales/workspace/vehicle_sales/vehicle_sales.json` and `workspace_sidebar/vehicle_sales.json`). Repair Order and Repair Estimate share the status list Draft, Submitted, Approved, Rejected, Converted to RO. The Open Repair Orders report filters `Completed` and `Cancelled` and offers Draft, In Progress, and Paint in its client filter. `autods/public/customer_portal.html` is a static page titled “CElectro — Customer Portal”. `hooks.py` does not route it. No Print Format JSON was found. Standards: [UX_DESIGN_STANDARDS.md](UX_DESIGN_STANDARDS.md).

## Solution and Data Architect

**Mandate:** Modules, identity, and extension points.

**Findings:** 95 DocTypes across five modules. Canonical vehicle is Vehicle Sales **Vehicle Unit**, autoname `field:code`. Receiving copies `chassis_number` into `code` (`autods/vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.py`). Plate, engine, and chassis uniqueness is enforced in the controller, case-insensitive, and is not a database unique flag. A second Vehicle Unit lives at `autods/autods/doctype/vehicle_unit` with an empty controller. Operational vehicle items are ERPNext Item with `custom_vehicle_item`. A separate DocType named Vehicle Item also exists. Service BOM’s vehicle field links to Item, filtered by that check. No Branch field was found on the vehicle sale. Company is on the transactions, and Vehicle Sales Company Settings holds per-company accounts. Model: [DATA_MODEL.md](DATA_MODEL.md).

## Backend Developer

**Mandate:** Controllers, hooks, patches, whitelisted methods.

**Findings:** `autods/hooks.py` overrides Stock Entry, blocks vehicle items on Quotation, Sales Order, Delivery Note, and Purchase Receipt, flags Purchase Order, and links Sales Invoice through `si_integration.py`. `after_install` and `after_migrate` call `autods.vehicle_sales.setup`. Four patch modules sit on disk and are absent from `autods/patches.txt`: `add_repair_order_to_stock_entry`, `add_spareparts_request_to_material_request`, `add_vehicle_unit_to_delivery_note_and_sales_invoice`, `migrate_body_repair_order_to_repair_order`. Job Card `create_material_request` calls `insert()` and submits when the caller may submit Material Request (`job_card.py`). Vehicle Delivery Note cancel sets the unit status to Reserved when the delivery link matches. Whitelist inventory: [API_SPECIFICATIONS.md](API_SPECIFICATIONS.md).

## Frontend Developer

**Mandate:** Client scripts and workspace content.

**Findings:** `doctype_js` in `hooks.py` loads scripts for Job Card, Repair Estimate, Repair Order, Service Template, Service Appointment, Opportunity, Customer, and Prospect. Shared scripts live under `autods/public/js/` (`charges_overview.js`, `job_card_dashboard.js`, `job_card_plan_from_repair_order.js`, `repair_service_dashboard.js`, `service_datetime.js`, plus CRM quote launchers). Desk icons exist for service, spareparts, and vehicle sales. This cycle did not open a browser. The forms were read as JSON and JS only.

## Finance and ERP Integration Specialist

**Mandate:** Where money is posted, and where a second ledger could appear.

**Findings:** Vehicle Receiving can debit a vehicle inventory account and credit Stock Received But Not Billed via Journal Entry when `auto_post_je` is on. Vehicle Delivery Note can debit COGS and credit vehicle inventory for `current_cost`. Sales Invoice is the revenue document. `si_integration.py` turns stock update off for a vehicle sale. Vehicle Cost Ledger is a subledger (cost types include Base, Freight, Landed Cost, Accessory, Installation, Adjustment, COGS, Opening) and stores a Journal Entry link. `add_cost_to_vehicle_serial.py` reads Stock Ledger Entry and builds a Stock Reconciliation, which disagrees with the non-stock rule in `validators.py`. Repair Order `grand_total` is computed from `charges`. `table_wlxj` (RO Customer Bill) and `insurance_bills` are still amount-calculated beside that. Purchase Invoice and Payment Entry are not hooked. Detail: [FINANCIAL_INTEGRATION.md](FINANCIAL_INTEGRATION.md).

## QA / QC

**Mandate:** Tests that exist, and results this cycle may claim.

**Findings:** Static count of `assert` in `test_*.py`: meaningful assertions exist for stock entry override, job card, repair estimate, repair order, service appointment, charge rows, gate pass utils, job card planning, repair invoice, repair type query, vehicle schedule, parts compatibility, Vehicle Sales Vehicle Unit, and `test_sales_reporting.py`. Many DocType tests are empty `FrappeTestCase` subclasses (0 assertions), including the stub Vehicle Unit, VINCheck, Insurance, and Financing Institution. `autods/functionality_test.py` checks metadata. **No test was executed in this cycle.** Register: [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md).

## Security, Risk and Compliance

**Mandate:** Permissions, personal data, and whitelisted side effects.

**Findings:** Permission rows name System Manager, Sales User, Stock User, Accounts User, Accounts Manager, Service User, and Service Manager. Service User and Service Manager appear only as permission labels. No Role JSON and no `add_role` call were found, so a fresh site does not receive those roles from this app. Sales User can read the quote, order, and delivery note. Vehicle Unit permission is System Manager only. `user_data_fields` in `hooks.py` is the commented template. `add_cost_to_vehicle_serial` is whitelisted and the file has no `has_permission` call. Several financial inserts use `ignore_permissions`. Matrix: [ROLE_PERMISSION_MATRIX.md](ROLE_PERMISSION_MATRIX.md). Risks: [RISK_REGISTER.md](RISK_REGISTER.md).

## DevOps and Performance

**Mandate:** Version, CI, patches, and install hooks.

**Findings:** `pyproject.toml` requires Python `>=3.10` and comments `# "frappe~=15.0.0"`. Dependencies are not pinned. `.github/workflows/ci.yml` runs `bench init` with no Frappe or ERPNext branch, then installs the app and `bench run-tests --app autods`. `autods/patches.txt` links the Frappe v14 migration document in a comment. Pyright `extraPaths` expects sibling checkouts of `frappe`, `erpnext`, and `autods_ai`. `service/fixtures.txt` lists Workspace, Workspace Sidebar, and Desktop Icon, and `hooks.py` does not set `fixtures`. No scheduler events are enabled.

## Technical Documentation

**Mandate:** Where a reader should start, and which older pages disagree with the code.

**Findings:** `docs/autods/` is the set `AGENTS.md` and `.cursor/rules/autods-architecture.mdc` cite (ADR-P0R-010). `docs/project/` (22 files) was committed in `b1dda31` (“Record the AutoDS Phase 0 assessment and align the vehicle sale path”). ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`. `docs/vehicle-sales-quotation-to-delivery-flow.md` describes an earlier standard-document flow. `docs/version-naming.md` defines release codenames (Asphalt, Blaze, and the rest) and is a naming policy, not an implemented version. `docs/ro_dashboard_css_style_guide.md` and `docs/release-web-page-blaze-v2.md` are page notes. This folder follows that markdown style (heading, date, tables, repo paths) and records the path choice in the decision log.

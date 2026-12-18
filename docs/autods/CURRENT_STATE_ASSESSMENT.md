# Current state assessment

**Tree:** `origin/develop` at `b1dda31e92ada320583ef8613fc27419234ab6e8` (9 December 2026, Asia/Manila).  
**Method:** File inspection. No site database was attached. No migrate was run. No test was executed. Installed-site customizations that are not in this repository are outside this assessment.

A previous Phase 0 set already lives in `docs/project/` and was merged in the same commit, together with code corrections (sales report queries, billing SQL, vehicle-sales navigation, Sales and Pricing in `modules.txt`, Service Appointment’s System Manager row, `issingle` on three settings). This document describes the tree after those corrections. It does not repeat them as new work.

## Repository

Frappe app `autods` at the repository root. Python package layout:

| Path | Role |
|---|---|
| `autods/hooks.py` | App hooks |
| `autods/modules.txt` | Module list |
| `autods/patches.txt` | Migrate patches |
| `autods/vehicle_sales/` | Vehicle documents, validators, sales invoice integration, setup |
| `autods/service/` | Workshop documents, invoice builder, planning |
| `autods/spareparts/` | Compatibility and supersession |
| `autods/sales_and_pricing/` | Insurance company, pricing strategy, settings |
| `autods/autods/doctype/` | Shared masters, including the stub Vehicle Unit |
| `autods/autods/custom/` | Exported customizations for ERPNext DocTypes |
| `autods/crm/` | Lead and gravatar helpers |
| `autods/overrides/` | Stock Entry class override and Material Request mapper |
| `autods/patches/` | Patch modules |
| `autods/public/` | Desk JS, CSS, icons, and `customer_portal.html` |
| `autods-panel/` | Separate Agent SDK bot |
| `.cursor/` | Council agents and rules |
| `docs/project/` | Earlier set. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`. |
| `docs/autods/` | This reassessment. The cited set. |

Git at the start of this cycle: local `develop` was three commits behind `origin/develop` (`6ba78cb` versus `b1dda31`). The working tree was clean. This branch is `cursor/phase-0-architecture-assessment-c160`, created from `origin/develop`.

## Versions

`pyproject.toml` sets `requires-python = ">=3.10"` and leaves Frappe commented (`frappe~=15.0.0`). Bench is expected to supply Frappe and ERPNext. CI (`.github/workflows/ci.yml`) does not pass a branch to `bench init`. `patches.txt` comments the Frappe v14 migration URL. The supported Frappe and ERPNext version is **unpinned** in this repository. Pyright expects `../frappe`, `../erpnext`, and `../autods_ai`.

## Modules

`autods/modules.txt`:

1. AutoDS
2. Vehicle Sales
3. Service
4. Spareparts
5. Sales and Pricing

DocType counts from JSON: Service 49, Vehicle Sales 22, AutoDS 17, Sales and Pricing 4, Spareparts 3. Total 95, of which 43 are child tables, 4 are Single, and 10 are submittable. Catalog: [DOCTYPE_DICTIONARY.md](DOCTYPE_DICTIONARY.md).

## Vehicle sales (present)

Documents with controllers that do work:

- **Vehicle Unit** (`autods/vehicle_sales/doctype/vehicle_unit`). Status Available, Reserved, Sold, In Service. `current_cost` is derived from submitted Vehicle Cost Ledger rows. Plate, engine, and chassis are unique when filled (`vehicle_unit.py`).
- **Vehicle Sales Quote**, series `VSQ-.YYYY.-`. Requires `vehicle_unit`. Status Draft, Open, Ordered, Lost, Cancelled, Expired. Mappers from Opportunity, Lead, Prospect, and Customer, plus `make_sales_order`.
- **Vehicle Sales Order**, series `VSO-.YYYY.-`. Submit reserves an Available unit. Cancel releases Reserved back to Available. `update_billing_status` sums submitted Sales Invoices with `vehicle_sales_order = this order` via `autods/vehicle_sales/sales_reporting.py`.
- **Vehicle Receiving**, series `VRC-.YYYY.-`. Requires an Item with `custom_vehicle_item`. Sets `code` from `chassis_number` when it creates the unit. Posts a Vehicle Cost Ledger Base row. Optional Journal Entry: debit vehicle inventory, credit stock received but not billed.
- **Vehicle Delivery Note**, series `VDN-.YYYY.-`. Submit sets the unit Sold and writes a COGS cost-ledger row. Optional Journal Entry: debit COGS, credit vehicle inventory. Cancel sets status Reserved when `vehicle_delivery_note` still points at the cancelled document (`_unlink_from_vehicle_unit`).
- **Vehicle Cost Ledger**, series `VCL-.YYYY.-`. Submittable. Accounts User and System Manager.
- Masters: Vehicle Make, Model, Variant, Edition, Accessory, Delivery Checklist Item.
- **Vehicle Sales Settings** (`issingle` 1) with child **Vehicle Sales Company Settings** (warehouse, cost center, inventory, COGS, stock-received-not-billed, supplier account).

`autods/vehicle_sales/validators.py` rejects a vehicle Item that maintains stock or uses batches. It rejects that Item on Quotation, Sales Order, Delivery Note, and Purchase Receipt while `block_vehicle_items_in_standard_flow` is on (default in `setup.py`). Purchase Orders are flagged `is_vehicle_po`.

`autods/vehicle_sales/si_integration.py` copies vehicle links onto Sales Invoice and forces `update_stock` off for a vehicle sale.

Sales reports `vehicle_sales_summary`, `vehicle_sales_trend`, and `vehicle_sales_by_make_model` use `sales_reporting.SOLD_UNIT_FROM`, which joins Vehicle Delivery Note and still left-joins legacy Delivery Note.

## Service (present)

Submittable: Service Appointment (`SA-.#########`), Repair Estimate (`RE-.#########`), Repair Order (`GR.#########`), Job Card (`JC.#########`), ShopFloor Schedule (`SFS.#########`).

Also present: Gate Pass (`GP.#########`, not submittable), Service Inspection, Service Template, Spareparts Request, Work Area, technician masters, inspection masters.

Repair Order and Repair Estimate status options are Draft, Submitted, Approved, Rejected, Converted to RO. Job Card status options are Open, Work In Progress, On Hold, Completed, Cancelled.

`autods/service/repair_order_invoice.py` builds one Sales Invoice per payer from `charges` (bill types Customer, Insurance, Warranty). Insurance and warranty parties on the repair header are Links to Customer. Customer custom fields `custom_is_insurance` and `custom_is_warranty` are exported in `autods/autods/custom/customer.json`.

`RepairOrder.calculate_totals` sums `charges`. The same validate path still computes amounts on `table_wlxj` (RO Customer Bill) and `insurance_bills` (RO Insurance Bill). Legacy child DocTypes remain on disk: Repair Order Services, Repair Order Spareparts, Repair Order Overhead, and the estimate equivalents.

Job Card can create a Material Request of type Material Issue and submits it when the caller has submit permission. Stock Entry is overridden so a service Job Card issues parts instead of following manufacturing job-card checks (`autods/overrides/stock_entry.py`). The override copies `repair_order` when the attribute exists.

Open Repair Orders (`autods/service/report/open_repair_orders/open_repair_orders.py`) keeps rows whose status is outside `Completed` and `Cancelled`. Those two values are not options on Repair Order. The report’s JS filter offers Draft, In Progress, and Paint.

## Parts (present)

**Parts Compatibility** validates and is queried by `autods/spareparts/compatibility.py` (`get_compatible_parts`, `is_part_compatible`). **Parts Supersession** is a master (Active / Inactive, types Direct Replacement, Upgrade, Downgrade, Alternative). Save rejects the same item on both sides and a cycle of active one-way direct replacements (ADR-094). The Spareparts workspace links Item, Material Request, Stock Entry, Purchase Receipt, Stock Reconciliation, and the standard selling chain (Quotation through Sales Invoice) for counter sales.

No kit, bin minimum, or backorder DocType was found.

## CRM (present as hooks)

No CRM DocType in this app. `autods/crm/lead.py` overrides `erpnext.crm.doctype.lead.lead.make_opportunity`. `lead_image.py` clears Gravatar image URLs on Lead and CRM Lead. Client scripts on Opportunity, Customer, and Prospect call into vehicle quote creation.

## Sales and pricing (present, loosely connected)

Insurance Company, Insurance Types Offered, Pricing Strategy, Sales and Pricing Settings. Pricing Strategy has a Table field whose options are `Pricing Rule`. ERPNext’s Pricing Rule is a parent document. A Table field needs a child DocType. This assessment did not migrate a site, so the install outcome is unobserved. The vehicle sale does not call Pricing Strategy.

AutoDS module also has **Insurance** (code, name) and **Financing Institution** (code, name). Repair billing does not link to those DocTypes. It links to Customer.

## Shared masters and stubs

Under `autods/autods/doctype/`: Body Type, Drive Type, Fuel Type, Transmission Type, Repair Type, Repair Diagnostic, Inspection Item Category, Service BOM, Service BOO, Service Job Card Operation, Vehicle Item, VINCheck, and the stub Vehicle Unit.

Service BOM’s `vehicle_item` field links to Item with filter `custom_vehicle_item = 1`, not to the Vehicle Item DocType. VINCheck stores vin, make, model, notice code, and notice message. Its controller is the default Document class. `test_vincheck.py` has no assertions.

`autods/public/customer_portal.html` is standalone HTML. It is not included from `hooks.py`.

## Hooks, custom fields, accounting dimensions

Custom fields created in code by `autods/vehicle_sales/setup.py`:

- Item.`custom_vehicle_item`
- Sales Invoice: `custom_vehicle_sales`, `vehicle_unit`, `vehicle_sales_order`, `vehicle_delivery_note`
- Purchase Order: `is_vehicle_po`, `vehicle_receiving_status`

Exported JSON under `autods/autods/custom/` also covers Customer, Item (service flags and standard hours), Quotation, Sales Order, Delivery Note, Sales Invoice (`custom_repair_bill_type`), Packed Item, and Item Barcode.

Registered patches include accounting dimensions for Vehicle Unit and Repair Order, legacy repair-module cleanup, charge-table migration, and a vehicle cost-ledger backfill. See [MIGRATION_PLAN.md](MIGRATION_PLAN.md) for the file-versus-`patches.txt` gap.

`hooks.py` sets `override_doctype_class` for Stock Entry and `override_whitelisted_methods` for Lead.`make_opportunity` and Material Request.`make_stock_entry`. `permission_query_conditions` and `has_permission` are comments. No scheduler is enabled.

## Workspaces, reports, fixtures, workflows

Workspaces: Vehicle Sales, Service, Spareparts, plus desktop icons and number cards. Service has dashboard charts. Script report JSON files: 14 under Service, 13 under Spareparts, 12 under Vehicle Sales (counted from `report/*/*.json`).

`autods/service/fixtures.txt` names Workspace, Workspace Sidebar, and Desktop Icon. `hooks.py` has no `fixtures` list, so that file is not an active export hook.

No Workflow, Print Format, Notification, or Web Form JSON was found.

## Permissions and naming

Roles named on DocType permissions: System Manager, Sales User, Stock User, Accounts User, Accounts Manager, Service User, Service Manager. The last two are not defined in this repository. Detail: [ROLE_PERMISSION_MATRIX.md](ROLE_PERMISSION_MATRIX.md).

Series prefixes still show the old repair naming on Repair Order (`GR.#########`). Vehicle documents use `VSQ`, `VSO`, `VDN`, `VRC`, and `VCL` with `-.YYYY.-`.

## Tests and docs

Assertion-bearing tests are listed in [TEST_PLAN.md](TEST_PLAN.md). Empty scaffold tests are common under `autods/autods/doctype/*/test_*.py`. This cycle records the file inspection and does not record a run.

Older narrative docs remain: `docs/vehicle-sales-quotation-to-delivery-flow.md`, `docs/version-naming.md`, `docs/ro_dashboard_css_style_guide.md`, `docs/general_repair_repair_removal_analysis.md`, `docs/release-web-page-blaze-v2.md`, and `autods/docs/functionality_test_results.md`.

## Classification snapshot

| Component | Class |
|---|---|
| Vehicle Sales quote, order, receiving, delivery, cost ledger | ENHANCE |
| Vehicle Sales Vehicle Unit | RETAIN |
| AutoDS stub Vehicle Unit | DEPRECATE |
| Service appointment through gate pass | ENHANCE |
| Legacy repair charge child tables and RO Customer Bill / RO Insurance Bill | DEPRECATE |
| Parts Compatibility | RETAIN |
| Parts Supersession | ENHANCE |
| CRM hooks on ERPNext Lead, Opportunity, Customer, Prospect | ENHANCE |
| Sales and Pricing DocTypes | ENHANCE |
| AutoDS Insurance and Financing Institution shells | REFACTOR |
| Vehicle Item DocType beside Item.`custom_vehicle_item` | REFACTOR |
| `add_cost_to_vehicle_serial.py` | REFACTOR |
| Standard Quotation / Sales Order / Delivery Note / Purchase Receipt for vehicle items | DEPRECATE (blocked while the settings flag is on) |
| Warranty claim, trade-in, principal target, customer channel, registration | CREATE |
| VINCheck | ENHANCE (shell for a later recall notice) |

Full gap table: [GAP_ANALYSIS.md](GAP_ANALYSIS.md).

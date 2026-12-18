# Current state assessment

**Branch assessed:** `origin/develop` at `86bf3d4` (Add a Cursor council of AutoDS specialists), plus the Phase 0 corrections in this cycle.  
**Date:** 9 December 2026 (Asia/Manila)  
**Method:** File inspection of the app. No site database was attached, so installed-site customizations outside this repository were not visible.

## Repository

Frappe app `autods`, MIT license, Python `>=3.10`. `pyproject.toml` comments `frappe~=15.0.0` and does not depend on it. Bench installs Frappe. CI (`.github/workflows/ci.yml`) runs `bench init` with no Frappe or ERPNext branch, then `bench run-tests --app autods`. `autods/patches.txt` still links the Frappe v14 migration document. The supported Frappe and ERPNext version is therefore **not pinned**. Pyright expects sibling checkouts of `frappe`, `erpnext`, and `autods_ai`.

`autods/modules.txt` after this cycle:

- AutoDS
- Vehicle Sales
- Service
- Spareparts
- Sales and Pricing

Sales and Pricing was on disk and absent from `modules.txt`, so a fresh install did not sync Insurance Company, Insurance Types Offered, Pricing Strategy, or Sales and Pricing Settings. `autods/functionality_test.py` already recommended adding it.

There are **95** DocType JSON files. The catalog is `DOCTYPE_DICTIONARY.md`.

Git at the start of this cycle was clean on local `develop`, which was two commits behind `origin/develop`. Those commits added the Cursor council and `autods-panel/`. No uncommitted user work was present to preserve.

## What already works

### Vehicle sales

Implemented documents: Vehicle Make, Model, Variant, Edition, Accessory, Vehicle Unit, Vehicle Sales Quote, Vehicle Sales Order, Vehicle Receiving, Vehicle Delivery Note, Vehicle Cost Ledger, and per-company settings.

`autods/vehicle_sales/validators.py` requires a vehicle Item to be non-stock and not batched. It blocks that item on Quotation, Sales Order, Delivery Note, and Purchase Receipt when the settings flag is on (the default in `setup.py`). Purchase Orders are flagged `is_vehicle_po`. Receiving creates the unit and a Vehicle Cost Ledger base row, and can post a Journal Entry. Delivery marks the unit Sold, writes COGS to the cost ledger, and can post a Journal Entry. Sales Invoice hooks in `si_integration.py` link the unit and the order and force `update_stock` off for a vehicle sale.

A submitted Vehicle Sales Order sets the unit to Reserved when it was Available.

### Service

Service Appointment, Repair Estimate, Repair Order, Job Card, Gate Pass, ShopFloor Schedule, inspections, templates, and a charges table (Service, Spareparts, Overhead, billed to Customer, Insurance, or Warranty). Repair Order can build one Sales Invoice per payer (`repair_order_invoice.py`). Job Card can create a Material Request of type Material Issue. Stock Entry is overridden so a service job card issues parts instead of going through manufacturing job-card logic.

### Parts

Parts Compatibility has a matching engine (`autods/spareparts/compatibility.py`) and reports. Parts Supersession rejects the same item on both sides and a cycle of active one-way direct replacements (ADR-094). Counter sales use ERPNext Quotation, Sales Order, Delivery Note, and Sales Invoice from the Spareparts workspace. There is no parts-kit, min-max, or backorder DocType.

### CRM

No CRM DocTypes. `autods/crm/lead.py` sets the contact on ERPNext Opportunity. Gravatar images are cleared on Lead and CRM Lead. Opportunity, Customer, and Prospect client scripts create a Vehicle Sales Quote.

### Cross-cutting

Accounting dimensions Vehicle Unit and Repair Order are added by patches. Custom fields are created in `autods/vehicle_sales/setup.py` and exported under `autods/autods/custom/`. There are script reports, three workspaces (Vehicle Sales, Service, Spareparts), number cards, and service dashboard charts. There is no workflow, print format, notification, or Dashboard DocType in the app.

Vehicle Sales Settings, Spareparts Settings, and Sales and Pricing Settings were stored with the key `is_single`. The DocType field is `issingle`, which Service Settings already uses. `get_settings()` loads Vehicle Sales Settings as a Single. This cycle renames the key so a migrate imports those three as Single DocTypes. Onboarding Step records keep `is_single`, because that is a real field on Onboarding Step.

## Conflicts and incomplete areas

1. **Two Vehicle Unit DocTypes.** `autods/vehicle_sales/doctype/vehicle_unit` is the live document (cost, status, receiving, delivery). `autods/autods/doctype/vehicle_unit` is an older stub whose controller was `pass`. Both folders are inside modules listed in `modules.txt`, so migrate imports both names. Import order follows the module list, so Vehicle Sales currently wins because it is later. A later re-sync of the AutoDS module can overwrite the rich definition with the stub.

2. **Sales reports read the legacy Delivery Note.** `vehicle_sales_summary.py`, `vehicle_sales_trend.py`, and `vehicle_sales_by_make_model.py` joined `tabDelivery Note` on `Vehicle Unit.delivery_note`. Delivery now writes `vehicle_delivery_note`. Those reports showed no current sales. This cycle points them at Vehicle Delivery Note and still reads the legacy link.

3. **Vehicle Sales Order billing matched the wrong order.** `update_billing_status` fell back to `Sales Invoice Item.sales_order`, which is an ERPNext Sales Order. Vehicle invoices store the order on `Sales Invoice.vehicle_sales_order`. This cycle counts that header field only.

4. **Navigation advertised blocked documents.** The Vehicle Sales sidebar and the ungrouped workspace links opened Quotation, Sales Order, Delivery Note, and Purchase Receipt. Shortcuts already opened the AutoDS documents but were labeled as the standard ones. This cycle points both at the AutoDS documents. Sales Invoice stays, because revenue is still an ERPNext invoice.

5. **Documentation and the council described the old flow.** `docs/vehicle-sales-quotation-to-delivery-flow.md`, `.cursor/agents/design.md`, and `autods-panel/bot/skills/autods-domain/SKILL.md` said a standard Delivery Note and serial number complete the sale. The code does not.

6. **Repair Order status and legacy tables.** Repair Order status options include "Converted to RO", copied from the estimate. Reports such as Open Repair Orders filter `Completed` and `Cancelled`, which are not options. RO Customer Bill and RO Insurance Bill are still calculated. `make_sales_invoice` uses `charges` only. Legacy Services, Spareparts, and Overhead child DocTypes remain on disk.

7. **Job Card parts issue uses one Material Request.** `create_material_request` inserts one Material Issue. It submits that request when the user has Material Request submit permission, and leaves the draft when they do not. The Stock Entry mapper still requires a submitted request. Stock and the journal move only when that Stock Entry is submitted.

8. **Insurance and financing are three unused shapes.** AutoDS Insurance, AutoDS Financing Institution, and Sales and Pricing Insurance Company are not the fields on the vehicle sale. Repair Order insurance and warranty parties are Customers filtered by `custom_is_insurance` and `custom_is_warranty`.

9. **Permissions are System Manager on almost every master.** Sales User can open the quote, order, and delivery note, and cannot open Vehicle Unit. Service Appointment omitted System Manager; this cycle adds that role. See `ROLE_PERMISSION_MATRIX.md`.

10. **Whitelisted methods.** Most `@frappe.whitelist` handlers do not call `has_permission` themselves. Several financial helpers use `ignore_permissions`. There is no guest access and no `permission_query_conditions`. `user_data_fields` is still the commented template, so the Philippine Data Privacy Act export/redaction hook is not configured.

11. **Tests.** Many `test_*.py` files are Frappe scaffolds with no assertions. Real coverage exists for Vehicle Unit identity, parts compatibility, stock-entry issue, charges, gate pass, job-card planning, and repair-invoice payer split. `autods/functionality_test.py` checks metadata, not a sale or a repair.

## Explicitly absent

Searched, not found as DocTypes or controllers:

- Test drive, campaign, lead-assignment rules
- LTO, OR, or CR registration tracking
- Trade-in, appraisal, consignment, certified pre-owned
- Recall campaign and technical service bulletin
- Warranty claim submission and reimbursement receivable
- Financing application, amortization, chattel mortgage
- Commission and rebate calculation
- Payment Entry integration
- ERPNext Landed Cost Voucher allocation
- Customer portal, online reservation, online booking
- Workflows and print formats

ERPNext Vehicle is not referenced. Serial No is not the vehicle stock record. `add_cost_to_vehicle_serial.py` still reads the stock ledger, which disagrees with the non-stock vehicle Item rule.

## Version and install

`after_install` and `after_migrate` call `autods.vehicle_sales.setup`. That setup writes custom fields and Vehicle Sales Settings defaults, including an `INSERT` into `tabSingles` for the singleton defaults. It does not write the general ledger.

## Assessment classification

| Area | Class | Why |
|---|---|---|
| Vehicle Sales transaction chain | ENHANCE | The chain exists and disagrees with its own reports and navigation |
| Vehicle Unit (Vehicle Sales) | RETAIN | Identity, status, and cost are already here |
| Vehicle Unit (AutoDS stub) | DEPRECATE | Duplicate. Removal needs an approved migration |
| Service chain | ENHANCE | Usable workshop path with status, billing, and parts-issue gaps |
| Parts compatibility | RETAIN | Matching engine and reports exist |
| Parts supersession | ENHANCE | Master only |
| Sales and Pricing | ENHANCE | Now registered. Not connected to a sale |
| CRM extensions | ENHANCE | Thin hooks on ERPNext CRM. Correct place to extend |
| Legacy charge child tables | DEPRECATE | Superseded by `charges` |
| Standard selling flow for vehicles | DEPRECATE | Blocked on purpose |
| Warranty claim, F&I deal, used vehicle, principal, customer portal | CREATE | Not in the repository |

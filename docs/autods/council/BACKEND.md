# Backend

**Tree:** `origin/develop` at `3abda7f167f8757bdd123448e5ac957dfc744ec1` (9 December 2026, 19:11 Asia/Manila).  
**Role:** Backend developer. Controllers, hooks, and patches.  
**Method:** Read `autods/hooks.py`, `autods/patches.txt`, every module under `autods/patches/`, and the delivery and Job Card controllers on that commit. No hook, patch, or controller was edited. No site was migrated. No test was executed.

## Hooks

Active assignments in `autods/hooks.py`. Commented templates (`scheduler_events`, `permission_query_conditions`, `has_permission`, `fixtures`, `user_data_fields`, `before_install`) stay comments. There is no `fixtures` list, so `autods/service/fixtures.txt` is not an export hook.

| Hook | Target | What the target does |
|---|---|---|
| `after_install` | `autods.vehicle_sales.setup.after_install` | `install_custom_fields()` then `initialize_settings()` |
| `after_migrate` | `autods.vehicle_sales.setup.after_migrate` | Same two calls. Custom-field failure is logged and settings initialization still runs |
| `before_tests` | `autods.install.before_tests` | Loads ERPNext setup-wizard masters (Customer Group, Territory, Item Group, UOM) when the site does not already have them |
| `override_doctype_class` | `Stock Entry` → `autods.overrides.stock_entry.StockEntryOverride` | Service Job Cards skip manufacturing Job Card checks and stay Material Issue |
| `override_whitelisted_methods` | `erpnext.crm.doctype.lead.lead.make_opportunity` → `autods.crm.lead.make_opportunity` | Lead → Opportunity, then fills `contact_person` |
| `override_whitelisted_methods` | `erpnext.stock.doctype.material_request.material_request.make_stock_entry` → `autods.overrides.material_request.make_stock_entry` | Material Issue from a service Job Card maps to Stock Entry with `docstatus = 1` required on the request |
| `override_doctype_dashboards` | Repair Order → `repair_order.get_dashboard_data` | Adds Sales Invoice under Billing when `Sales Invoice.repair_order` exists |
| `override_doctype_dashboards` | Opportunity → `opportunity_dashboard.get_data` | Connections list Vehicle Sales Quote, Request for Quotation, Supplier Quotation |

`doctype_js` loads desk scripts. Every path below exists under `autods/`.

| DocType | Scripts |
|---|---|
| Job Card | `public/js/service_datetime.js`, `public/js/job_card_dashboard.js` |
| Repair Estimate | `service_datetime.js`, `job_card_plan_from_repair_order.js`, `charges_overview.js`, `repair_service_dashboard.js` |
| Repair Order | same four as Repair Estimate |
| Service Template | `charges_overview.js`, `service/doctype/service_template/service_template.js` |
| Service Appointment | `service_datetime.js`, `job_card_plan_from_repair_order.js`, `repair_service_dashboard.js` |
| Opportunity | `public/js/opportunity.js` |
| Customer | `public/js/customer.js` |
| Prospect | `public/js/prospect.js` |

### Document events

| DocType | Event | Handler |
|---|---|---|
| Item | `validate` | `validators.validate_vehicle_item` — a vehicle item must not maintain stock and must not use batches |
| Purchase Order | `validate` | `validators.flag_vehicle_po` — sets `is_vehicle_po` and, on a submitted PO, `vehicle_receiving_status` |
| Purchase Receipt | `validate` | `validators.block_vehicle_items_in_pr` |
| Quotation, Sales Order, Delivery Note | `validate` | `validators.block_vehicle_items_in_standard` |
| Sales Invoice | `validate` | `si_integration.set_vehicle_links` — vehicle-sale invoices get `custom_vehicle_sales` and must leave Update Stock off |
| Sales Invoice | `on_submit` | `si_integration.on_si_submit` — writes the invoice onto the unit and delivery, then recomputes order billing |
| Sales Invoice | `on_cancel` | `si_integration.on_si_cancel` — clears those links when they still point at this invoice, then recomputes billing |
| CRM Lead, Lead | `before_save` | `crm.lead_image.clear_gravatar_image` |
| Stock Entry | `before_insert` | `overrides.stock_entry.before_insert` — copies `job_card` and `repair_order` from the Material Request on the first item row |
| Stock Entry | `validate` | `overrides.stock_entry.validate` — `apply_repair_order_dimensions` |
| Stock Entry | `on_submit` | `overrides.stock_entry.on_submit` — Material Issue with a Job Card marks matching spareparts rows Issued and stores the Stock Entry |
| Stock Entry | `on_cancel` | `overrides.stock_entry.on_cancel` — clears that Stock Entry link. Row status becomes Approved when `material_request` is set, otherwise Requested |

Vehicle-item blocking reads `Vehicle Sales Settings.block_vehicle_items_in_standard_flow`. A missing value is treated as on. `setup.initialize_settings` inserts `"1"` into `tabSingles` only when the row is absent. `install_custom_fields` creates Item.`custom_vehicle_item`, Sales Invoice vehicle links (`custom_vehicle_sales`, `vehicle_unit`, `vehicle_sales_order`, `vehicle_delivery_note`), and Purchase Order `is_vehicle_po` plus `vehicle_receiving_status`.

## Patches

`autods/patches.txt` names 21 modules. All 21 files exist and each defines `execute()`. The file header comment points at the Frappe v14 migration document. `after_migrate` runs in addition to this list.

Twenty-five patch modules sit on disk. Four are absent from `patches.txt`, so a migrate that follows the list does not call them.

### Registered, in file order

**pre_model_sync**

| Module | `execute()` |
|---|---|
| `remove_general_repair_and_repair_modules` | Deletes Workspace rows and Module Defs named Body Repair, General Repair, and Repair |
| `remove_body_repair_module_def` | Same deletes, limited to Body Repair, so a site that already ran the previous patch still runs once |
| `rename_service_order_type_to_service_type` | Renames DocType Service Order Type to Service Type when the new name is absent, then renames link columns |
| `rename_charge_child_doctypes` | Renames legacy charge child DocTypes (Repair Order Services that still have `quantity` become RO Legacy Service Row; Service Items, Parts, and Sundry names move to Services, Spareparts, and Overhead) |
| `backup_service_template_charges` | Copies Service Template legacy charge rows into `_st_charge_migration` when that table is absent and a source table has rows |
| `rename_charge_hours_to_standard_hours` | Renames the `hours` column to `standard_hours` on Repair Order Charges, Repair Estimate Charges, and Service Template Charges |

**post_model_sync**

| Module | `execute()` |
|---|---|
| `remove_orphaned_general_repair_workspaces` | Deletes Workspace rows whose module is Body Repair, General Repair, or Repair |
| `remove_orphaned_body_repair_workspaces` | Deletes Workspace rows whose module is Body Repair |
| `delete_service_category_doctype` | Force-deletes DocType Service Category when it exists |
| `cleanup_repair_order_service_type_links` | Sets Repair Order.`service_type` to null when the value is not a Service Type name |
| `update_charge_table_parentfields` | Points legacy child `parentfield` values at the current parent field names, including `charges` |
| `remove_legacy_ro_inspection_child_doctypes` | Force-deletes Repair Order PreRepair Inspection, Repair Order Diagnostic Inspection, and GR Order Diagnostic Inspection |
| `fix_desktop_icon_workspace_sidebar_link_type` | Sets Desktop Icon `link_type` from Workspace to Workspace Sidebar |
| `migrate_vehicle_unit_links` | Counts Vehicle Units that still have `purchase_receipt` or `delivery_note` while the new link is empty, and writes `log_error`. It does not write `vehicle_receiving` or `vehicle_delivery_note`. The module comment describes a copy that this function does not perform |
| `backfill_vehicle_cost_ledger` | For each unit with `purchase_price` above zero and no submitted Vehicle Cost Ledger, inserts and submits one ledger row with `cost_type` Opening and `is_opening` 1. The module comment says Opening rows do not post to GL |
| `add_vehicle_unit_accounting_dimension` | Inserts Accounting Dimension Vehicle Unit (`fieldname` `vehicle_unit`) when that document type is not already a dimension |
| `repair_vehicle_unit_accounting_dimension` | Calls `make_dimension_in_accounting_doctypes` for the existing Vehicle Unit dimension |
| `add_repair_order_accounting_dimension` | Inserts Accounting Dimension Repair Order (`fieldname` `repair_order`) when missing |
| `migrate_service_template_charges` | Restores Service Template charge rows into Service Template Charges from `_st_charge_migration`, or from the legacy tables when the backup is absent |
| `migrate_service_charge_qty_from_hours` | Backfills `qty` from `hours` on Service charge rows where `qty` is empty |
| `remove_item_applicable_all_vehicle_units` | Deletes Custom Field `Item-custom_applicable_all_vehicle_units` and drops the column when it is still on `tabItem` |

`add_vehicle_unit_accounting_dimension` and `add_repair_order_accounting_dimension` live in `autods/patches/`, not under `post_model_sync/`. `patches.txt` lists them in the post-model section, which is what Frappe runs after model sync.

### On disk, absent from `patches.txt`

| Module | `execute()` |
|---|---|
| `autods.patches.add_repair_order_to_stock_entry` | Inserts Custom Field `Stock Entry-repair_order` (Link to Repair Order, insert after `job_card`) when that Custom Field name is missing |
| `autods.patches.add_spareparts_request_to_material_request` | Inserts `repair_order` on Material Request and on Stock Entry when each Custom Field is missing. The file name says spareparts request. The function adds `repair_order` |
| `autods.patches.add_vehicle_unit_to_delivery_note_and_sales_invoice` | On Delivery Note and Sales Invoice, inserts Check `custom_vehicle_sales` and Link `custom_vehicle_unit` when each Custom Field is missing |
| `autods.patches.migrate_body_repair_order_to_repair_order` | For Body Repair Job Card, Body Repair Outsourcing, Body Repair Spareparts Request, and Body Panel Transfer, copies `body_repair_order` into `repair_order` when the old column exists. Exceptions are logged. The function commits inside the loop |

The Stock Entry `repair_order` field is created by both unregistered modules. The second one returns early per field when the Custom Field already exists.

`setup.CUSTOM_FIELDS` creates Sales Invoice.`vehicle_unit`. The unregistered Delivery Note patch and `autods/autods/custom/delivery_note.json` / `sales_invoice.json` use `custom_vehicle_unit`. `si_integration.py` reads `vehicle_unit`. Which field a given site has was not observed, because no migrate was run.

Registering the four modules would run them on the next migrate. This note does not add them to `patches.txt`.

## Delivery cancel writes Reserved

`VehicleDeliveryNote.on_cancel` in `autods/vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.py` sets the delivery’s own `status` to Cancelled, cancels the Journal Entry and Vehicle Cost Ledger when those links are submitted, then calls `_unlink_from_vehicle_unit`.

`_unlink_from_vehicle_unit` reads `Vehicle Unit.vehicle_delivery_note`. When that value equals this delivery’s name, it writes:

```python
{"vehicle_delivery_note": None, "status": "Reserved"}
```

The write uses that status on every match. The method does not read Vehicle Sales Order, and it does not read the unit’s previous status. When the stored delivery name is already different, the method returns and the unit status stays as it was.

Submit takes the other path. `_update_vehicle_unit_links` writes `vehicle_delivery_note` to this document, `status` Sold, and `customer`.

For comparison, the order controller uses a narrower rule, and this note records it only so the delivery write is not confused with it. `VehicleSalesOrder._reserve_vehicle_unit` sets Reserved only when the current status is empty or Available. `_release_vehicle_unit` sets Available only when the current status is Reserved.

No test in this tree calls `_unlink_from_vehicle_unit`. The Reserved write is the controller source.

## Job Card material request

`JobCard.create_material_request` (`autods/service/doctype/job_card/job_card.py`) is whitelisted. It requires a saved Job Card and a Repair Order. Items come from Repair Order spareparts (explicit charge names, otherwise the Job Card’s `service_charge_row`, otherwise all spareparts) plus Job Card `spareparts_requests` rows whose `material_request` is empty. Items already fully linked to a Material Request are skipped.

`_create_material_request_from_repair_order` builds a Material Request with `material_request_type` Material Issue, `job_card`, and `repair_order`. Company comes from the item warehouses. A stock item without a warehouse throws. The insert is still the create step. ADR-018 then submits that same request when the caller has Material Request submit permission, and leaves the draft when they do not. `validate_incoming_material_demand` and `set_requested_qty` on the service Job Card return without using the hidden `job_card_item` field.

`create_material_request` then writes the new name onto matching Job Card spareparts rows and returns `{doctype, name}`.

The whitelisted Stock Entry mapper in `autods/overrides/material_request.py` takes the service-Job-Card path when the request type is Material Issue, `job_card` is set, and `is_service_job_card` is true. That mapper’s validation requires `docstatus` 1. A request left at draft, because the caller cannot submit it, does not satisfy that check. `before_insert` on Stock Entry copies `job_card` and `repair_order` from the request. `on_submit` of a Material Issue marks the Job Card spareparts rows Issued.

`autods/service/doctype/job_card/test_job_card.py` covers spareparts-row linking and payload filtering. `autods/service/test_job_card_material_request.py` covers the submit permission gate. `autods/overrides/test_stock_entry.py` covers the mapper branch and Stock Entry cancel status. This note did not run those files on a site.

## Left unchanged

`autods/hooks.py`, `autods/patches.txt`, and the controllers named above are unchanged in this change.

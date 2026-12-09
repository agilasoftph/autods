# Migration plan

No patch is added, removed, or executed by this assessment. The plan records what migrate already does and what must be rehearsed on a copy before any destructive step.

## What migrate runs today

`autods/patches.txt` registers the following. Order is the file order.

**pre_model_sync**

- `remove_general_repair_and_repair_modules`
- `remove_body_repair_module_def`
- `rename_service_order_type_to_service_type`
- `rename_charge_child_doctypes`
- `backup_service_template_charges`
- `rename_charge_hours_to_standard_hours`

**post_model_sync**

- `remove_orphaned_general_repair_workspaces`
- `remove_orphaned_body_repair_workspaces`
- `delete_service_category_doctype`
- `cleanup_repair_order_service_type_links`
- `update_charge_table_parentfields`
- `remove_legacy_ro_inspection_child_doctypes`
- `fix_desktop_icon_workspace_sidebar_link_type`
- `migrate_vehicle_unit_links`
- `backfill_vehicle_cost_ledger`
- `add_vehicle_unit_accounting_dimension`
- `repair_vehicle_unit_accounting_dimension`
- `add_repair_order_accounting_dimension`
- `migrate_service_template_charges`
- `migrate_service_charge_qty_from_hours`
- `remove_item_applicable_all_vehicle_units`

`after_migrate` calls `autods.vehicle_sales.setup.after_migrate`, which installs custom fields and vehicle sales defaults. The comment in `patches.txt` points at the Frappe v14 migration document. The app’s Frappe version is unpinned.

## Patch modules present and not registered

These files exist and are not named in `patches.txt`. A normal migrate does not run them.

| Module | What `execute()` does |
|---|---|
| `autods.patches.add_repair_order_to_stock_entry` | Adds Custom Field `Stock Entry.repair_order` if missing |
| `autods.patches.add_spareparts_request_to_material_request` | Adds `repair_order` on Material Request and Stock Entry if missing |
| `autods.patches.add_vehicle_unit_to_delivery_note_and_sales_invoice` | Adds `custom_vehicle_sales` and a vehicle unit link on Delivery Note and Sales Invoice if missing |
| `autods.patches.migrate_body_repair_order_to_repair_order` | Copies `body_repair_order` into `repair_order` on body-repair DocTypes that are not in the current module list |

The Stock Entry override copies `repair_order` with `getattr`, so a missing field does not by itself crash the attribute read. The field still will not persist if the Custom Field was never created. Registering these modules changes the next migrate. That registration is backlog item B-03 and needs a human decision. This pull request does not edit `patches.txt`.

`setup.py` already creates Sales Invoice vehicle links. The unregistered Delivery Note patch overlaps the exported custom JSON in `autods/autods/custom/delivery_note.json`. Which writer wins on a given site was not observed.

## Stub Vehicle Unit

Both `autods/autods/doctype/vehicle_unit` and `autods/vehicle_sales/doctype/vehicle_unit` are named Vehicle Unit. Module order in `modules.txt` lists AutoDS before Vehicle Sales. Frappe import order can let a later sync of the AutoDS module replace the richer definition. The previous decision ADR-003 (`docs/project/DECISION_LOG.md`) keeps the stub until a copied-site migrate is approved. This plan repeats that gate.

Rehearsal, when approved, on a copy of the site:

1. Export a count of `tabVehicle Unit` rows and a checksum of `code`, `chassis_number`, and `status`.
2. Confirm which module’s JSON is stored in `tabDocType` for Vehicle Unit.
3. Remove the stub only in a change that also proves the sales JSON is the one migrate writes.
4. Re-count the rows. Codes must match.

Until that rehearsal is signed, the stub folder stays, and no field is added to it.

## Legacy repair tables

Child DocTypes still in the tree include Repair Order Services, Spareparts, Overhead, RO Customer Bill, RO Insurance Bill, and the estimate twins. `calculate_child_table_amounts` still writes amounts on the customer-bill and insurance-bill tables. Dropping them is a data migration. It is not in the registered patch list as a drop of those tables. `remove_legacy_ro_inspection_child_doctypes` is a different, already registered patch.

Any drop waits for a copy where row counts of those child tables are recorded.

## Identity rename

Receiving stores chassis in `Vehicle Unit.code`. Renaming the name field, or adding a VIN that existing rows do not have, rewrites document names and every Link to Vehicle Unit (quote, order, delivery, repair, job card, cost ledger, accounting dimension). That is a dedicated migrate with a mapping table. It is not part of Phase 0 or of the low-risk backlog.

## Series prefix

Repair Order’s only series option is `GR.#########`. Changing the prefix does not rewrite old names. Sites may have built reports on the prefix. A prefix change waits for an explicit decision.

## Install versus upgrade

`after_install` and `after_migrate` both call custom-field setup. The functions are written as idempotent updates (`create_custom_fields(..., update=True)`). This assessment did not install a site, so idempotence is a claim in the source comment, not a result recorded here.

## Out of scope for the next migrate until approved

- Deleting DocTypes
- Rewriting submitted Vehicle Receiving or Vehicle Delivery Note journals
- Loading fixtures through a new `hooks.fixtures` entry
- Pinning Frappe by editing CI before the site’s real branch is known

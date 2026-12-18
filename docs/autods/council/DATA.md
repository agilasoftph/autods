# Data confirmation

Solution and Data Architect (Agent 04). Read of `origin/develop` at `3abda7f` on 9 December 2026 (Asia/Manila). No DocType and no controller was edited. The two commits after the Phase 0 document set (`d960d35`, `3abda7f`) change tests and `before_tests`. They do not change Vehicle Unit or these postings.

Binding decisions stay in `docs/project/DECISION_LOG.md` (ADR-002, ADR-003). This note confirms what the files on that commit do.

## Canonical Vehicle Unit

One DocType name, `Vehicle Unit`. Two JSON files. One table, `tabVehicle Unit`.

| | Canonical | Stub |
|---|---|---|
| Path | `autods/vehicle_sales/doctype/vehicle_unit/` | `autods/autods/doctype/vehicle_unit/` |
| `module` | Vehicle Sales | AutoDS |
| `name` | Vehicle Unit | Vehicle Unit |
| Autoname | `field:code` | `field:code` |
| Controller | `VehicleUnit.validate` strips plate, engine, and chassis, rejects a second value case-insensitively, and recomputes cost from submitted Vehicle Cost Ledger rows | Empty `pass`. The file says not to add fields or logic, and names the Vehicle Sales class as the record |
| Identity on the form | Unique `code` (labeled serial or VIN). `plate_no`, `engine_number`, `chassis_number`. `status` Available, Reserved, Sold, In Service. `warehouse`, `customer`, `vehicle_receiving`, `vehicle_delivery_note`, `sales_invoice`. Hidden read-only `purchase_receipt` and `delivery_note` | `code`, description, image, Item, make, model, year, transmission, drive, fuel, body, a specifications editor. `variant` is Data |
| `variant` | Link to Vehicle Variant | Data |

`autods/modules.txt` lists AutoDS, then Vehicle Sales, Service, Spareparts, and Sales and Pricing. Both folders are inside the app, so a migrate imports both definitions of the same name. ADR-002 names the Vehicle Sales file as the record. ADR-003 leaves the stub on disk until the procedure in `docs/autods/MIGRATION_PLAN.md` is run on a copy and approved. The stub's fields are a subset of the canonical list, except `variant` as Data rather than a Link.

Vehicle Receiving creates the row the sale uses. On submit, when no unit is linked and `auto_create_vehicle_unit` is on, it inserts a Dealership-owned Vehicle Unit for the receiving company, with customer cleared, whose `code` and `chassis_number` are the receiving chassis number, and sets status Available (`autods/vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.py`). A unit already linked is not given an ownership by that insert.

The sellable product is ERPNext Item with `custom_vehicle_item`. `validators.validate_vehicle_item` rejects Maintain Stock and batch tracking on that Item. Quantity is the Vehicle Unit row. `autods/service/onboarding_step/vehicle_unit/vehicle_unit.json` is an Onboarding Step whose `reference_document` is Vehicle Unit. It is not a third DocType.

## What the sale posts

ERPNext documents the vehicle sale reaches:

| ERPNext document | What the code does | What hits the books |
|---|---|---|
| Journal Entry | Vehicle Receiving `on_submit` builds one when `Vehicle Sales Settings.auto_post_je` is on and both accounts are set. Debit is the company vehicle inventory account. Credit is stock received but not billed. Amount is `base_cost + freight + other_landed_cost`. The method inserts and calls `submit()`. A submit error leaves the journal in draft. `setup.initialize_settings` writes `auto_post_je` = `1` only when that Single value is empty | General ledger, on that submit |
| Journal Entry | Vehicle Delivery Note `on_submit` builds one on the same setting, for `Vehicle Unit.current_cost`. Debit is the company COGS account. Credit is vehicle inventory. Same insert-then-submit behavior, including the draft fallback | General ledger, on that submit |
| Sales Invoice | `Vehicle Sales Order.make_sales_invoice` returns a mapped draft with one vehicle line, `custom_vehicle_sales` = 1, and `update_stock` = 0. It does not submit. `si_integration.set_vehicle_links` throws if a vehicle sale has Update Stock checked. `on_si_submit` writes the invoice name onto the Vehicle Unit and, when empty, onto the Vehicle Delivery Note, then recomputes order billing from `Sales Invoice.vehicle_sales_order` | General ledger when a user submits the invoice. No stock ledger from this invoice |
| Purchase Order | Not created here. `flag_vehicle_po` sets `is_vehicle_po` and a receiving status. Inventory for the unit is the receiving journal above | No vehicle inventory posting from this app |
| Stock Reconciliation | The Vehicle Unit form button **Add cost to inventory** calls `add_cost_to_vehicle_serial`, which inserts and submits a Stock Reconciliation from stock-ledger rows. `validators.py` requires the vehicle Item to be non-stock. This path is separate from receiving and delivery | Stock ledger, only when that button is used |

`Purchase Receipt`, `Delivery Note`, `Quotation`, and `Sales Order` are rejected for a vehicle Item while `block_vehicle_items_in_standard_flow` is on. That setting defaults on the same way as `auto_post_je`. Hidden `purchase_receipt` and `delivery_note` on the unit are legacy links. The live links are `vehicle_receiving` and `vehicle_delivery_note`.

No sale controller creates a Payment Entry, a Purchase Invoice, or a Landed Cost Voucher. Vehicle Cost Ledger is the AutoDS subledger: receiving submits a Base row for the full received total, and delivery submits a COGS row. It stores a Journal Entry link. It does not insert GL Entry.

## What the workshop posts

ERPNext documents the workshop reaches:

| ERPNext document | What the code does | What hits the books |
|---|---|---|
| Sales Invoice | `Repair Order.make_sales_invoice` returns a draft for one payer (Customer, Insurance, or Warranty) from Repair Order Charges. `update_stock` is forced to 0. It does not submit. It sets `repair_order` and `vehicle_unit` when those fields exist, and `custom_repair_bill_type` when that field exists. `repair_order` is added by `autods.patches.add_repair_order_accounting_dimension` (listed in `patches.txt`). `custom_repair_bill_type` is defined in the export `autods/autods/custom/sales_invoice.json`. `hooks.py` has no fixtures, and `setup.py` does not create that field | General ledger when a user submits the invoice. No stock ledger from this invoice |
| Material Request | Job Card `create_material_request` inserts one Material Issue and submits it when the caller has submit permission. Otherwise, and for Spareparts Request `make_material_request`, the document stays a draft | Nothing. A Material Request does not post stock or the general ledger |
| Stock Entry | `overrides/material_request.make_stock_entry` maps a submitted Material Issue that points at a service Job Card onto a draft Stock Entry and keeps purpose Material Issue. It does not submit. `StockEntryOverride` skips the manufacturing Job Card checks for that card. On Stock Entry submit, the hook copies `repair_order` and `vehicle_unit` onto the entry and marks the Job Card spareparts row Issued | Stock ledger and the general ledger ERPNext creates for a Material Issue, when a user submits the Stock Entry |

No workshop controller creates a Journal Entry, a Payment Entry, or a Purchase Invoice. Labor and parts revenue wait for the Sales Invoice submit. Parts cost waits for the Stock Entry submit. The Repair Order and Vehicle Unit accounting-dimension patches tag those documents after they exist. They do not post a journal by themselves.

## Left in place

The stub folder stays. No second vehicle quantity is added. No posting rule is changed. Deleting the stub still requires the copy-site procedure in `docs/autods/MIGRATION_PLAN.md`.

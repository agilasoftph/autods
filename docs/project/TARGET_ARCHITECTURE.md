# Target architecture

Accepted for implementation planning on 9 December 2026 (Asia/Manila). Binding decisions are copied into `DECISION_LOG.md`.

## Shape

AutoDS remains one Frappe app. Product areas are not twelve new Frappe modules. A module split would rename DocTypes' modules, move folders, and force a migrate. That is deferred until a phase explicitly needs it.

| Product area | Frappe module for new DocTypes |
|---|---|
| Administration, shared vehicle attributes | AutoDS |
| CRM extensions | AutoDS, on ERPNext Lead and Opportunity |
| Vehicle sales, inventory identity, procurement of vehicles, used-vehicle transactions | Vehicle Sales |
| Workshop | Service |
| Parts extensions | Spareparts |
| Pricing and insurance masters, until finance-and-insurance transactions have a home | Sales and Pricing |

Warranty claims, financing applications, and principal agreements do not get a module in Phase 1. Their DocType module is chosen when the business process is approved, inside the table above.

## Vehicle

```text
Item (custom_vehicle_item = 1, is_stock_item = 0)
        |
        | item
        v
Vehicle Unit  ---- vehicle_receiving ---- Vehicle Receiving ---- Purchase Order
   |     \---- vehicle_delivery_note ---- Vehicle Delivery Note ---- Vehicle Sales Order
   |     \---- sales_invoice ------------ Sales Invoice
   |     \---- customer (current party only)
   |
   +-- Vehicle Cost Ledger (subledger)
   +-- Repair Order / Service Appointment (service history)
   +-- Accounting Dimension on GL and stock documents
```

Rules:

- `Vehicle Unit.code` stays the document name. It is the internal identity. A separate VIN, with a controlled exception for units that have no standard VIN, is a Phase 1 field design. Receiving must stop using chassis number as `code` when that field exists. That change is a migration and is not in this cycle.
- Plate, engine, and chassis stay unique when filled, case-insensitive, as `VehicleUnit._validate_unique_identifiers` already does.
- Status (`Available`, `Reserved`, `Sold`, `In Service`) is operational availability. It is not legal ownership, not physical condition, and not reservation. Those become separate fields when inventory work starts. Do not overload status with them.
- Current customer on the unit is a convenience. Ownership history is a new child or document. Do not treat an overwrite of `customer` as history.
- ERPNext Serial No is not required for a vehicle unit. Do not revive `add_cost_to_vehicle_serial.py` as the cost path.
- ERPNext Vehicle is not the identity. Revisit only if a site already uses it for fleet assets outside the dealership stock. No such use is in this app.

## Stock and cost

A vehicle unit is one record, not a stock quantity of one. Accessory items that are genuine stock items continue through Stock Entry and can add a Vehicle Cost Ledger row of type Accessory or Installation. The vehicle Item itself does not create a stock ledger entry.

Landed cost on Vehicle Receiving (`freight`, `other_landed_cost`) is the current capture. Phase 1 should post those through ERPNext Landed Cost Voucher or a Journal Entry that references the same accounts, and write the Vehicle Cost Ledger from that document. Do not keep a third cost number that can drift.

Revenue is Sales Invoice. COGS for the unit is the Journal Entry created by Vehicle Delivery Note when `auto_post_je` is on, supported by a Vehicle Cost Ledger row of type COGS. Payment Entry is the collection document. It is not integrated yet.

Repair parts and labor use Stock Entry and Sales Invoice. Repair Order and Vehicle Unit accounting dimensions tag those lines. Warranty and insurance amounts are Sales Invoices to the warranty or insurance Customer until a claim document exists. They are not a separate receivable table.

## Integration style

- Hooks and `override_doctype_class` only. No edits under the Frappe or ERPNext app trees.
- Custom fields through `setup.py` or patches that call `create_custom_fields`, not ad-hoc SQL `ALTER` scattered in controllers.
- Idempotent patches. A second migrate is a no-op.
- Whitelisted methods check the caller's permission on the source document before mapping.

## Desks

Phase 1 keeps the three workspaces and makes their links truthful. The seventeen role workspaces in the mandate are specified in `UX_DESIGN_STANDARDS.md` and built when the role permissions exist. Building seventeen empty workspaces now would duplicate shortcuts.

## Explicit non-goals for the next implementation cycle

- Deleting the stub Vehicle Unit folder
- Renaming Frappe modules to CRM, VSL, VIN, and the other codes
- New DocTypes for test drive, registration, trade-in, warranty claim, or financing application
- Customer portal and external integrations

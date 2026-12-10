# Target architecture

Design only. Nothing in this file is a license to add a DocType in the Phase 0 pull request.

**Tree the design was read from:** `b1dda31`.

## Principles

1. **Vehicle-centric identity.** The operational vehicle is Vehicle Sales **Vehicle Unit** (`autods/vehicle_sales/doctype/vehicle_unit`). `code` is the document name. Plate, engine, and chassis stay unique when present. A distinct VIN field, if it is ever different from chassis or from `code`, is a migration of existing names and waits for approval.
2. **Extend ERPNext.** Customer, Supplier, Item, Serial No (parts), Warehouse, Company, stock, buying, selling, and accounts remain ERPNext documents. AutoDS stores what those documents cannot say: the unit, the dealership sale, the workshop job, compatibility, and the automotive cost subledger.
3. **One accounting engine.** Sales Invoice, Payment Entry, Journal Entry, Stock Entry, Purchase Invoice, and Purchase Receipt post money and parts quantity. Vehicle Cost Ledger explains a unit’s cost. It is not a second general ledger.
4. **No core edits.** Changes stay in this app: hooks, custom fields, overrides, and AutoDS DocTypes. Frappe and ERPNext trees are not patched in place.
5. **Philippine dealership, international shape.** Tax templates, currency, letter head, and print heading come from ERPNext Company setup. LTO, OR, and CR are the Philippine values of the registration authority, the receipt, and the certificate. ADR-037 keeps those names off Registration: they are not labels, links, or statuses. The fee stays on the Sales Invoice. No company code, VAT rate, or brand rule is hardcoded.
6. **Multi-company, multi-brand, multi-branch, multi-warehouse.** Company is already on the sale and the repair. Brand is Vehicle Make. Warehouse is already on the unit and on part lines. Branch is ERPNext Branch, added when administration approves the field. Defaults live on Vehicle Sales Company Settings, keyed by Company.
7. **APEX.** Altitude, Precision, Endurance, eXcellence. See [PROJECT_CHARTER.md](PROJECT_CHARTER.md).

## Module map

Frappe modules remain:

| Frappe module | Product areas that live here until a split is approved |
|---|---|
| AutoDS | Shared catalogs (body, fuel, drive, transmission), and stubs that are scheduled for refactor. Not a second vehicle master. |
| Vehicle Sales | VSL, VIN, VPR, and the vehicle side of UVC |
| Service | SVC, and the repair side of WTY |
| Spareparts | PRT |
| Sales and Pricing | FNI masters that are actually used |

CRM, OEM, CEX, and ADM are cross-cutting. They use ERPNext CRM, Vehicle Make, website or notification tools, and settings DocTypes. They do not require four new module folders.

## Runtime shape

```text
ERPNext CRM (Lead, Opportunity, Customer, Contact)
        |
        v
Vehicle Sales Quote -> Vehicle Sales Order -> Sales Invoice (revenue)
        |                      |
        |                      v
        |              Vehicle Delivery Note -> Journal Entry (COGS)
        |
Vehicle Receiving -> Vehicle Unit -> Vehicle Cost Ledger
        |
        +-> optional Journal Entry (inventory / stock received not billed)

Service Appointment -> Repair Estimate -> Repair Order -> Job Card
                              |                |
                              |                +-> Material Request -> Stock Entry (parts)
                              |
                              +-> Sales Invoice per payer (Customer, Insurance, Warranty)

Item + Bin + Parts Compatibility + Parts Supersession
```

Standard Quotation, Sales Order, Delivery Note, and Purchase Receipt stay available for parts and other non-vehicle items. Vehicle-tagged items stay on the vehicle documents while `block_vehicle_items_in_standard_flow` is on.

## Identity rules for later design

- One Vehicle Unit row is one physical unit.
- Quantity of that unit is not also a stock balance of one. The Item is non-stock when `custom_vehicle_item` is set. Validators already throw if Maintain Stock is checked.
- Serial No remains the parts serial tool. It is not the vehicle register.
- ERPNext Vehicle (the fleet DocType in ERPNext) is not referenced in this app and is not adopted in this design.
- The stub at `autods/autods/doctype/vehicle_unit` is not extended. Removal waits for [MIGRATION_PLAN.md](MIGRATION_PLAN.md).

## Posting rules for later design

| Event | Automotive record | ERPNext posting |
|---|---|---|
| Receive a unit | Vehicle Receiving, Vehicle Unit, cost ledger Base | Journal Entry, or a documented Purchase Invoice match. One debit to inventory. |
| Sell and deliver | Vehicle Delivery Note, unit Sold, cost ledger COGS | Sales Invoice for revenue. Journal Entry for COGS. `update_stock` stays off on the vehicle invoice. |
| Issue a part to a job | Job Card spareparts row | Stock Entry Material Issue, after a submitted request. |
| Bill a repair | Repair Order Charges | One Sales Invoice per payer. |
| Warranty recovery | Future claim, linked to the invoice | ERPNext receivable or journal. No claim ledger table. |
| Accessory fitted to a unit | Vehicle Unit Accessory and a cost ledger row | Parts stock via Stock Entry. Cost via the cost ledger, not `add_cost_to_vehicle_serial`, unless finance re-approves that method. |

## What this architecture refuses

- A DocType that inserts GL Entry or Stock Ledger Entry directly.
- A copy of Customer, Item, or Company inside AutoDS.
- Twelve Frappe modules created only to match the twelve codes.
- Deleting the stub, the legacy charge tables, or `docs/project/` in the assessment pull request.

## Decisions already on disk

`docs/project/DECISION_LOG.md` records ADR-001 through ADR-012. This design agrees with them: ERPNext keeps the books, one Vehicle Unit, the stub stays until a copied-site migrate, five Frappe modules, sales reports follow Vehicle Delivery Note, billing uses `Sales Invoice.vehicle_sales_order`. New observations from this inspection are ADR-P0R entries in [DECISION_LOG.md](DECISION_LOG.md). They do not revoke ADR-001 through ADR-012.

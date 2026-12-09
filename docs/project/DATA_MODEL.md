# Data model

## Ownership

| Data | Owner document | Notes |
|---|---|---|
| Party | ERPNext Customer or Supplier | AutoDS does not create a second party master for a buyer |
| Vehicle commercial spec | Item, Vehicle Make, Model, Variant, Edition | Item is the sellable and purchasable product. Variant holds the spec links |
| One physical vehicle | Vehicle Unit in Vehicle Sales | Name is `code` |
| Where it sits | Warehouse on the unit, or Stock Ledger for parts | Two different mechanisms on purpose |
| What it cost | Vehicle Cost Ledger | Summed back onto the unit |
| Who is billed | Sales Invoice | Customer, insurance Customer, or warranty Customer |
| Who owns it over time | Not modeled | `Vehicle Unit.customer` is current only |
| Workshop job | Repair Order and its charges | Job Card is execution of one service charge |
| Part fitment | Parts Compatibility | Does not change stock |
| Company books | ERPNext GL via Journal Entry, Sales Invoice, Stock Entry | Dimension columns `vehicle_unit` and `repair_order` |

## Vehicle Unit identity

Canonical file: `autods/vehicle_sales/doctype/vehicle_unit/vehicle_unit.json`.

| Field | Role |
|---|---|
| `code` | Document name. Unique. Labeled as serial or VIN. Not a separate VIN column |
| `engine_number`, `chassis_number`, `plate_no` | Unique when not blank |
| `item` | Link to Item |
| `make`, `model`, `variant`, `edition` | Links to the catalog |
| `status` | Available, Reserved, Sold, In Service |
| `warehouse` | Location |
| `vehicle_receiving`, `vehicle_delivery_note`, `sales_invoice` | Latest transaction links |
| `purchase_receipt`, `delivery_note` | Hidden legacy links |
| `current_cost`, `total_unit_cost` | Derived from the cost ledger and accessories |
| `customer` | Current customer |

The AutoDS-module Vehicle Unit has `code`, a text `variant`, and the spec links. It has no sales, cost, or status fields. It is not a second entity. It is a second file for the same DocType name.

## Transaction links

| From | To | Field |
|---|---|---|
| Vehicle Sales Quote | Vehicle Unit, Opportunity, Customer, Item | `vehicle_unit` optional. `allocation_status` is Unallocated until a unit is set |
| Vehicle Sales Order | Vehicle Sales Quote, Vehicle Unit | `vehicle_sales_quote`, `vehicle_unit` |
| Vehicle Delivery Note | Vehicle Sales Order, Vehicle Unit, Sales Invoice | set by mapper and by invoice submit |
| Vehicle Receiving | Purchase Order, Supplier, Vehicle Unit | created or linked on submit |
| Sales Invoice | Vehicle Unit, Vehicle Sales Order, Vehicle Delivery Note | custom fields from `setup.py` |
| Repair Order | Vehicle Unit, Customer, Service Appointment, Repair Estimate | header links |
| Repair Order charge | Item, and bill type | `service_item_type`, `bill_type` |
| Job Card | Repair Order, one service charge row | `service_charge_row` |
| Stock Entry | Job Card, Repair Order, Vehicle Unit | copied by the stock-entry override |
| Parts Compatibility | Item, make, model, variant | match engine |

## Cost ledger

Vehicle Cost Ledger is submittable. `cost_type` options include Base, Freight, Landed Cost, Accessory, Installation, Adjustment, COGS, and Opening. Receiving writes Base for the whole received total, including freight and other landed cost. Delivery writes COGS. The backfill patch can write Opening and, by its own comment, does not post the general ledger.

## Catalog

Vehicle Make, Model, Variant, and Edition are code-named masters. Model also has a Select `fuel_type` while the unit and variant link the Fuel Type DocType. New work uses the Link.

Vehicle Item in the AutoDS module is an unused parallel of Item plus `custom_vehicle_item`.

## Parties that look like masters and are not the operational link

| File | Operational link actually used |
|---|---|
| Financing Institution | None on the quote or order |
| Insurance | None |
| Insurance Company | Sales and Pricing Settings only. Repair Order uses Customer |

## Multi-company

Sales and service documents carry `company`. Default vehicle accounts and the vehicle warehouse are rows on Vehicle Sales Company Settings. There is no branch field on the vehicle sale.

## Naming

Document names:

- Masters that autoname `field:code` are named by their business code.
- Transactions use the naming series in Vehicle Sales Settings or the DocType options.
- Repair Order options still include `GR.#########`.

New DocTypes use a prefix that does not collide with ERPNext series, set in a settings single, not in the controller.

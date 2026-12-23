# Data model

Physical model as stored in DocType JSON and custom-field setup at `b1dda31`. Target notes are labeled. This file does not add fields.

## Identity

| Record | Name | Notes from the JSON and controller |
|---|---|---|
| Vehicle Unit (Vehicle Sales) | `field:code` | Unique `code`. Controller also rejects a second plate, engine, or chassis, case-insensitive. |
| Vehicle Unit (AutoDS stub) | `field:code` | Same autoname rule, thinner field list, empty controller. Same DocType name. |
| Item | ERPNext | `custom_vehicle_item` check. Service items use `custom_service_item_type`, `custom_service_job`, `custom_std_hours`, and related flags in `autods/autods/custom/item.json`. |
| Customer | ERPNext | `custom_is_insurance`, `custom_is_warranty`. |
| Vehicle Make / Model / Variant / Edition | `field:code` or `field:variant_code` / `field:edition_code` | Catalog. Model links to make. Variant links to model. |

Receiving assigns `Vehicle Unit.code` from `chassis_number` when it creates the row. Existing names on a site that already received units are therefore chassis values. A future VIN column is a data migration.

## Transaction headers

| DocType | Submittable | Company | Vehicle Unit | Party |
|---|---|---|---|---|
| Vehicle Sales Quote | Yes | Yes | Required | Customer (`party_name`) |
| Vehicle Sales Order | Yes | Yes | Required | Customer |
| Vehicle Receiving | Yes | Yes | Optional until submit creates it | Supplier |
| Vehicle Delivery Note | Yes | Yes | Required | Customer |
| Vehicle Cost Ledger | Yes | Yes | Link | — |
| Service Appointment | Yes | — (not in the field sample) | Link | Customer |
| Repair Estimate | Yes | Yes | Link | Customer |
| Repair Order | Yes | Yes | Link | Customer, plus insurance and warranty Customers |
| Job Card | Yes | — | Link | Customer |
| Gate Pass | No | — | Link | Customer |
| ShopFloor Schedule | Yes | — | Link | — |
| Parts Compatibility | No | — | Matched by make, model, variant, not by unit id | Item (`part`) |
| Parts Supersession | No | — | — | Item to Item |
| Warranty Claim | Yes | — (company stays on the Repair Order and the Sales Invoice) | Required, and the unit must be Sold | The Sales Invoice, when linked |
| Trade In | Yes | — (company stays on the order, the Sales Invoice, and the Journal Entry) | The order names the sold unit. `acquired_vehicle_unit` is a different unit. Optional Customer is the person selling the used vehicle. Optional odometer, condition, and encumbered flag. No allowance amount | The Sales Invoice, when linked. The Journal Entry, when linked. No Supplier on the trade-in |
| Financing | Yes | — (company stays on the Vehicle Sales Order and the Sales Invoice) | The order must name one. The unit is not copied. `financing_institution` is required. | The Sales Invoice, when linked. No down payment, proceeds, or amortization amount |
| Registration | Yes | — (company stays on the unit and the Sales Invoice) | Required, and the unit must be Sold. No fee column. No LTO, OR, or CR label | The Sales Invoice, when linked. No Customer on the registration. |
| Customer Notice | Yes | — (company stays on the Service Appointment or the Sales Invoice) | Not a field. The appointment, when linked, keeps its unit. | Not a field. The customer stays on the appointment or the invoice. The Sales Invoice, when that is the event, is the only money link. |

Service Appointment’s company field was not in the field list read for this assessment. Company on the repair documents is present.

## Child tables that carry the commercial lines

| Parent | Child | Role |
|---|---|---|
| Vehicle Sales Quote | Vehicle Sales Quote Accessory | Priced accessories |
| Vehicle Sales Order | Vehicle Sales Order Accessory | Priced accessories |
| Vehicle Delivery Note | Vehicle Delivery Note Accessory, Vehicle Delivery Checklist | Delivery lines and checklist |
| Pre-Delivery Inspection | Pre-Delivery Inspection Checklist | Inspection lines loaded from Delivery Checklist Item |
| Vehicle Unit | Vehicle Unit Accessory | Fitted accessories |
| Vehicle Sales Settings | Vehicle Sales Company Settings | Per-company accounts and warehouse |
| Repair Order | Repair Order Charges | Service, Spareparts, Overhead lines and bill type |
| Repair Order | Repair Order Concerns, Diagnostics, Photos, Service Inspection | Operational detail |
| Repair Order | RO Customer Bill (`table_wlxj`), RO Insurance Bill (`insurance_bills`), Repair Order Services, Spareparts, Overhead | Legacy or parallel amount tables still on the DocType |
| Repair Estimate | Repair Estimate Charges and the matching legacy children | Same pattern as the order |
| Service Template | Service Template Charges | Source lines copied onto the order |
| Job Card | Job Card Spareparts Request, Job Card Work Detail | Parts demand and labor notes |
| Insurance Company | Insurance Types Offered | Types on that master |
| Pricing Strategy | options `Pricing Rule` | See the schema risk in the assessment |
| Service BOM | Service BOM Item | BOM lines. Header vehicle field links to Item |

## Cost

Vehicle Cost Ledger.`cost_type`: Base, Freight, Landed Cost, Accessory, Installation, Adjustment, COGS, Opening.

`VehicleUnit.update_current_cost` adds every submitted row except COGS, which it subtracts. Empty ledger falls back to `purchase_price`.

Voucher type on the ledger: Vehicle Receiving, Vehicle Delivery Note, Job Card, Stock Entry, Purchase Invoice, Sales Invoice, Manual. The receiving and delivery controllers pass Vehicle Receiving and Vehicle Delivery Note. The other voucher types are options on the Select. This assessment did not find a controller that posts Purchase Invoice into the ledger.

## ERPNext links that the sale depends on

Created by `autods/vehicle_sales/setup.py` on install and migrate:

- Sales Invoice.`vehicle_unit`, `vehicle_sales_order`, `vehicle_delivery_note`, `custom_vehicle_sales`
- Purchase Order.`is_vehicle_po`, `vehicle_receiving_status`
- Item.`custom_vehicle_item`

Exported customizations also put `custom_vehicle_unit` on Delivery Note and Sales Invoice JSON. The live sale path writes Vehicle Delivery Note, not Delivery Note.

Accounting dimension patches (registered) add Vehicle Unit and Repair Order so ERPNext reports can filter by them. Those dimensions are not a second ledger.

## Multi-company, brand, branch, warehouse

- **Company:** link on the vehicle transactions and on Repair Order. Defaults in Vehicle Sales Company Settings, one row per company.
- **Brand:** Vehicle Make. There is no separate Brand DocType in this app. Principal Target (ADR-041) links that make and an optional Sales Invoice. It does not copy the make's code and it stores no quantity, incentive, or holdback.
- **Branch:** no field with that role was found on the vehicle sale documents.
- **Warehouse:** Vehicle Unit.warehouse, Vehicle Receiving.warehouse, charge-line warehouse, Service Settings.default_warehouse, company default vehicle warehouse.

## Target model (not applied)

- One Vehicle Unit definition.
- Warranty Claim is the ADR-031 document. Trade In is the ADR-032 document, extended by ADR-035 with odometer, condition, and encumbrance, by ADR-154 with an optional Customer, and by ADR-157 with an optional Journal Entry. It references Vehicle Sales Order, a second Vehicle Unit, Sales Invoice, and Journal Entry, and it does not copy the unit’s identity columns or store an allowance. Financing is the ADR-033 document, extended by ADR-036 with a required Financing Institution link. It references Vehicle Sales Order and Sales Invoice, and it does not copy the unit or store down payment, proceeds, or amortization. Registration is the ADR-034 document. ADR-037 keeps the fee and the names LTO, OR, and CR off it. It references Vehicle Unit and Sales Invoice and does not copy the unit’s identity columns. Customer Notice is the ADR-038 document. ADR-039 queues one email on submit and does not store the address. ADR-040 lists that sentence at `/customer-notice` for a Portal User and does not copy the customer or store an amount.
- Branch as a Link to ERPNext Branch on the operational headers.
- Personal identifiers (plate, engine, chassis, contact mobile, contact email) listed for the privacy hook. The list is a backlog item, not an edited `hooks.py`.

# Module specifications

Each area lists the business outcome, the documents that exist, the rule that must stay true, and the measure. Formulas use documents that exist today. Measures with no source are marked not measurable yet.

## Automotive CRM

Outcome: a salesperson works an inquiry through to a Vehicle Sales Quote without retyping the customer.

Exists: ERPNext Lead, Opportunity, Prospect, Customer. Mappers `make_from_opportunity`, `make_from_customer`, `make_from_prospect`. `make_from_lead` has no client script.

Rule: do not create an AutoDS Lead. Extend ERPNext.

Not measurable yet: lead conversion, time to first quote, agent performance. Source will be Opportunity and Vehicle Sales Quote once assignment and created-by are reported.

## Vehicle Sales

Outcome: Inquiry to cash to handover for one vehicle, cash or financed, without posting the unit as ERPNext stock.

Lifecycle today:

1. Vehicle Sales Quote (requires a Vehicle Unit).
2. Vehicle Sales Order on submit reserves the unit when it is Available.
3. Sales Invoice linked by `vehicle_sales_order`, with `update_stock` off.
4. Vehicle Delivery Note on submit sets the unit Sold and can post COGS.
5. Billing status is Not Billed, Partly Billed, or Fully Billed from submitted Sales Invoice `grand_total` against the order `grand_total`.
6. Overall status is Completed only when delivery is Delivered and billing is Fully Billed.

Target additions, not built: quote before a physical unit, discount approval, commission, pre-delivery inspection distinct from the delivery checklist, release authorization, LTO and OR/CR.

Measures that can be queried now:

| Measure | Formula | Source | Filters |
|---|---|---|---|
| Units sold | Count of Vehicle Units with status Sold and a submitted Vehicle Delivery Note, else a legacy Delivery Note | Vehicle Sales Summary, Vehicle Sales Trend | Date of `coalesce(vehicle delivery posting date, legacy delivery posting date)`, make, model |
| Unit cost | `total_unit_cost`, else `current_cost` | Vehicle Unit, fed by Vehicle Cost Ledger | Make, model, warehouse |
| Revenue per vehicle | Sales Invoice `grand_total` where `vehicle_unit` is set and `custom_vehicle_sales` is set | Sales Invoice | Company, posting date |
| Gross profit per vehicle | Revenue minus COGS Vehicle Cost Ledger amount for that unit | Sales Invoice and Vehicle Cost Ledger | Company, posting date |

Not measurable yet: target achievement, sales cycle time, reservation conversion, agent commission.

## Vehicle Inventory

Outcome: one row per vehicle, with a status a controller can trust.

Status values in the DocType: Available, Reserved, Sold, In Service.

| Measure | Formula | Source |
|---|---|---|
| Units on hand by status | Count of Vehicle Unit by status | Vehicle Inventory by Status, Vehicle Units Summary |
| Inventory value | Sum of `current_cost` or `total_unit_cost` | Inventory Value by Warehouse, Vehicle Inventory Cost |
| Days of supply, aging, turnover | Not measurable yet. No receipt-date aging report tied to Vehicle Receiving | Vehicle Receiving `posting_date` is the future start date |

## Vehicle Procurement

Outcome: a vehicle Purchase Order is received as Vehicle Receiving, not Purchase Receipt.

Rule: `block_vehicle_items_in_pr` stays on while the flag is enabled.

Landed cost today is `base_cost + freight + other_landed_cost` on Vehicle Receiving, written as cost type Base. Freight is not broken out as its own ledger row.

## Service and Workshop

Outcome: appointment to released vehicle, with parts and labor billed to the right payer.

Lifecycle in controllers:

1. Service Appointment submit moves Scheduled to Confirmed.
2. Repair Estimate submit requires at least one charge and sets Submitted. Status is read only. Approved is set only by `RepairEstimate.approve` for Service Manager, System Manager, or Administrator. Creating a Repair Order sets Converted to RO. The status options are unchanged.
3. `create_repair_order` copies charges when the estimate is Submitted or Approved.
4. Repair Order submit requires an entry Gate Pass. The controller does not set a new status.
5. Job Card planning creates one card per selected service charge. Submit sets Completed.
6. `make_sales_invoice` groups `charges` by bill type and party.
7. Exit gate pass requires completed job cards.

| Measure | Formula | Source |
|---|---|---|
| Repair order count and amount | Count and sum of header totals on Repair Order | Repair Order Summary and revenue reports |
| Technician hours | Sum of Job Card work-detail hours | Technician Performance |
| Open job cards | Job Cards not Completed or Cancelled | Open Job Cards number card |

Not measurable yet: first-time fix, comeback, bay utilization, turnaround. ShopFloor Schedule has the timestamps those measures need, and no report uses them.

## Parts and Accessories

Outcome: the right part for the vehicle, issued to the job or sold at the counter, with ERPNext as the quantity.

Compatibility match is `autods/spareparts/compatibility.py`. Counter sale is ERPNext selling. Workshop issue is Material Request to Stock Entry.

| Measure | Formula | Source |
|---|---|---|
| Open repair demand | Sum of sparepart charge qty on open repair orders | Open Orders Parts Demand |
| Fill rate, backorder, dead stock, inventory accuracy | Not measurable yet | ERPNext stock reports are the base when filters for the parts item group exist |

## Warranty and Recall

Outcome: a claim that points at one vehicle, one repair order, the parts and labor, and the reimbursement invoice.

Today a warranty charge is a Sales Invoice to the warranty Customer. There is no claim status, no rejection, and no recall.

Not measurable yet.

## Finance and Insurance

Outcome: the customer's loan and policy are visible on the vehicle, and the bank or insurer receivable is not mixed into the customer receivable.

Today those parties are Customers. Sales Invoice party is the receivable. That is acceptable until a financing application exists. Do not add a second receivable balance.

Not measurable yet: penetration, approval rate, renewal rate, outstanding proceeds.

## Used Vehicles and Trade-In

No documents. No measures. A used unit, when built, is still a Vehicle Unit. Condition and acquisition cost are fields or linked documents, not a second identity.

## Principal Management

Vehicle Make is the only manufacturer structure. Targets, allocation, and incentives are not built. Incentives, when built, post through Journal Entry or a credit Sales Invoice. They are not a private rebate ledger.

## Customer Experience

No documents. Reminders will use ERPNext Notification or Auto Repeat. They are not a new messaging engine.

## Automotive Administration

Settings that exist: Vehicle Sales Settings, Vehicle Sales Company Settings, Service Settings, Spareparts Settings, Sales and Pricing Settings.

Naming series defaults: `VSQ-.YYYY.-`, `VSO-.YYYY.-`, `VDN-.YYYY.-`, `VRC-.YYYY.-`, `VCL-.YYYY.-`. Repair Order still defaults to `GR.#########`, a leftover from General Repair.

Rule: company accounts and warehouses come from Vehicle Sales Company Settings or Service Settings. No account name in Python.

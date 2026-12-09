# Financial integration

AutoDS does not keep a general ledger. The statements below are what the controllers do.

## Vehicle purchase

Vehicle Receiving on submit:

- Inserts a Vehicle Cost Ledger row, cost type Base, for `base_cost + freight + other_landed_cost`.
- When `Vehicle Sales Settings.auto_post_je` is on, creates a Journal Entry that debits the company vehicle inventory account and credits the stock received but not billed account from Vehicle Sales Company Settings.
- Does not create a Purchase Receipt, so ERPNext stock value does not move for the vehicle item. Purchase Invoice matching is not implemented. The Journal Entry can double-count if a Purchase Invoice also debits inventory. That risk is open until receiving and the supplier invoice share one posting rule.

## Vehicle sale

Sales Invoice:

- `si_integration.set_vehicle_links` copies the unit and the order.
- A vehicle sale must have `update_stock` = 0.
- On submit, the unit and the Vehicle Delivery Note store the invoice name, and the order recomputes billing status.
- On cancel, those links clear and billing status runs again.
- Billing status sums `grand_total` of submitted Sales Invoices whose `vehicle_sales_order` equals the order. It does not look at `Sales Invoice Item.sales_order`.

Vehicle Delivery Note on submit:

- Writes Vehicle Cost Ledger type COGS.
- When auto-post is on, Journal Entry debits COGS and credits vehicle inventory, using company settings.
- Sets the unit to Sold.
- Uses `ignore_permissions` when inserting the Journal Entry and the cost ledger. The caller's Sales User permission is not the permission that posts the journal.

## Vehicle cost subledger

`Vehicle Unit.current_cost` is recomputed from submitted Vehicle Cost Ledger rows. Reports that showed sales through `tabDelivery Note` missed units delivered on Vehicle Delivery Note. The three sales reports now use the delivery note first and the legacy Delivery Note when that is the only link.

`add_cost_to_vehicle_serial.py` reads `tabStock Ledger Entry` and can create a Stock Reconciliation. It disagrees with the non-stock vehicle item. Do not call it for new cost.

The backfill patch `backfill_vehicle_cost_ledger.py` writes Opening rows and does not post the ledger.

## Repair order

`make_sales_invoice` builds one Sales Invoice per bill-to party. Bill types are Customer, Insurance, and Warranty. Tax rows are taken from the ERPNext template and allocated across payers in `repair_order_invoice.py`. No tax rate is hardcoded.

Parts issue is a Stock Entry of type Material Issue. `apply_repair_order_dimensions` copies `repair_order` and `vehicle_unit` onto the stock lines so the accounting dimensions, once the patches have run, tag the stock ledger and the GL that Stock Entry creates.

Legacy `table_wlxj` and `insurance_bills` still affect some header totals inside `repair_order.py`. The invoice does not read them. Header totals and the invoice can disagree. That is an open financial defect.

## Not integrated

| ERPNext document | AutoDS use |
|---|---|
| Payment Entry | No references |
| Landed Cost Voucher | Amounts sit on Vehicle Receiving instead |
| Purchase Invoice | No match to Vehicle Receiving |
| Asset | Vehicles are not assets |
| Budget | Repair Order and Vehicle Unit dimensions exist so a budget could use them. No budget is seeded |
| Commission, rebate, warranty reimbursement | No documents and no postings |

## Control

- Do not `INSERT` or `UPDATE` `tabGL Entry` or `tabStock Ledger Entry`.
- Do not `cancel` a submitted Sales Invoice or Journal Entry except through `doc.cancel()`.
- Company accounts come from Vehicle Sales Company Settings or Service Settings.
- A second migrate must not post a second Journal Entry for the same receiving or delivery. The controllers post on submit. Patches that backfill must check for an existing cost-ledger voucher before inserting.

## Vehicle profit

Profit for one unit is Sales Invoice income for that `vehicle_unit` minus Vehicle Cost Ledger COGS for that unit, inside one company and one date range. Accessory stock issues add cost only when a cost-ledger row was written. There is no single report that performs this subtraction today. Vehicle Sales Summary shows cost, not profit.

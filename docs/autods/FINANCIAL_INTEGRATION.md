# Financial integration

How money moves in the code at `b1dda31`. No posting rule was changed in this assessment.

## System of record

ERPNext Accounts is the ledger. AutoDS creates Journal Entry and Sales Invoice documents. Vehicle Cost Ledger stores the automotive explanation and a link to the journal when one was created.

Direct inserts into GL Entry or Stock Ledger Entry were not found in the vehicle controllers. `add_cost_to_vehicle_serial.py` does read `tabStock Ledger Entry` and its docstring says it submits a Stock Reconciliation. That is a stock posting path. It conflicts with the rule that a vehicle Item does not maintain stock.

## Vehicle receiving

`VehicleReceiving._post_journal_entry` runs when `auto_post_je` is set, `total_cost` is positive, and both accounts are filled.

| Side | Account field |
|---|---|
| Debit | `vehicle_inventory_account` |
| Credit | `stock_received_but_not_billed` |

Amount is `total_cost` (base + freight + other landed cost). Cost center is copied. The journal is inserted with `ignore_permissions` and submitted. A submit failure leaves a draft and shows a message.

The same submit writes a Vehicle Cost Ledger row, cost type Base, voucher type Vehicle Receiving.

Purchase Invoice is not created here. If a site also books the supplier invoice to the same inventory account, the inventory debit happens twice. The code does not detect that. Resolving it is a finance decision (backlog), not a change made now.

Purchase Receipt is blocked for vehicle items while the settings flag is on, so the standard receipt does not also receive the unit.

## Vehicle delivery and revenue

Delivery COGS journal, when enabled and `current_cost` is positive:

| Side | Account field |
|---|---|
| Debit | `cogs_account` |
| Credit | `vehicle_inventory_account` |

Amount is Vehicle Unit.`current_cost` at delivery time. A COGS row is also written on the cost ledger, which then reduces `current_cost` on the next unit save.

Revenue is Sales Invoice, built from the Vehicle Sales Order. `si_integration` sets vehicle links and turns `update_stock` off so the invoice does not try to move a non-stock vehicle through the stock ledger.

Payment Entry is not referenced in `hooks.py` or the vehicle controllers. Collections stay an ERPNext Payment Entry against the Sales Invoice, with no AutoDS wrapper found.

## Repair billing

`repair_order_invoice.py` groups `charges` by bill type and bill-to customer and builds one Sales Invoice per group. The module docstring states that parts stock is issued by Material Issue, so these invoices do not update stock.

Header totals in `RepairOrder.calculate_totals` also sum `charges` into `net_total`, `total_net_customer`, `total_net_insurance`, and `total_net_warranty`. Tax is applied on `net_total`.

`calculate_child_table_amounts` still sets `amount` on `table_wlxj` (RO Customer Bill) and `insurance_bills`. Those tables are not the source of `grand_total`. A form that still shows them can disagree with the invoice. They are classified DEPRECATE, and they are not dropped in this phase.

Insurance participation, depreciation, and other customer fees are added as invoice lines when Service Settings names an Item for each fee (`_COLLECTIBLE_FEES` in `repair_order_invoice.py`).

## Accounts configuration

Per company, on Vehicle Sales Company Settings:

- `default_vehicle_inventory_account`
- `default_cogs_account`
- `default_stock_received_but_not_billed`
- `default_supplier_account`
- `default_cost_center`
- `default_vehicle_warehouse`

Missing accounts skip the journal and show an orange message. They do not invent an account.

Tax rows on the quote, order, and repair use ERPNext’s Sales Taxes and Charges pattern. A unit test under `autods/service/test_repair_order_invoice.py` uses a 12 percent rate in fixture data. That number is in the test, not in a settings default read for this assessment. Production VAT stays on the Company’s tax template.

## Dimensions

Registered patches add accounting dimensions Vehicle Unit and Repair Order. After those dimensions exist, migrate rechecks that each accounting DocType, including Budget, has the matching column. `apply_repair_order_dimensions` is called from the Stock Entry override when the fields exist. Reports can then slice ERPNext ledgers by unit or repair order. The dimension is a tag on the ERPNext row.

## Integration map

| ERPNext document | AutoDS behavior found |
|---|---|
| Item | `custom_vehicle_item` validator |
| Purchase Order | Flag and receiving status |
| Purchase Receipt | Block vehicle items |
| Purchase Invoice | Ledger voucher-type option only. No hook. |
| Quotation, Sales Order, Delivery Note | Block vehicle items |
| Sales Invoice | Vehicle links, stock update forced off for a vehicle sale, repair payer invoices |
| Journal Entry | Created by receiving and delivery |
| Stock Entry | Class override for service issues |
| Material Request | Mapper override `make_stock_entry` |
| Payment Entry | No hook found |
| Stock Reconciliation | Built by `add_cost_to_vehicle_serial` |
| Customer | Insurance and warranty flags |
| Sales Taxes and Charges Template | Linked from the quote and used on the repair |

## Target posting cases (not implemented)

One inventory debit per received unit, documented against either the journal or the purchase invoice. Warranty reimbursement as a normal receivable. The ADR-031 Warranty Claim stores a Sales Invoice link and no amount; it does not create that invoice or a payment. The ADR-032 Trade In stores a Sales Invoice link and no allowance amount; ADR-035 keeps that amount off the trade-in. ADR-157 adds an optional Journal Entry link. The desk types that Journal Entry. The trade-in does not write the invoice line or the journal. The ADR-033 Financing record stores a Sales Invoice link and no amount; ADR-036 keeps the down payment, the financier's proceeds, and any amortization on that one invoice. The ADR-034 Registration stores a Sales Invoice link and no fee amount; ADR-037 keeps that fee off the registration. It does not create that invoice or a payment. The ADR-038 Customer Notice stores a Sales Invoice link only when that invoice is the event, and no amount. ADR-039 queues one email on submit and does not create that invoice or a payment. ADR-040 lists that sentence for a Portal User and does not create one either. The ADR-041 Principal Target stores an optional Sales Invoice link and no amount. It does not create that invoice, a journal, or a payment. Quantity, incentive, and holdback are not columns. No new ledger table for any of these.

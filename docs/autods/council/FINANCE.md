# Finance

**Role:** Finance and ERP integration (Agent 07)
**Date:** 9 December 2026 (Asia/Manila)
**Scope:** How Vehicle Receiving and Vehicle Delivery Note meet ERPNext accounts, and which buying and collection documents have no hook.

ERPNext Accounts is the ledger. AutoDS inserts a Journal Entry or a Sales Invoice and lets that document post. Vehicle Cost Ledger explains a unit's cost. It does not insert rows into GL Entry or Stock Ledger Entry. This note records the controllers. It does not add an account, a receivable balance, or a second inventory quantity.

## Vehicle Receiving

Submit runs in `autods/vehicle_sales/doctype/vehicle_receiving/vehicle_receiving.py`.

`total_cost` is `base_cost + freight + other_landed_cost`, rounded to two decimals. Blank accounts and the cost center are filled from Vehicle Sales Company Settings for the receiving company:

| Company setting | Receiving field |
|---|---|
| `default_vehicle_inventory_account` | `vehicle_inventory_account` |
| `default_stock_received_but_not_billed` | `stock_received_but_not_billed` |
| `default_supplier_account` | `supplier_account` |
| `default_cost_center` | `cost_center` |

`supplier_account` is stored on the receiving document. The journal leaves it unused.

On submit, after the Vehicle Unit exists:

1. A Vehicle Cost Ledger row is inserted and submitted with `ignore_permissions`. Cost type is Base. Amount is `total_cost`. Voucher type is Vehicle Receiving. The account on the row is `vehicle_inventory_account`. Ledger submit recomputes `Vehicle Unit.current_cost` (a Base row adds).
2. A Journal Entry is created when Vehicle Sales Settings `auto_post_je` is on, `total_cost` is greater than zero, and both the inventory account and the stock-received-but-not-billed account are filled.

| Side | Account | Amount |
|---|---|---|
| Debit | `vehicle_inventory_account` | `total_cost` |
| Credit | `stock_received_but_not_billed` | `total_cost` |

Posting date, company, and cost center are copied. Each line sets `reference_type` to Vehicle Receiving and `reference_name` to the receiving name. The remark is `Vehicle Receiving {name} - VIN {chassis}`. The journal is inserted with `ignore_permissions` and then submitted. The Sales User permission on the receiving document is not the permission that posts the journal.

The receiving document stores `journal_entry` and `vehicle_cost_ledger`. The cost-ledger row stores the same journal name. When journal submit raises, the error is logged, an orange message says the journal was left in Draft, and that draft name is still saved on the receiving document.

`auto_post_je` defaults to on in `autods/vehicle_sales/setup.py`. With the flag off, with either account missing, or with `total_cost` of zero or less, the Base cost-ledger row is still written and the journal is skipped. A missing account shows an orange message.

Cancel cancels a submitted journal and a submitted cost-ledger row through `doc.cancel()`, then clears `vehicle_receiving` on the unit when that link is this document.

The warehouse on the receiving document is display-only. Submit does not create a Stock Entry, a Stock Ledger Entry, a Purchase Receipt, or a Purchase Invoice. Purchase Receipt validate rejects a vehicle item while `block_vehicle_items_in_standard_flow` is on (`autods/vehicle_sales/validators.py`).

Freight and other landed cost are inside the one Base amount. This controller does not create a Landed Cost Voucher, and it does not write a cost-ledger row of type Freight or Landed Cost.

`make_vehicle_receiving_from_purchase_order` maps a submitted Purchase Order into a draft receiving: supplier, company, currency, and the first vehicle line's rate as `base_cost`. The mapper does not post.

## Vehicle Delivery Note and Sales Invoice

Delivery and the invoice are separate documents. Submitting a Vehicle Delivery Note does not create a Sales Invoice. Submitting a Sales Invoice does not create the delivery journal.

### Cost subledger on delivery

`on_submit` in `autods/vehicle_sales/doctype/vehicle_delivery_note/vehicle_delivery_note.py` reads `Vehicle Unit.current_cost`.

When that amount is greater than zero, it inserts and submits a Vehicle Cost Ledger row with `ignore_permissions`: cost type COGS, amount equal to the cost just read, voucher type Vehicle Delivery Note, account `cogs_account`. Ledger submit recomputes `current_cost` by subtracting every COGS row. When the amount just written equals the prior `current_cost`, the unit balance becomes zero. That is the balance after Vehicle Receiving, which sets `current_cost` from the same formula.

When the first read is zero or less, delivery shows an orange message and skips the cost-ledger row.

`grand_total` on the delivery note (base price, accessory lines, discount, and the tax amount on the delivery) stays on that document. It is not sent to the general ledger. Accessory lines are not written as Accessory or Installation cost-ledger rows. The only `add_entry` calls in the app are this COGS row and the receiving Base row.

### COGS Journal Entry

`_post_cogs_journal_entry` is written to post this journal when `auto_post_je` is on, the reread of `current_cost` is greater than zero, and both accounts are filled:

| Side | Account | Amount |
|---|---|---|
| Debit | `cogs_account` | `current_cost` at the second read |
| Credit | `vehicle_inventory_account` | `current_cost` at the second read |

Accounts come from the delivery note, filled from `default_cogs_account`, `default_vehicle_inventory_account`, and `default_cost_center` when blank. Lines reference Vehicle Delivery Note. Insert uses `ignore_permissions`. A submit error leaves a draft and still returns that name. The `ledger` argument is unused, so the journal amount is the second `current_cost` read, and the COGS row's amount is the first read.

That second read happens after the COGS row is included in the recompute. On the path receiving leaves behind, the recomputed balance is zero, the method returns, and no Journal Entry is inserted. There is no orange message for that return. `journal_entry` on the delivery stays empty, and the cost-ledger row's `journal_entry` stays empty.

Vehicle Sales Settings describes `auto_post_je` as creating a journal on delivery submit. The call order stops that journal whenever the COGS row has already absorbed `current_cost`.

If `current_cost` and the ledger sum had diverged before delivery, the journal amount would be whatever balance remains after subtracting the first reading. The two amounts would then differ. Receiving's recompute keeps them aligned, so the usual delivery has a COGS subledger row and no COGS journal.

Cancel cancels the cost-ledger row when one is linked, and cancels a journal only when `journal_entry` is set. The unit returns to Reserved when its delivery link is this document.

### Sales Invoice (revenue)

Revenue is an ERPNext Sales Invoice. AutoDS does not build its GL lines.

`make_sales_invoice` in `autods/vehicle_sales/doctype/vehicle_sales_order/vehicle_sales_order.py` maps a submitted Vehicle Sales Order to a draft Sales Invoice:

- Header copies customer, company, currency, price list, and addresses. It sets `vehicle_unit`, `vehicle_sales_order`, `custom_vehicle_sales` = 1, and `update_stock` = 0.
- One item row: the vehicle item, quantity 1, rate and amount = `max(net_total - discount_amount, 0)`. Accessory amounts are inside the order `net_total`, so they are part of that single rate.
- `taxes_and_charges` is copied as a template name. The order's tax rows are not copied onto the invoice.
- `due_date` is the posting date plus 30 days.

The method is whitelisted. Vehicle Sales Order has no client script, and `doctype_js` in `autods/hooks.py` does not load one, so the desk form does not call the mapper by itself. A Sales Invoice created directly in ERPNext still enters the vehicle path when it carries a vehicle marker.

`autods/hooks.py` sends Sales Invoice validate, on_submit, and on_cancel to `autods/vehicle_sales/si_integration.py`:

| Event | Effect |
|---|---|
| validate | Sets `custom_vehicle_sales`. Fills `vehicle_unit` from the order or the delivery note, and the order from the delivery note. Throws when `update_stock` is on. |
| on_submit | Writes `sales_invoice` on the Vehicle Unit. Writes it on the Vehicle Delivery Note when that field is empty. Recomputes Vehicle Sales Order billing status. |
| on_cancel | Clears those links when they point at this invoice, then recomputes billing status. |

A Repair Order invoice that has `vehicle_unit` and has none of `custom_vehicle_sales`, `vehicle_sales_order`, or `vehicle_delivery_note` stays on the repair path. Its name is not written to `Vehicle Unit.sales_invoice`.

On Sales Invoice submit, ERPNext posts debtors, income, and tax from the invoice rows and from the item and company accounts. The mapper does not set an income account on the line. Billing status sums `grand_total` of submitted Sales Invoices whose header `vehicle_sales_order` equals the order (`SALES_INVOICE_FOR_VSO` in `autods/vehicle_sales/sales_reporting.py`). Fully Billed means the invoiced grand total covers the order grand total.

## Not hooked

A search of `autods/` Python, client scripts, and DocType JSON found no Purchase Invoice or Payment Entry integration.

| ERPNext document | What the tree contains |
|---|---|
| Purchase Invoice | No hook, no mapper, and no controller reference. `Vehicle Cost Ledger.voucher_type` includes the label Purchase Invoice. No code writes that voucher type. The vehicle-item block covers Quotation, Sales Order, Delivery Note, and Purchase Receipt. Purchase Invoice is outside that block, so ERPNext can still submit one. That invoice posts creditors and the item's expense or asset account on its own. Nothing matches it to Vehicle Receiving or clears `stock_received_but_not_billed`. When the invoice debits the same vehicle inventory account the receiving journal already debited, inventory is debited twice. |
| Payment Entry | No hook and no field on the vehicle documents. A collection is an ERPNext Payment Entry against the Sales Invoice. ERPNext applies it. Vehicle Sales Order billing status does not read it, so cash received leaves Fully Billed and Not Billed unchanged. |

`default_supplier_account` is the creditors account a Purchase Invoice would credit. The receiving journal credits stock received but not billed instead.

## Left unchanged

Controllers, settings, and the cost-ledger formula stay as they are. A later posting change needs an accepted case before any edit: one inventory debit per received unit, a delivery journal that uses the COGS cost-ledger amount, and a Purchase Invoice that clears stock received but not billed into creditors. Payment Entry remains ERPNext's collection document against the Sales Invoice. None of those is a new ledger.

ADR-019 and ADR-020 are that case. The delivery journal uses the COGS ledger amount, and a Purchase Invoice debits stock received but not billed only when that receiving journal is submitted.

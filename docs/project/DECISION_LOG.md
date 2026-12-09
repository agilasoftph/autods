# Decision log

Decisions for Phase 0, accepted by the Chairperson on 9 December 2026 (Asia/Manila). Later cycles add rows. They do not silently replace these.

## ADR-001 — ERPNext keeps the books

AutoDS does not add a general ledger, a stock ledger, or a receivable subledger that can disagree with ERPNext. Vehicle Cost Ledger records why a unit's cost changed. Sales Invoice, Stock Entry, Journal Entry, Payment Entry, and the buying documents are the postings.

Alternative considered: post vehicle inventory only inside Vehicle Unit amounts. Rejected because the dealership still needs a balanced journal.

## ADR-002 — One Vehicle Unit

The canonical DocType is `autods/vehicle_sales/doctype/vehicle_unit`. Identity is `code`. Plate, engine, and chassis are unique when present. The unit is not an ERPNext Serial No and not ERPNext Vehicle. The Item is non-stock when `custom_vehicle_item` is set. Quantity is the presence of the unit, not a stock balance of one.

Alternative considered: put the vehicle back on Serial No and Delivery Note, as `docs/vehicle-sales-quotation-to-delivery-flow.md` describes. Rejected because the validators block that path and the delivery, receiving, and cost ledger already exist.

## ADR-003 — Do not delete the stub in this cycle

`autods/autods/doctype/vehicle_unit` stays on disk until the migration procedure in `MIGRATION_PLAN.md` is run on a copy and approved. Extending the stub is not allowed.

## ADR-004 — Five Frappe modules

Modules remain AutoDS, Vehicle Sales, Service, Spareparts, and Sales and Pricing. The twelve product areas are specifications, not module folders. A rename is a migrate and needs its own decision.

## ADR-005 — Sales reports follow Vehicle Delivery Note

The three sales performance reports read a submitted Vehicle Delivery Note first and a legacy Delivery Note when that is the only link. Historical rows stay visible.

## ADR-006 — Billing status uses the vehicle order header

`Vehicle Sales Order.update_billing_status` sums submitted Sales Invoices with `vehicle_sales_order` equal to the order. `Sales Invoice Item.sales_order` is an ERPNext Sales Order and is not evidence of this order.

## ADR-007 — Register Sales and Pricing

The module is listed in `modules.txt`. The DocTypes were already in the tree and were skipped on install.

## ADR-008 — Correct the council's description of the sale

`.cursor/agents/design.md`, `.cursor/rules/autods-council.mdc`, and `autods-panel/bot/skills/autods-domain/SKILL.md` now name the AutoDS vehicle documents. The council sequence is unchanged. The old flow document stays, with a superseded banner.

## ADR-009 — Navigation matches the blockers

Vehicle Sales links that opened Quotation, Sales Order, Delivery Note, or Purchase Receipt now open the AutoDS document that actually accepts a vehicle. Sales Invoice remains the revenue document.

## ADR-010 — Service Appointment includes System Manager

The permission row matches Job Card. Other role changes wait for an approved matrix. Reducing Service User rights is not part of this decision.

## ADR-011 — Settings use `issingle`

Vehicle Sales Settings, Spareparts Settings, and Sales and Pricing Settings had `is_single`, which does not set the DocType's single flag. The key is now `issingle`, consistent with Service Settings and with `get_cached_doc("Vehicle Sales Settings")`. Onboarding Step files are unchanged.

## ADR-012 — Phase 0 does not open Phase 1 features

No test-drive, registration, warranty-claim, financing, or trade-in DocType is added in the assessment cycle. The backlog is the queue.

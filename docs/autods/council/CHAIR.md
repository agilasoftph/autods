# Chair

**Role:** Chairperson / Chief Product Architect.  
**Date:** 9 December 2026 (Asia/Manila).  
**Tree:** `origin/develop` at `3abda7f` (pull request #136).  
**Site:** Frappe Cloud v16. Frappe `version-16`. ERPNext `version-16`.

This note is the chair’s record for the council folder. ADR-001 through ADR-012 in [docs/project/DECISION_LOG.md](../../project/DECISION_LOG.md) and ADR-P0R-001 through ADR-P0R-008 in [docs/autods/DECISION_LOG.md](../DECISION_LOG.md) stay in force. Later cycles add rows. They do not replace these.

## Current decision

Three constraints bind every later pull request.

1. **Extend ERPNext.** Customer, Supplier, Item, Warehouse, Company, stock, buying, selling, and accounts stay ERPNext documents. AutoDS stores the unit, the dealership sale, the workshop job, compatibility, and the automotive cost subledger. Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents post the money. Vehicle Cost Ledger explains a unit’s cost. It is a subledger beside the journal (ADR-001).

2. **One Vehicle Unit, in Vehicle Sales.** The canonical record is `autods/vehicle_sales/doctype/vehicle_unit`. The document name is `code`. Plate, engine, and chassis stay unique when present. The Item is non-stock when `custom_vehicle_item` is set. Quantity is the presence of the unit (ADR-002).

3. **The stub stays until a rehearsed migrate.** `autods/autods/doctype/vehicle_unit` remains on disk. Extending that folder is closed. Removal waits for the copied-site rehearsal in [MIGRATION_PLAN.md](../MIGRATION_PLAN.md): export a count and a checksum of `code`, `chassis_number`, and `status`; confirm which module’s JSON `tabDocType` stores; remove the stub only in a change that proves the sales JSON is the one migrate writes; re-count and match the codes. That rehearsal is still unsigned (ADR-003, B-05, A-1).

Frappe modules stay AutoDS, Vehicle Sales, Service, Spareparts, and Sales and Pricing. The twelve product areas stay specifications inside those modules (ADR-004).

**Citation.** `AGENTS.md` and `.cursor/rules/autods-architecture.mdc` cite `docs/project/`. `docs/autods/` is the independent reassessment from pull request #129. B-01 stays open. This note leaves `.cursor/rules/autods-architecture.mdc` and `.cursor/rules/autods-council.mdc` as they stand (ADR-P0R-001).

## Pull requests 129–136

Merged to `develop` on 9 December 2026 (Asia/Manila). The next cycle starts from `3abda7f` and leaves this list closed.

| PR | Merge | Manila time | What landed |
|---|---|---|---|
| [#129](https://github.com/agilasoftph/autods/pull/129) | `4478ede` | 18:06 | Independent Phase 0 reassessment under `docs/autods/`. Controllers, `patches.txt`, and `docs/project/` unchanged. Additive pointers in `AGENTS.md` and `README.md`. `.cursor/rules/autods-docs-location.mdc` is present and is not always applied. |
| [#130](https://github.com/agilasoftph/autods/pull/130) | `141f470` | 18:30 | GitHub CI pins Frappe `version-16` and ERPNext `version-16` on Python 3.14. The MariaDB 10.6 service is reached with TLS skipped. ADR-P0R-008 records the pin. B-02 and N-9 are met. |
| [#131](https://github.com/agilasoftph/autods/pull/131) | `e79fcf4` | 18:32 | Service Appointment imports `get_time`, `getdate`, and `today` from `frappe.utils.data`. |
| [#132](https://github.com/agilasoftph/autods/pull/132) | `b098919` | 18:41 | Job Card imports its numeric helper from `frappe.utils.data`. |
| [#133](https://github.com/agilasoftph/autods/pull/133) | `4cfbde6` | 18:45 | Repair Estimate imports `cint`, `flt`, `getdate`, and `today` from `frappe.utils.data`. |
| [#134](https://github.com/agilasoftph/autods/pull/134) | `9e4441b` | 18:48 | Remaining version-16 imports of those helpers move to `frappe.utils.data`, including Vehicle Sales and the offline test stubs. Identity, posting, and the stub folder are unchanged. |
| [#135](https://github.com/agilasoftph/autods/pull/135) | `d960d35` | 19:03 | Offline schedule tests stop replacing `frappe.utils.data` during discovery. |
| [#136](https://github.com/agilasoftph/autods/pull/136) | `3abda7f` | 19:11 | Server tests load ERPNext’s Customer Group, Territory, Item Group, and UOM fixtures. Job Card close tests call the real completion methods. Completed-job behavior stays as it was. |

Pull requests #131 through #136 are the repairs the version-16 pin required. They are closed with the pin. This note adds no quality-register result for the Server run on `3abda7f`.

## Next approved cycle

**Name:** Phase 1 core operations, first slice.  
**Queue:** the next-cycle list in [docs/project/PROJECT_STATUS.md](../../project/PROJECT_STATUS.md), after N-9, read with the gates in [DEVELOPMENT_BACKLOG.md](../DEVELOPMENT_BACKLOG.md).

N-9 / B-02 is already on `develop`. The slice that follows is the three items below, in this order. Each implementation pull request touches only its own surface. A feature is complete when its acceptance below is met and a row is written in [QUALITY_CONTROL_REGISTER.md](../QUALITY_CONTROL_REGISTER.md).

| Order | IDs | Approved work | Bound that stays in force |
|---|---|---|---|
| 1 | N-6, B-07 | Repair Order amounts the desk shows, and the amounts the payer invoice reads, come from `charges`. | `table_wlxj`, `insurance_bills`, and the other legacy repair child tables stay. Dropping them is A-2 and waits for a copied-site row count. |
| 2 | N-2, B-12 | On Vehicle Delivery Note cancel, a unit that still has a submitted Vehicle Sales Order stays Reserved for that order. A unit with no submitted order left becomes Available. | The controller follows this sentence. The current cancel path, which sets Reserved whenever the cancelled delivery is the one stored on the unit, is the defect this slice closes. |
| 3 | N-7 | `make_sales_order` on Vehicle Sales Quote, and the sibling mappers that create the next vehicle-sales document, require read permission on the source document. A user who cannot read the quote cannot call `make_sales_order`. | Service User and Service Manager are confirmed on the site before any role record is added (B-04). The wider matrix stays unapplied (A-4). |

### Held for a later decision

| ID | What a later row must contain before code |
|---|---|
| B-01 | One folder named as the set agents read. The always-apply rule changes only in a follow-up that the row allows. |
| B-03 | A keep, drop, or already-applied line for each of the four patch modules absent from `autods/patches.txt`. |
| B-04 | The site’s Service User and Service Manager, recorded by name. |
| B-05, A-1 | The signed Vehicle Unit rehearsal in the migration plan. |
| B-06 | One inventory debit per received unit, COGS at delivery, accessories through the cost ledger. Submitted journals stay as they are until that case is signed. |
| B-10 | Who may run `add_cost_to_vehicle_serial`, or a later requirement for a permission check. |
| B-11, N-3 | One Repair Order status list. The form and Open Repair Orders change together after the list is written. |
| A-3 | A mapped migrate before `code` stops being the chassis copied at receiving (ADR-P0R-005). |
| A-5 | An explicit series decision before Repair Order leaves `GR.#########`. |

N-1, N-4, N-5, N-8, N-10, N-11, and N-12 stay on [docs/project/DEVELOPMENT_BACKLOG.md](../../project/DEVELOPMENT_BACKLOG.md). They are later Phase 1 work. Warranty claim, financing application, trade-in, principal targets, registration, and a customer portal stay in Phases 2 and 3.

## Council use

Specialist notes in `docs/autods/council/` use this decision and this slice. Design that adds a second ledger, extends the stub, deletes the stub before the rehearsal, or points the always-apply rule at `docs/autods/` is outside the cycle. Where `docs/autods/` and `docs/project/` disagree, follow the code and [docs/project/DECISION_LOG.md](../../project/DECISION_LOG.md) until a human accepts B-01.

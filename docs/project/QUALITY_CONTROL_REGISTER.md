# Quality control register

**Cycle:** Phase 0, 9 December 2026 (Asia/Manila)  
**Reviewer stance:** Independent of the fact that the code runs. A query change is accepted only where the assertion matches the rule in `TEST_PLAN.md`.

## Evidence

| Feature | Tests executed | Passed | Failed | Defects | Status |
|---|---|---|---|---|---|
| Billing status thresholds and invoice SQL shape | `python3 -m unittest autods.vehicle_sales.test_sales_reporting` | 4 | 0 | None in these four tests | Testing complete for the pure rule. Not UAT |
| Sold-unit SQL includes Vehicle Delivery Note and legacy Delivery Note | Same module, `test_sold_unit_query_prefers_vehicle_delivery_note_and_keeps_legacy` | 1 | 0 | None | Testing complete for the SQL text. The report was not executed on MariaDB |
| Vehicle Sales navigation | JSON parse of the workspace and sidebar | Parse succeeded | 0 | None found in the edited JSON | Not a browser test |
| Service Appointment System Manager permission | Inspection of the permission array | Row present | — | — | Not migrated on a site |
| Settings `issingle` key | Inspection of the three DocType JSON files | Key is `issingle` | — | — | Not migrated on a site |
| Full AutoDS suite | Not run | — | — | Environment has no bench site | Not tested |
| Financial postings | Not re-executed | — | — | Open defects below remain | Not accepted as financially validated |

## Defects still open

| ID | Class | Finding |
|---|---|---|
| QC-01 | High | Vehicle Receiving can debit inventory through a Journal Entry while a later Purchase Invoice may debit it again. No code change this cycle |
| QC-02 | High | Repair Order header totals still include legacy bill tables that `make_sales_invoice` does not read |
| QC-03 | High | Sales User cannot read Vehicle Unit, and Repair Order is System Manager only, so the desks do not match the roles who do the work |
| QC-04 | Medium | Delivery cancel always sets the unit to Reserved |
| QC-05 | Medium | Open Repair Orders filters statuses the Repair Order Select does not contain |
| QC-06 | Medium | Addressed in the Job Card controller: the Material Request is submitted when permitted. Not re-tested on a site |
| QC-07 | Medium | Most whitelisted mappers do not call `has_permission` |
| QC-08 | Low | Vehicle Sales Quote requires a unit before the customer has chosen a car |
| QC-09 | Low | Repair Order status includes "Converted to RO" |

No critical defect was introduced by this cycle's diff. QC-01 through QC-03 were already in the code and block a production claim. They are not marked resolved.

## Phase 1 first slice

9 December 2026 (Asia/Manila). Offline tests, no site: `python3 -m unittest autods.service.test_repair_charge_amounts autods.vehicle_sales.test_delivery_cancel_status autods.vehicle_sales.test_mapper_permissions` (9 passed).

| Earlier ID | What the code does now |
|---|---|
| QC-02 | Repair Order header totals and payer invoice groups follow `charges`. Legacy bill tables stay. |
| QC-04 | Delivery cancel sets Reserved only when a submitted Vehicle Sales Order remains, otherwise Available. |
| QC-07 | Vehicle-sales mappers check source read before they load the document. Other whitelisted methods are unchanged. |

## N-10 Vehicle Profit

9 December 2026 (Asia/Manila). Offline tests, no site: `python3 -m unittest autods.vehicle_sales.test_sales_reporting` (7 passed, 0 failed).

The report is one row per delivered unit. Gross profit is submitted Sales Invoice `grand_total` where `custom_vehicle_sales` is set, minus submitted Vehicle Cost Ledger `amount` where `cost_type` is COGS, for the delivery company. Company and delivery-date filters are on the query. Journal posting is unchanged. The report was not executed on MariaDB.

## Service role records

9 December 2026 (Asia/Manila). Offline tests, no site: `python3 -m unittest autods.service.test_service_roles autods.service.test_estimate_approval` (12 passed, 0 failed).

`ensure_service_roles` inserts Service Manager and Service User when the Role name is missing. It leaves an existing Role unchanged, assigns neither role to a user, and adds no permission row. The roles were not created on a bench site in this run.

## N-5 Job Card Material Request submit

9 December 2026 (Asia/Manila). Offline tests, no site: `python3 -m unittest autods.service.test_job_card_material_request` (5 passed, 0 failed).

`create_material_request` still inserts one ERPNext Material Request of type Material Issue. `_submit_material_request_for_issue` calls `submit` only when `frappe.has_permission("Material Request", "submit", material_request)` is true. Otherwise the draft remains and the desk message says to submit it before issuing parts. `validate_incoming_material_demand` and `set_requested_qty` on the service Job Card return without reading the hidden `job_card_item` field and without creating a Stock Entry or a Journal Entry. A submitted Job Card can still store the request name on its spareparts rows. The Stock Entry mapper and its Material Issue purpose are unchanged. This was not run on a Frappe site.

## Release judgement

Phase 0 documentation and the reversible corrections are accepted as an assessment deliverable. The product is not UAT ready and not production ready.

# Quality control register

**Cycle:** Phase 0 reassessment. 9 December 2026 (Asia/Manila).  
**Tree:** `b1dda31`.  
**Execution:** No feature was tested. This cycle is assessment-only. The counts in [TEST_PLAN.md](TEST_PLAN.md) are source tokens, not results.

## Severities

| Severity | Meaning |
|---|---|
| Critical | Wrong money in the ledger, lost vehicle identity, or a posted document that cannot be cancelled safely. Blocks any production claim. |
| High | A core flow ends in the wrong status, a permission gap around a posting method, or two official amounts for the same job. |
| Medium | A report or label disagrees with the DocType, and a user can work around it. |
| Low | Naming, dead files, or docs that lag the code, with no operational mis-posting. |
| Enhancement | A capability that was never built. Not a defect in the current flow. |

## This cycle

| Check | Result |
|---|---|
| Application tests | Not run |
| Browser walkthrough | Not run |
| Migrate on a site | Not run |
| File inspection of DocTypes, hooks, patches, and controllers | Done. Findings are in [CURRENT_STATE_ASSESSMENT.md](CURRENT_STATE_ASSESSMENT.md) |

No feature is marked complete. No completion percentage is recorded.

## Open observations (not retested)

These are code-reading observations. They are not failed test cases. Severity is the Chairperson’s classification for the backlog, and it can change when a site is exercised.

| ID | Severity | Observation | Evidence | Next gate |
|---|---|---|---|---|
| QC-01 | High | Delivery cancel writes status Reserved when the unit still points at that delivery | `VehicleDeliveryNote._unlink_from_vehicle_unit` | B-12 |
| QC-02 | High | Repair Order status options and Open Repair Orders filters are different lists | `repair_order.json` Select. `open_repair_orders.py` excludes Completed and Cancelled. JS options include In Progress and Paint | B-11 |
| QC-03 | High | `add_cost_to_vehicle_serial` is whitelisted, has no permission call in the file, and targets stock valuation while vehicle items must be non-stock | `add_cost_to_vehicle_serial.py`, `validators.py` | B-06, B-10 |
| QC-04 | High | Receiving’s optional journal debits inventory with no Purchase Invoice match in the same controller | `vehicle_receiving.py` `_post_journal_entry` | B-06 |
| QC-05 | Medium | Legacy bill child tables are still amount-calculated beside `charges`, which is what the invoice uses | `repair_order.py` `calculate_child_table_amounts` and `calculate_totals`. `repair_order_invoice.py` | B-07 |
| QC-06 | Medium | Job Card parts request is inserted and not submitted | `job_card.py` `material_request.insert()` | A later explicit product rule |
| QC-07 | Medium | Service User and Service Manager are permission labels without Role records in the app | DocType JSON versus repository search | B-04 |
| QC-08 | Medium | Four patch modules are not in `patches.txt` | [MIGRATION_PLAN.md](MIGRATION_PLAN.md) | B-03 |
| QC-09 | Low | Repair Order series prefix remains `GR` | `repair_order.json` naming series | Administration decision |
| QC-10 | Low | Two documentation sets describe Phase 0 | `docs/autods/` is the cited set. `docs/project/DECISION_LOG.md` still holds ADR-001 through ADR-012. | ADR-P0R-010 |
| QC-11 | Enhancement | Customer Notice is ADR-038. The portal route is still unwired. | Desk notice only. `customer_portal.html` stays unwired. | Phase 3 |

## Previous cycle

Commit `b1dda31` recorded its own test note in `docs/project/QUALITY_CONTROL_REGISTER.md`. This register does not copy those pass counts. They were not reproduced here.

## Phase 1 first slice

Recorded 9 December 2026 (Asia/Manila) from the chair note in `docs/autods/council/CHAIR.md`. Offline tests, no site:

`python3 -m unittest autods.service.test_repair_charge_amounts autods.vehicle_sales.test_delivery_cancel_status autods.vehicle_sales.test_mapper_permissions`

9 tests, 0 failures.

| Acceptance | Result |
|---|---|
| N-6, B-07 | Repair Order customer, insurance, and warranty header totals, and the payer invoice groups, follow `charges`. `table_wlxj` and `insurance_bills` stay and are not recalculated as the amount source. |
| N-2, B-12 | On Vehicle Delivery Note cancel, the unit is Reserved only while the Vehicle Sales Order named on that delivery is still submitted. Otherwise Available. Another submitted order for the same unit does not reserve it. This decision does not change the controller. |
| N-7 | Vehicle-sales mappers call `require_source_read` before `get_mapped_doc` loads the source. A user without read on the quote cannot run `make_sales_order`. |

## Exit for Phase 0

The documentation set is the Phase 0 deliverable. The open table above is that reading. The first-slice section records the later code for N-6, N-2, and N-7. Closing any other row still requires a later cycle that runs the relevant test and writes the command output into this file.

## N-3 Repair Order status

Recorded 10 December 2026 (Asia/Manila) from ADR-016. Offline test, no site. The test reads DocType JSON and report sources. It does not import Frappe.

`python3 -m unittest autods.service.test_repair_order_status`

6 tests, 0 failures.

| Acceptance | Result |
|---|---|
| N-3, B-11, QC-02 | Repair Order status options are Draft, Submitted, Completed, Cancelled. Open Repair Orders keeps `docstatus in (0, 1)`, excludes Completed and Cancelled, and offers blank, Draft, and Submitted. Repair Orders by Status, Service Repair Order Summary, and Service Revenue Analysis offer that full list. Estimate options stay Draft, Submitted, Approved, Rejected, Converted to RO. No status column is dropped and no stored status is rewritten. |

## ADR-019 COGS journal amount

Recorded 10 December 2026 (Asia/Manila).

ADR-019. On Vehicle Delivery Note submit, the COGS Journal Entry amount is the Vehicle Cost Ledger row passed into `_post_cogs_journal_entry` (field `amount`). It is not a second read of Vehicle Unit `current_cost`. A missing row or an amount of zero or less skips the journal. Debit `cogs_account`, credit `vehicle_inventory_account`.

`python3 -m unittest autods.vehicle_sales.test_cogs_journal`

6 tests, 0 failures.

## ADR-020 Draft receiving journal

Recorded 10 December 2026 (Asia/Manila).

ADR-020. A receiving Journal Entry owns the vehicle-inventory debit only when `docstatus` is 1. On a vehicle line that would debit the receiving inventory account or the company inventory account, a draft journal leaves the account unchanged and stops the Purchase Invoice. The message names the journal. A posted journal still points that line at stock received but not billed. This app does not insert a GL Entry.

`python3 -m unittest autods.vehicle_sales.test_purchase_invoice_inventory`

20 tests, 0 failures.

## ADR-031 Warranty Claim slice

Recorded 10 December 2026 (Asia/Manila).

ADR-031. Warranty Claim links a Sold Vehicle Unit and a Repair Order that names that unit. Status is Draft, then Submitted. Cancel returns the claim to Draft. A Sales Invoice link is the only money field. The claim stores no amount and inserts no ledger row. The test reads the DocType JSON and the controller, and imports `warranty_claim_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_warranty_claim`

10 tests, 0 failures.

## ADR-032 Trade In slice

Recorded 10 December 2026 (Asia/Manila).

ADR-032. Trade In links a Vehicle Sales Order that names the unit being sold and a different acquired Vehicle Unit. Status is Draft, then Submitted. Cancel returns the trade-in to Draft. A Sales Invoice link is the only money field. The trade-in stores no amount and inserts no ledger row. The test reads the DocType JSON and the controller, and imports `trade_in_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_trade_in`

10 tests, 0 failures.

## ADR-033 Financing slice

Recorded 10 December 2026 (Asia/Manila).

ADR-033. Financing links a Vehicle Sales Order that names a Vehicle Unit. Status is Draft, then Submitted. Cancel returns the record to Draft. A Sales Invoice link is the only money field. The record stores no amount and inserts no ledger row. The test reads the DocType JSON and the controller, and imports `financing_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_financing`

9 tests, 0 failures.

## ADR-034 Registration slice

Recorded 10 December 2026 (Asia/Manila).

ADR-034. Registration links a Sold Vehicle Unit. Status is Draft, then Submitted. Cancel returns the registration to Draft and does not change the unit. A Sales Invoice link is the only money field. The registration stores no amount and inserts no ledger row. The test reads the DocType JSON and the controller, and imports `registration_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_registration`

18 tests, 0 failures.

## ADR-035 Trade In appraisal facts

Recorded 10 December 2026 (Asia/Manila).

ADR-035. Trade In stores an optional odometer, an optional condition, and an encumbered check. The allowance is not a column. A Sales Invoice link is the only money field. Supplier versus Customer stays open. The test reads the DocType JSON and the controller, and imports `trade_in_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_trade_in`

11 tests, 0 failures.

## ADR-036 Financing lender

Recorded 10 December 2026 (Asia/Manila).

ADR-036. Financing requires a Financing Institution. Down payment, proceeds, and amortization are not columns. A Sales Invoice link is the only money field. The test reads the DocType JSON and the controller, and imports `financing_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_financing`

10 tests, 0 failures.

## ADR-037 Registration fee and authority names

Recorded 10 December 2026 (Asia/Manila).

ADR-037. Registration does not store a fee. LTO, OR, and CR are not labels, links, or statuses. A Sales Invoice link is the only money field. Status stays Draft, then Submitted. The test reads the DocType JSON and the controller, and imports `registration_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_registration`

19 tests, 0 failures.

## ADR-038 Customer Notice slice

Recorded 10 December 2026 (Asia/Manila).

ADR-038. Customer Notice names one Service Appointment or one Sales Invoice. The customer stays on that document. Status is Draft, then Submitted. A Sales Invoice link is the only money field, and only when that invoice is the event. The notice stores no amount, sends no message, and inserts no ledger row. `customer_portal.html` stays unwired. `user_data_fields` stays commented. The test reads the DocType JSON and the controller, and imports `customer_notice_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_customer_notice`

24 tests, 0 failures.

## ADR-039 Send the Customer Notice

Recorded 10 December 2026 (Asia/Manila).

ADR-039. Submit queues one `frappe.sendmail` to `Customer.email_id`. The address is not stored. `delayed=True`. `add_unsubscribe_link=0`. No custom enqueue. Save and Cancel do not send. A cancelled event and a cancelled notice are separate sentences. The form intro is not saved. No new column, module, icon, or workspace. `customer_portal.html` stays unwired. The test reads the JSON, the controller, and the form script, and imports `customer_notice_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_customer_notice`

48 tests, 0 failures.

## ADR-040 Customer Notice website route

Recorded 10 December 2026 (Asia/Manila).

ADR-040. `/customer-notice` is the portal session: a logged-in website user with a Portal User row on a Customer. Guest is redirected to login before a database read. The page lists submitted notices for those customers only, one ADR-039 sentence each. No new column, module, icon, or workspace. `hooks.py` is not edited. `customer_portal.html` stays unwired. `user_data_fields` stays commented. Principal targets stay out. The test reads the www files and imports `customer_notice_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_customer_notice`

63 tests, 0 failures.

## ADR-041 Principal Target slice

Recorded 10 December 2026 (Asia/Manila).

ADR-041. Principal Target names one Vehicle Make. Status is Draft, then Submitted. A Sales Invoice link is the only money field. Quantity, incentive, and holdback are not fields. No new module, icon, or workspace. The test reads the DocType JSON and the controller, and imports `principal_target_rules`, which does not import Frappe.

`python3 -m unittest autods.vehicle_sales.test_principal_target`

16 tests, 0 failures.

## ADR-055 Customer repair history

Recorded 12 December 2026 (Asia/Manila).

ADR-055. `/repair-history` lists submitted Repair Orders for a Portal User: `docstatus` 1 and status Draft, Submitted, or Completed. A submitted order whose status is still Draft is shown because ADR-028 does not rewrite status. Cancelled and `docstatus` 0 and 2 are absent. Guest and a blank user are redirected before a query. No amount, plate, chassis, engine, address, email, mobile, odometer, advisor, or customer name. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Customer Notice is unchanged. No commission DocType. The test reads the www files and imports `repair_history_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_repair_history`

31 tests, 0 failures.

## ADR-056 Customer warranty details

Recorded 12 December 2026 (Asia/Manila).

ADR-056. `/warranty-details` lists a submitted Warranty Claim for a Portal User only when the Repair Order named on the claim belongs to that customer. Status Draft and cancelled claims are absent. The line is the claim name, the repair order, the failure date, the coverage text, and Submitted. No amount, plate, chassis, engine, unit name, or Sales Invoice. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Repair history is unchanged. No commission DocType. The test reads the www files and imports `warranty_details_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_warranty_details`

21 tests, 0 failures.

## ADR-057 Customer insurance records

Recorded 12 December 2026 (Asia/Manila).

ADR-057. `/insurance-records` lists a Portal User's submitted Repair Orders that store a claim number or an insurer. Status Draft, Submitted, or Completed with `docstatus` 1 is included. Cancelled and `docstatus` 0 and 2 are absent. An order with neither fact is absent. The line is the order name, the claim number, the insurer, and the status. No amount, plate, chassis, or engine. The Insurance master is not read. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Repair history and warranty details are unchanged. No commission DocType. The test reads the www files and imports `insurance_records_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_insurance_records`

15 tests, 0 failures.

## ADR-058 Customer appointment request

Recorded 12 December 2026 (Asia/Manila).

ADR-058. `/appointment-request` inserts one draft Service Appointment for a Portal User's own customer. Status is Scheduled. The page does not submit it. A posted customer that is not one of that login's Portal User parents is rejected. Expected completion is the appointment date. The list shows that customer's appointments only. No amount, plate, advisor, or mobile. No Website User row. `ignore_permissions` runs only after the rules accept the request. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Next PMS stays unbuilt. No commission DocType. The test reads the www files and imports `appointment_request_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_appointment_request`

15 tests, 0 failures.

## ADR-059 Customer next PMS

Recorded 12 December 2026 (Asia/Manila).

ADR-059. Optional Next PMS Date on Repair Order. `/next-pms` shows one date for the Portal User's own submitted repair orders. No amount. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Principal Management later. No commission DocType. The test reads the www files and imports `next_pms_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_next_pms`

26 tests, 0 failures.

## ADR-060 Principal Management

Recorded 13 December 2026 (Asia/Manila).

ADR-060. Principal Management is a Frappe module. The desktop icon opens its sidebar and its 12-column workspace. The shortcuts and the card link Vehicle Make and Principal Target. Those DocTypes stay in Vehicle Sales. No new DocType. No amount. No dock button. `hooks.py` is not edited. No commission DocType. The test reads the JSON and does not import Frappe.

`python3 -m unittest autods.test_principal_management autods.test_desk_layout`

10 tests, 0 failures.

## ADR-096 Service Template warehouse

Recorded 18 December 2026 (Asia/Manila).

ADR-096. A shared Service Template warehouse is copied onto a Repair Estimate or a Repair Order only when it is an enabled leaf of the company stored on that document. A warehouse of another company, a disabled warehouse, a group warehouse, or a warehouse loaded with no company is omitted, and the load names the warehouse to set. Saving the estimate or the order rejects any other warehouse. A blank warehouse stays blank and is not replaced. Material Request creation still rejects another company's warehouse, and also rejects a disabled or group warehouse. No new DocType. No new field. `hooks.py` is not edited. Offline test, no site. The test imports `template_warehouse_rules`, which does not import Frappe.

`python3 -m unittest autods.service.test_template_warehouse`

7 tests, 0 failures.

## ADR-110 Principal Settings brand

Recorded 21 December 2026 (Asia/Manila).

ADR-110. Principal Settings holds Brand. The desk icon name is that brand. The existing Desktop Icon stays named Principal Management and still opens the Principal Management sidebar. No second icon. Vehicle Make and Principal Target stay in Vehicle Sales. No amount. Offline test, no site. The test reads the JSON and imports `principal_settings_rules`, which does not import Frappe.

`python3 -m unittest autods.test_principal_management autods.test_desk_layout autods.test_desk_documentation`

19 tests, 0 failures.

## ADR-114 Principal Management connection

Recorded 21 December 2026 (Asia/Manila).

ADR-114. Principal Management connects to the principal ERPNext. Warranty Claim stays in Service. Principal Order stores no rate. Catalog Accept writes the existing master. Recall create leaves Repair Order company blank. No second ledger. No dock button. Offline test, no site. The tests read JSON and controller source and import `principal_sync_rules`, which does not import Frappe. Bench tests were not run. The feature is not marked complete.

`python3 -m unittest autods.test_principal_management autods.principal_management.test_principal_sync autods.vehicle_sales.test_principal_target autods.service.test_warranty_claim autods.service.test_repair_order_facts autods.test_desk_layout autods.test_desk_documentation autods.test_connections_tabs autods.vehicle_sales.test_discount_approval autods.vehicle_sales.test_vin_decode autods.vehicle_sales.test_test_drive autods.vehicle_sales.test_assignment autods.vehicle_sales.test_pre_delivery_inspection autods.vehicle_sales.test_release_authorization autods.service.test_workshop_load_suggestion autods.spareparts.test_parts_demand_suggestion autods.service.test_customer_notice autods.service.test_next_pms autods.service.test_customer_portal autods.service.test_job_card_order_company autods.vehicle_sales.test_vehicle_unit_ownership autods.test_master_code_rename autods.service.test_warranty_details autods.service.test_warranty_claim_invoice_reconciliation`

463 tests, 0 failures.

## ADR-115 Pre-Delivery Inspection checklist

Recorded 22 December 2026 (Asia/Manila).

ADR-115. Pre-Delivery Inspection has a Checklist table loaded from Delivery Checklist Item. Sales User may read that master. The delivery checklist stays on Vehicle Delivery Note. Submit does not require every line ticked. No amount. Offline test, no site. The test reads the JSON, the controller, and the form script, and it imports `pre_delivery_inspection_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.test_principal_management autods.principal_management.test_principal_sync autods.vehicle_sales.test_principal_target autods.service.test_warranty_claim autods.service.test_repair_order_facts autods.test_desk_layout autods.test_desk_documentation autods.test_connections_tabs autods.vehicle_sales.test_discount_approval autods.vehicle_sales.test_vin_decode autods.vehicle_sales.test_test_drive autods.vehicle_sales.test_assignment autods.vehicle_sales.test_pre_delivery_inspection autods.vehicle_sales.test_release_authorization autods.service.test_workshop_load_suggestion autods.spareparts.test_parts_demand_suggestion autods.service.test_customer_notice autods.service.test_next_pms autods.service.test_customer_portal autods.service.test_job_card_order_company autods.vehicle_sales.test_vehicle_unit_ownership autods.test_master_code_rename autods.service.test_warranty_details autods.service.test_warranty_claim_invoice_reconciliation`

473 tests, 0 failures.

## ADR-116 Vehicle Unit photo gallery

Recorded 22 December 2026 (Asia/Manila).

ADR-116. Vehicle Unit Details shows attachment photos on the left, with previous, next, a larger view, and Add Photo. An empty gallery shows a car placeholder. Plate, status, summary, and the existing fields stay on the right. Comments and Activity stay under the form. Status strings stay Available, Reserved, Sold, and In Service. No new DocType. No new field.

`python3 -m unittest autods.vehicle_sales.test_vehicle_unit_form`

4 tests, 0 failures.

Browser pass on a local Frappe 16 / ERPNext 16 desk: MRC1129 with photos, NOPHOTO placeholder, field save, gallery flip, lightbox, Add Photo, live attach and remove, Comments and Activity, and the other Vehicle Unit tabs. Bench integration tests were not run.

## ADR-117 Principal app API and webhook

Recorded 22 December 2026 (Asia/Manila).

ADR-117. Principal Management publishes a least-privilege export and posts delivery and claim webhooks to a separate AutoDS Principal site. Principal Settings keeps Brand and adds Site Identifier and Dealer Code. A principal decision writes Repair Order `principal_decision`. A target writes a Draft Principal Target quantity. Warranty Claim stays in Service. No second ledger. Offline test, no site. The test imports `principal_export_rules`, which does not import Frappe. Bench tests were not run. The feature is not marked complete.

`python3 -m unittest autods.principal_management.test_principal_export autods.principal_management.test_principal_sync autods.test_principal_management autods.test_desk_documentation`

24 tests, 0 failures.

## ADR-118 Principal webhook replaces generic claim upsert

Recorded 22 December 2026 (Asia/Manila).

ADR-118. Warranty Claim submit posts the principal webhook. Hourly Auto Sync posts the current export. `get_export` may return empty lists. Bench tests were not run. The feature is not marked complete.

## ADR-127 Service Appointment amend

Recorded 22 December 2026 (Asia/Manila).

ADR-127. A cancelled Service Appointment can be amended. Amended From names the cancelled appointment. The new draft starts as Scheduled. Status and Cancellation Reason are not copied. Repair Estimate and Repair Order stay uncopied. Offline test, no site. The test reads the JSON, the controller, and the desk page, and it imports `service_appointment_amend_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_service_appointment_amend autods.test_desk_documentation`

14 tests, 0 failures.

## ADR-128 Service Appointment cancel reason

Recorded 22 December 2026 (Asia/Manila).

ADR-128. Cancel of a submitted Service Appointment asks for Cancellation Reason, stores it, and shows it read only after cancel. A blank reason is rejected. The field stays hidden on draft and submitted appointments. No-show stays a separate status. No new DocType. No new field. Offline test, no site. The test reads the JSON, the controller, and the form script, and it imports `service_appointment_cancel_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_service_appointment_cancel`

7 tests, 0 failures.

## ADR-150 Service Appointment Repair Order unit

Recorded 23 December 2026 (Asia/Manila).

ADR-150. A Service Appointment that names a Repair Order checks that Repair Order's Vehicle Unit on save and again before submit. A mismatch is rejected. A blank unit is not filled from the Repair Order. ADR-149 is taken by open pull request 350, so this change records ADR-150. Spareparts Request was left unchanged. Offline test, no site. The test reads the controller and the decision logs, and it imports `appointment_repair_order_unit_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_appointment_repair_order_unit`

8 tests, 0 failures.

## ADR-149 Repair Estimate Repair Order unit

Recorded 23 December 2026 (Asia/Manila).

ADR-149. A Repair Estimate that names a Repair Order checks that Repair Order's Vehicle Unit on save and again before submit. A mismatch is rejected. A blank unit is not filled from the Repair Order. ADR-148 is taken by open pull request 349, so this change records ADR-149. Spareparts Request was left unchanged. Offline test, no site. The test reads the controller and the decision logs, and it imports `estimate_repair_order_unit_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_estimate_repair_order_unit`

8 tests, 0 failures.

## ADR-152 Service Appointment Repair Estimate unit

Recorded 23 December 2026 (Asia/Manila).

ADR-152. A Service Appointment that names a Repair Estimate checks that Repair Estimate's Vehicle Unit on save and again before submit. A mismatch is rejected. A blank unit is not filled from the Repair Estimate. ADR-135, ADR-138, ADR-142, ADR-147, ADR-149, and ADR-150 are on develop. ADR-151 is taken by open pull request 352, so this change records ADR-152. Spareparts Request was left unchanged. Offline test, no site. The test reads the controller and the decision logs, and it imports `appointment_repair_estimate_unit_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_appointment_repair_estimate_unit`

8 tests, 0 failures.

## ADR-153 Service Appointment Repair Estimate company

Recorded 23 December 2026 (Asia/Manila).

ADR-153. A Service Appointment that names a Repair Estimate checks that Repair Estimate's company on save and again before submit. A mismatch is rejected. A blank company is not filled from the Repair Estimate. ADR-142 is on develop after pull request 339. ADR-147 is on develop after pull request 346. ADR-149 is on develop after pull request 350. ADR-152 is on develop after pull request 353. ADR-151 is taken by open pull request 352, so this change records ADR-153. Spareparts Request was left unchanged. Offline test, no site. The test reads the controller and the decision logs, and it imports `appointment_repair_estimate_company_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_appointment_repair_estimate_company`

8 tests, 0 failures.

## ADR-154 Trade In customer

Recorded 23 December 2026 (Asia/Manila).

ADR-154. Trade In stores an optional Customer, the person selling the used vehicle. Blank stays blank. When set, the Customer must exist. The customer is not copied onto the Vehicle Unit. No Supplier and no allowance amount. ADR-151 is taken by open pull request 352, so this change records ADR-154. Offline test, no site. The test reads the DocType JSON and the controller, and imports `trade_in_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.vehicle_sales.test_trade_in`

13 tests, 0 failures.

## ADR-155 Registration and financing cover

Recorded 23 December 2026 (Asia/Manila).

ADR-155. Registration stores optional Temporary Authority, Security Interest, and Compulsory Cover. Security Interest links to Financing when set. Compulsory Cover links to Insurance Company when set. Blank stays blank. No fee. No Customer. LTO, OR, and CR are not labels. Financing stores the same country-neutral Security Interest as optional text. Down payment and proceeds stay on the one Sales Invoice. No second invoice and no ERPNext loan tool. Offline test. The test reads the DocType JSON and the controller, and imports `registration_rules` and `financing_rules`, which do not import Frappe. A local site showed those labels on the new Registration and Financing forms. Bench tests were not run. The feature is not marked complete.

`python3 -m unittest autods.vehicle_sales.test_registration autods.vehicle_sales.test_financing`

52 tests, 0 failures.

## ADR-159 Warranty coverage and reimbursement

Recorded 23 December 2026 (Asia/Manila).

ADR-159. On submit, a Warranty Claim outside the matching Principal Coverage Rule months or distance is rejected. A blank coverage value stays blank. A reimbursement Payment Entry that does not match the warranty Sales Invoice already linked on the claim is rejected. The claim stores no Currency amount. No reimbursement ledger. ADR-155 is on develop after pull request 356. ADR-151 is taken by open pull request 352. ADR-154 is taken by open pull request 355. ADR-156 is taken by open pull request 357. ADR-157 is taken by open pull request 358. ADR-158 is taken by open pull request 360. Offline test, no site. The tests import `warranty_claim_coverage_rules` and `warranty_reimbursement_rules`, which do not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_warranty_claim_coverage`

8 tests, 0 failures.

`python3 -m unittest autods.service.test_warranty_reimbursement`

6 tests, 0 failures.

## ADR-161 Workshop parts demand uses Material Request

Recorded 23 December 2026 (Asia/Manila).

ADR-161. Spareparts Request and Spareparts Request Item are removed. Workshop parts demand stays on Material Request. Job Card `create_material_request` stays. Job Card Spareparts Request stays. Service navigation points at Material Request. Migrate copies an open Spareparts Request with items onto a draft Material Request, then deletes the Spareparts Request DocTypes. The copy does not submit the Material Request and does not issue stock. ADR-135 on develop is the Repair Estimate Repair Order company. ADR-160 is Lead replaces Vehicle Lead. Offline test, no site. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.test_principal_management autods.principal_management.test_principal_sync autods.vehicle_sales.test_principal_target autods.service.test_warranty_claim autods.service.test_repair_order_facts autods.test_desk_layout autods.test_desk_documentation autods.test_connections_tabs autods.vehicle_sales.test_discount_approval autods.vehicle_sales.test_vin_decode autods.vehicle_sales.test_test_drive autods.vehicle_sales.test_assignment autods.vehicle_sales.test_pre_delivery_inspection autods.vehicle_sales.test_release_authorization autods.service.test_workshop_load_suggestion autods.spareparts.test_parts_demand_suggestion autods.service.test_customer_notice autods.service.test_next_pms autods.service.test_customer_portal autods.service.test_job_card_order_company autods.vehicle_sales.test_vehicle_unit_ownership autods.test_master_code_rename autods.service.test_warranty_details autods.service.test_warranty_claim_invoice_reconciliation autods.service.test_spareparts_job_card_order autods.service.test_spareparts_company autods.service.test_template_warehouse autods.service.test_job_card_material_request autods.vehicle_sales.test_sales_reporting autods.crm.test_vehicle_lead_retirement autods.service.test_appointment_repair_estimate_company autods.service.test_appointment_repair_estimate_unit autods.service.test_appointment_repair_order_company autods.service.test_appointment_repair_order_unit autods.service.test_appointment_unit_company autods.service.test_estimate_repair_order_company autods.service.test_estimate_repair_order_unit autods.service.test_estimate_unit_company autods.service.test_gate_pass_job_card_company autods.service.test_gate_pass_unit_company autods.service.test_job_card_unit_company autods.service.test_order_unit_company autods.service.test_shopfloor_job_card_company autods.service.test_shopfloor_unit_company autods.service.test_warranty_claim_coverage autods.service.test_warranty_claim_repair_order_company autods.service.test_warranty_claim_unit_company autods.service.test_warranty_reimbursement autods.vehicle_sales.test_trade_in autods.vehicle_sales.test_registration autods.vehicle_sales.test_financing`

728 tests, 0 failures.

## ADR-157 Trade In journal entry

Recorded 23 December 2026 (Asia/Manila).

ADR-157. Trade In stores an optional Journal Entry for the allowance. Blank stays blank. When set, the Journal Entry must exist and must not be cancelled. The desk types that Journal Entry. Trade In does not write it. No allowance amount and no Currency field. The Customer link from ADR-154 stays. ADR-154, ADR-155, ADR-156, ADR-159, ADR-160, and ADR-161 are on develop. ADR-151 is taken by open pull request 352, so this change records ADR-157. Offline test, no site. The test reads the DocType JSON and the controller, and imports `trade_in_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.vehicle_sales.test_trade_in`

14 tests, 0 failures.

## ADR-158 Filtered Principal desk links

Recorded 23 December 2026 (Asia/Manila).

ADR-158. Spareparts opens Principal Order filtered to Parts and Principal Catalog Row filtered to Item. Vehicle Sales opens Principal Catalog Row filtered to Make, Model, and Variant. Principal Management keeps the unfiltered lists. ADR-154 is on develop after pull request 355. ADR-155 is on develop after pull request 356. ADR-156 is on develop after pull request 357. ADR-159 is on develop after pull request 361. ADR-160 is on develop after pull request 340. ADR-161 is on develop after pull request 345. ADR-157 is on develop after pull request 358. ADR-151 is taken by open pull request 352. Offline test, no site. The test reads the desk JSON, the list scripts, and the decision logs. The feature is not marked complete.

`python3 -m unittest autods.test_principal_desk_filters autods.test_principal_management autods.test_desk_layout autods.vehicle_sales.test_principal_target`

34 tests, 0 failures.

## ADR-162 One Repair Order per Service Appointment

Recorded 23 December 2026 (Asia/Manila).

ADR-162. One Service Appointment keeps one Repair Order. Creating the order from the estimate writes it onto the appointment. The appointment refuses a second order when the estimate or an existing order already names that visit. ADR-135 on develop is the Repair Estimate Repair Order company. Offline test, no site. The test reads the JSON, the controllers, and the form script, and it imports `appointment_repair_order_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_appointment_repair_order autods.test_desk_documentation autods.service.test_appointment_company autods.service.test_appointment_repair_order_unit autods.service.test_appointment_repair_order_company`

39 tests, 0 failures.

## ADR-151 Vehicle Sales Quote leftover history

Recorded 23 December 2026 (Asia/Manila).

ADR-151. A cancelled Vehicle Sales Quote stays. A draft may be deleted. Draft delete clears that quote's timeline rows and keeps the series number. A patch removes leftover timeline rows whose quote name is gone. The Activity list stays the Frappe timeline. ADR-162 is One Repair Order per Service Appointment on develop. Offline test, no site. The test reads the JSON, the controller, the form script, and the patch, and it imports `vehicle_sales_quote_history_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.vehicle_sales.test_vehicle_sales_quote_history autods.vehicle_sales.test_vehicle_sales_quote_unit autods.test_desk_documentation`

29 tests, 0 failures.

## ADR-163 Vehicle Sales Quote sold unit

Recorded 23 December 2026 (Asia/Manila).

ADR-163. A Vehicle Sales Quote cannot name a Sold Vehicle Unit. The quote list hides Sold units. Available, Reserved, and In Service stay quotable. A blank unit stays allowed. ADR-151 is Vehicle Sales Quote leftover history on develop. Offline test, no site. The test reads the controller and the form script, and it imports `vehicle_sales_quote_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.vehicle_sales.test_vehicle_sales_quote_sold autods.vehicle_sales.test_vehicle_sales_quote_unit autods.vehicle_sales.test_vehicle_sales_quote_history`

29 tests, 0 failures.

`autods.test_desk_documentation` still fails on current develop as well: `repair-diagnostic.md` does not match the desk documentation renderer.

## ADR-164 Repair Estimate status is read only

Recorded 28 December 2026 (Asia/Manila).

ADR-164. Repair Estimate Status is read only. Submit, Approve, and Create Repair Order set it. A save cannot change Status. ADR-163 is Vehicle Sales Quote sold unit on develop. Offline test, no site. The test reads the DocType JSON, the controller, and the decision logs. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_estimate_approval autods.service.test_repair_order_status autods.test_desk_documentation.TestDeskDocumentation.test_procedures_for_quote_estimate_parts_and_units`

28 tests, 0 failures.

## ADR-165 Inspected By stores Employee

Recorded 28 December 2026 (Asia/Manila).

ADR-165. Inspected By on Service Inspection, Repair Estimate Service Inspection, and Repair Order Service Inspection stays a Link to Employee. A blank Service Inspection uses the current user's Employee. A login user is mapped to that Employee. A login with no Employee is not stored. Repair Estimate and Repair Order map Inspected By before the Employee link check, and they also map the linked Service Inspection so fetch_from does not copy a login back onto the row. A migrate patch rewrites stored login values. ADR-164 is Repair Estimate status is read only on develop. Offline test, no site. The test reads the controllers, the form scripts, the patch, and the decision logs, and it imports `inspected_by_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_inspected_by`

10 tests, 0 failures.

`autods.test_desk_documentation` still fails on current develop as well: `repair-diagnostic.md` does not match the desk documentation renderer.

## ADR-166 Repair Order budget column

Recorded 28 December 2026 (Asia/Manila).

ADR-166. A registered Repair Order dimension is rechecked so Budget and the other accounting DocTypes have `repair_order`. A missing field is added by the ERPNext dimension installer. A field whose database column is missing is synced. Install and migrate recheck Vehicle Unit and Repair Order. The budget check stays. A parts Purchase Order is not given a Repair Order. ADR-165 is Inspected By stores Employee on develop. Offline test, no site. The test reads the repair helper, the patches, the hooks, and the decision logs. Bench tests were not run. The desk was not opened. Purchase Order submit on a site was not run. The feature is not marked complete.

`python3 -m unittest autods.accounts.test_dimension_repair`

6 tests, 0 failures.

## ADR-167 Repair Estimate concern copy

Recorded 28 December 2026 (Asia/Manila).

ADR-167. Create Repair Order from a submitted Repair Estimate copies valid Concern and Diagnostic rows onto the new order. The converter reloads the stored estimate. A blank row is skipped. A new Repair Order that names the estimate and has no valid concern rows copies them the same way. ADR-166 is the Repair Order budget column on develop. Offline test, no site. The test reads the controllers, the form script, and the decision logs, and it imports `estimate_concern_copy`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_estimate_concern_copy`

9 tests, 0 failures.

## ADR-168 Repair Estimate inspection link

Recorded 28 December 2026 (Asia/Manila).

ADR-168. Create Repair Order from a submitted Repair Estimate copies the Service Inspection rows and sets Repair Order on each linked Service Inspection that is blank or already names this order. A Service Inspection named on a different Repair Order stays. A migrate links inspections already named on the Repair Order or the converted estimate. A draft Repair Order receives missing estimate inspection rows. A submitted Repair Order is not rewritten. ADR-167 is the Repair Estimate concern copy on develop. Offline test, no site. The test reads the controller, the sync helper, the patch, and the decision logs, and it imports `estimate_inspection_link`, which does not import Frappe. A local desk check converted Repair Estimate RE-000000005 to Repair Order GR000000004: the Inspection tab listed SI000000004, the picker offered that inspection, and the Service Inspection Repair Order field stored GR000000004. Bench tests were not run. The feature is not marked complete.

`python3 -m unittest autods.service.test_estimate_inspection_link`

11 tests, 0 failures.

## ADR-169 Principal identity, claim export diagnostics

Recorded 28 December 2026 (Asia/Manila).

ADR-169. Principal Settings requires Site Identifier and Dealer Code when Principal integration is active. Auto Sync is not the integration flag. Warranty Claim export still requires Failure Date. Export Diagnostics names skipped records. A blank claim make may fall back only from the same vehicle. ADR-168 is the Repair Estimate inspection link on develop. Offline test, no site. The tests import `principal_export_rules`, which does not import Frappe. Bench tests were not run. Production records were not read. The live MAZDA Warranty Claim skip reason was not confirmed on the dealer site. The feature is not marked complete.

`python3 -m unittest autods.principal_management.test_principal_export autods.principal_management.test_principal_sync autods.principal_management.test_integration_e2e autods.test_principal_management`

51 tests, 0 failures.

## ADR-170 Job Card Repair Order required

Recorded 29 December 2026 (Asia/Manila).

ADR-170. A Job Card must name a Repair Order. Save and Submit reject a blank Repair Order with “Repair Order is required.” A named Repair Order that does not exist is rejected. Existing submitted Job Cards are not rewritten. ADR-169 is Principal identity and claim export diagnostics on develop. Offline test, no site. The test reads the Job Card DocType, controller, and desk page, and it imports `job_card_repair_order_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_job_card_repair_order autods.service.test_job_card_order_company autods.service.test_job_card_order_unit autods.service.test_job_card_unit_company`

32 tests, 0 failures.

`autods.test_desk_documentation.TestDeskDocumentation.test_pages_on_disk_match_the_renderer` still fails on current develop as well: `repair-diagnostic.md` does not match the desk documentation renderer. The Job Card page matches.

## ADR-171 One Repair Order per Repair Estimate

Recorded 29 December 2026 (Asia/Manila).

ADR-171. Saving a Repair Order that names a Repair Estimate is rejected when another Repair Order that is not cancelled already names that estimate. The message names the existing Repair Order. The same check runs before submit. Saving the same order again stays allowed. A cancelled order does not block a new one. A Repair Order with no estimate stays allowed. Existing duplicate orders are not rewritten. ADR-170 is the Job Card Repair Order required record on develop. Offline test, no site. The test reads the Repair Order controller and imports `order_estimate_duplicate_rules`, which does not import Frappe. Bench tests were not run. The desk was not opened. The feature is not marked complete.

`python3 -m unittest autods.service.test_order_estimate_duplicate autods.service.test_order_estimate_unit autods.service.test_order_estimate_company autods.service.test_appointment_repair_order`

32 tests, 0 failures.

## ADR-172 Service Inspection template load persists

Recorded 30 December 2026 (Asia/Manila).

ADR-172. Load from Template on a saved draft Service Inspection copies the template rows, saves them, and keeps them after reload. Each loaded row starts as Pending. An unsaved inspection is refused. A Completed or Rejected inspection is refused. An inspection that already has items keeps those rows and their results. ADR-171 is One Repair Order per Repair Estimate on develop. Offline test, no site. The test reads the Service Inspection controller and form script, and it imports `service_inspection_template_load`, which does not import Frappe. A local desk check loaded template 10-Point Safety Check onto Service Inspection SI000000003: after the click and after a page reload the form listed Brakes, Tires, Lights, Horn, Wipers, Mirrors, Seat belts, Battery, Fluids, and Leaks, each Result Pending, and Overall Result Pending. Bench integration tests were not run. The feature is not marked complete.

`python3 -m unittest autods.service.test_service_inspection_template_load`

9 tests, 0 failures.

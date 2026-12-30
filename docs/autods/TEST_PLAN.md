# Test plan

This plan says what to run later. **This assessment ran nothing.** No pass, fail, or coverage figure is claimed.

## What exists

Frappe integration tests are `test_*.py` files intended for `bench --site <site> run-tests --app autods`. CI (`.github/workflows/ci.yml`) does that after `bench init` with no Frappe or ERPNext branch and `bench --site test_site install-app autods`.

`AGENTS.md` also names `python3 -m unittest autods.vehicle_sales.test_sales_reporting` as a run that does not need a site. This cycle did not execute that command.

Static `assert` counts (source inspection, not a run):

| File | `def test_` | `assert` tokens |
|---|---|---|
| `autods/overrides/test_stock_entry.py` | 14 | 28 |
| `autods/service/doctype/job_card/test_job_card.py` | 25 | 41 |
| `autods/service/doctype/repair_estimate/test_repair_estimate.py` | 6 | 10 |
| `autods/service/doctype/repair_order/test_repair_order.py` | 1 | 5 |
| `autods/service/doctype/service_appointment/test_service_appointment.py` | 7 | 15 |
| `autods/service/test_charge_service_row.py` | 14 | 28 |
| `autods/service/test_gate_pass_utils.py` | 6 | 10 |
| `autods/service/test_job_card_planning.py` | 17 | 55 |
| `autods/service/test_repair_order_invoice.py` | 12 | 37 |
| `autods/service/test_repair_type_query.py` | 3 | 3 |
| `autods/service/test_vehicle_schedule_utils.py` | 17 | 29 |
| `autods/spareparts/test_compatibility.py` | 9 | 17 |
| `autods/vehicle_sales/doctype/vehicle_unit/test_vehicle_unit.py` | 6 | 7 |
| `autods/vehicle_sales/test_sales_reporting.py` | 4 | 17 |

Empty scaffold classes (0 `def test_`) include the AutoDS-module tests for Body Type, Drive Type, Financing Institution, Fuel Type, Insurance, Repair Diagnostic, Repair Type, Service BOM, Service BOO, Transmission Type, Vehicle Item, the stub Vehicle Unit, VINCheck, Insurance Company, and several service masters (Gate Pass DocType test, Repair Concern, Service Inspection, Service Settings, ShopFloor Schedule, technician masters, Work Area) plus Vehicle Make, Model, Accessory, and Delivery Checklist Item.

`autods/functionality_test.py` checks that DocTypes and files exist. `autods/docs/functionality_test_results.md` is a stored write-up. This assessment does not adopt that write-up as a current result.

## Severity used when a test fails later

Defined in [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md): Critical, High, Medium, Low, Enhancement.

## Cases to add when implementation starts

These are not written as tests in this pull request.

| ID | Case | Level |
|---|---|---|
| T-01 | Vehicle Item with Maintain Stock is rejected | Integration |
| T-02 | Quotation with a vehicle item is rejected when the block flag is on | Integration |
| T-03 | Receiving creates a unit whose `code` equals chassis, status Available, and one Base cost-ledger row | Integration |
| T-04 | With `auto_post_je`, one Journal Entry is linked, debit inventory, credit stock received not billed | Integration |
| T-05 | Order submit sets Reserved. Cancel with no delivery returns Available. A second submitted order for that unit is rejected for the same customer and for a different customer. Concurrent submit keeps one reservation. Cancel permits a later reservation | Unit (`test_vehicle_reservation`) and integration |
| T-06 | Delivery submit sets Sold and a COGS ledger row. Cancel follows the approved B-12 rule | Integration |
| T-07 | Sales Invoice billing status uses `vehicle_sales_order` on the header | Unit (`test_sales_reporting`) and one integration invoice |
| T-08 | Repair Order invoice totals equal the charge lines for customer, insurance, and warranty | Extend `test_repair_order_invoice.py` |
| T-09 | Open Repair Orders returns rows using only statuses the Select contains | Integration, after B-11 |
| T-10 | `get_compatible_parts` respects make, model, and year | Already sketched in `test_compatibility.py`. Re-run on the pinned stack |
| T-11 | A user without Sales Invoice create cannot call repair `make_sales_invoice` | Integration |
| T-12 | `add_cost_to_vehicle_serial` is denied for a user without the approved role, after B-10 | Integration |
| T-13 | Warranty Claim links a Sold Vehicle Unit and the same Repair Order. Status is Draft, then Submitted. The Sales Invoice is the only money link | Unit (`test_warranty_claim`) |
| T-14 | Trade In links a Vehicle Sales Order and a different acquired Vehicle Unit. Customer is optional. Blank stays blank. When set, the Customer must exist. Journal Entry is optional. Blank stays blank. When set, the Journal Entry must exist and must not be cancelled. Odometer, condition, and encumbrance are optional and checked. Status is Draft, then Submitted. The Sales Invoice and the Journal Entry are the money links. No allowance column | Unit (`test_trade_in`) |
| T-15 | Financing links a Vehicle Sales Order that names a Vehicle Unit and a Financing Institution. Status is Draft, then Submitted. The Sales Invoice is the only money link. No down payment, proceeds, or amortization column. Security Interest is optional text | Unit (`test_financing`) |
| T-16 | Registration links a Sold Vehicle Unit. Status is Draft, then Submitted. The Sales Invoice is the only money link. No fee column. LTO, OR, and CR are not labels, links, or statuses. Temporary Authority, Security Interest, and Compulsory Cover are optional | Unit (`test_registration`) |
| T-17 | Customer Notice names one Service Appointment or one Sales Invoice. Status is Draft, then Submitted. Submit queues one email to `Customer.email_id` and does not store the address. The invoice is the only money link. No customer column or amount | Unit (`test_customer_notice`) |
| T-18 | `/customer-notice` is a Portal User session. Guest is redirected before a query. The page lists only that user's submitted notices, as the email sentence. No amount, plate, or address | Unit (`test_customer_notice`) |
| T-19 | Principal Target links a Vehicle Make. Status is Draft, then Submitted. The Sales Invoice is the only money link. No quantity, incentive, or holdback column | Unit (`test_principal_target`) |
| T-20 | `/repair-history` is a Portal User session. Guest and a blank user are redirected before a query. Submitted Repair Orders with status Draft, Submitted, or Completed are listed. Cancelled and docstatus 0 and 2 are absent. No amount, plate, chassis, or engine | Unit (`test_repair_history`) |
| T-21 | `/warranty-details` is a Portal User session. Guest and a blank user are redirected before a query. A submitted Warranty Claim is listed only when its Repair Order belongs to that customer. No amount, plate, chassis, engine, or Sales Invoice | Unit (`test_warranty_details`) |
| T-22 | `/insurance-records` is a Portal User session. Guest and a blank user are redirected before a query. A submitted Repair Order is listed only when it belongs to that customer and stores a claim number or an insurer. No amount, plate, or chassis | Unit (`test_insurance_records`) |
| T-23 | `/appointment-request` is a Portal User session. Guest and a blank user are redirected before a query. A request inserts one draft Service Appointment for that customer only, status Scheduled, and does not submit it. The list shows only that customer's appointments. No amount or plate | Unit (`test_appointment_request`) |
| T-24 | `/next-pms` is a Portal User session. Guest and a blank user are redirected before a query. The page shows one Next PMS Date from that customer's submitted Repair Orders, the earliest date on or after the site date. No amount, plate, or chassis | Unit (`test_next_pms`) |
| T-25 | Principal Management is a module with a desktop icon and a 12-column workspace. The workspace links Vehicle Make and Principal Target, which stay in Vehicle Sales. No dock button and no amount | Unit (`test_principal_management`) |
| T-26 | Principal Settings is a Single whose Brand is the Principal Management desk icon name. The existing icon record stays Principal Management. No second icon | Unit (`test_principal_management`) |
| T-27 | Principal Management connection matches a claim by Repair Order company and Vehicle Unit make, and an order by company, make, and supplier. HTTPS is required. Secrets are redacted. New documents store no Currency. Recall create leaves Repair Order company blank | Unit (`test_principal_sync`) |
| T-28 | Principal Management publishes a least-privilege export and accepts a principal decision or target through the API. The export matches the principal contract. Site Identifier and Dealer Code are required when Principal integration is active. Brand stays on Principal Settings. Export Diagnostics names skipped records without changing the export payload | Unit (`test_principal_export`) |
| T-29 | Warranty Claim submit posts the principal webhook. Hourly Auto Sync posts the current export. `get_export` may return empty lists | Unit (`test_principal_export`, `test_principal_sync`) |
| T-30 | A cancelled Service Appointment can be amended. Amended From names the cancelled appointment. The new draft starts as Scheduled. Status and Cancellation Reason are not copied | Unit (`test_service_appointment_amend`) |
| T-31 | Service Appointment cancel asks for Cancellation Reason, stores it, and shows it read only after cancel. A blank reason is rejected. The field stays hidden on draft and submitted appointments | Unit (`test_service_appointment_cancel`) |
| T-32 | Warranty Claim submit outside the matching Principal Coverage Rule months or distance is rejected. A blank coverage value stays blank. A reimbursement Payment Entry that does not match the warranty Sales Invoice on the claim is rejected. The claim stores no Currency | Unit (`test_warranty_claim_coverage`, `test_warranty_reimbursement`) |
| T-33 | Spareparts Request is gone. Service opens Material Request. Job Card can still create a Material Request. Job Card Spareparts Request stays | Unit (`test_spareparts_job_card_order`) |
| T-34 | One Service Appointment keeps one Repair Order. An estimate that creates the order writes it onto the appointment. The appointment refuses a second order when the estimate or an existing order already names that visit | Unit (`test_appointment_repair_order`) |
| T-35 | A Vehicle Sales Quote cannot name a Sold Vehicle Unit. The quote list hides Sold units. Available, Reserved, and In Service stay quotable. A blank unit stays allowed | Unit (`test_vehicle_sales_quote_sold`) |
| T-36 | Inspected By stores an Employee. A login user is mapped to that Employee. A Repair Estimate can add a Service Inspection whose Inspected By is a login and save | Unit (`test_inspected_by`) |
| T-37 | A registered Repair Order dimension gets its `repair_order` column on Budget and the other accounting DocTypes. Install and migrate recheck Vehicle Unit and Repair Order. The budget check stays, and a parts Purchase Order is not given a Repair Order | Unit (`test_dimension_repair`) |
| T-38 | Create Repair Order from a submitted Repair Estimate copies valid Concern and Diagnostic rows. A blank row is skipped. A new Repair Order that names the estimate and has no valid concern rows copies them the same way | Unit (`test_estimate_concern_copy`) |
| T-39 | Create Repair Order from a submitted Repair Estimate copies the Service Inspection rows and sets Repair Order on each linked Service Inspection that is blank or already names this order. A Service Inspection named on a different Repair Order stays. The Repair Order Inspection picker can then find that inspection | Unit (`test_estimate_inspection_link`) |
| T-40 | Principal Settings requires Site Identifier and Dealer Code when Principal integration is active. A submitted Warranty Claim with a resolved make and Failure Date is exportable. A blank Failure Date or unresolved make is skipped with a diagnostic reason. Pull export does not require Auto Sync | Unit (`test_principal_export`, `test_integration_e2e`) |
| T-41 | A Job Card cannot be saved or submitted without a Repair Order. A blank Repair Order is rejected with “Repair Order is required.” A named Repair Order that does not exist is rejected. A Job Card that names an existing Repair Order stays | Unit (`test_job_card_repair_order`) |
| T-42 | A Repair Estimate keeps one non-cancelled Repair Order. Saving a second Repair Order that names the same estimate is rejected and names the existing order. Saving the same order again stays allowed. A cancelled order does not block a new one. A Repair Order with no estimate stays allowed | Unit (`test_order_estimate_duplicate`) |
| T-43 | Load from Template on a saved draft Service Inspection copies the template rows and keeps them after reload. An unsaved inspection is refused. A Completed or Rejected inspection is refused. An inspection that already has items keeps those rows and their results | Unit (`test_service_inspection_template_load`) |

## Site rule

Integration tests run on a disposable site. They do not run against the dealership’s production database. Document names from a future run are copied into the quality register. A local unittest that stubs Frappe, such as `test_stock_entry.py` and `test_sales_reporting.py`, can run without a site and is still recorded as a command plus an outcome.

## Phase 0 result

No command was run. The register states that explicitly.

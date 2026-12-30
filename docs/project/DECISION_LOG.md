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

## ADR-013 — A submitted vehicle document locks the VIN

Once a submitted Vehicle Receiving, Vehicle Sales Order, or Vehicle Delivery Note names the unit, `code` and `chassis_number` cannot be changed. A blank value can still be filled. Plate and engine stay editable. Duplicate checks on plate, engine, and chassis are unchanged. No new DocType is added for the exception; a later approval record can own an authorized correction.

Alternative considered: reject every chassis edit after the first save, including units with no receiving or sale. Rejected because a unit created before the chassis is known must still accept the number. Another alternative was a 17-character VIN pattern with an exception flag. Rejected because this app stores the dealer chassis in `code` and `chassis_number`, and a fixed pattern would reject legitimate numbers.

## ADR-014 — A quote may be saved before a unit is chosen

Vehicle Sales Quote.`vehicle_unit` is not mandatory. Validate sets `allocation_status` to Unallocated when the unit is empty and Allocated when it is set. Vehicle Sales Order still requires a unit before reserve: submit and `_reserve_vehicle_unit` throw when the unit is empty. A draft order validate does not throw for an empty unit; the order field stays mandatory on the form. Cancelling an order that has no unit does not change a vehicle status.

Alternative considered: leave the quote field mandatory and only document the gap. Rejected because a quote is written before a VIN is allocated. Another alternative was to let the order submit with no unit and skip reserve. Rejected because that is the early return this change removes.

## ADR-015 — Repair Estimate Approved is a server method

`RepairEstimate.approve` is the only path that sets status Approved. Validate rejects a save that changes status to Approved without that method, including a user who edits the Select. The caller must be Administrator or hold Service Manager or System Manager. The status options stay Draft, Submitted, Approved, Rejected, and Converted to RO. No Role record is added. Service Manager is checked when the site already has that role. Rejected remains a Select value.

Alternative considered: make the status field read-only. Rejected because Rejected and the other statuses are still set by existing submit and conversion paths, and this change does not replace those. Another alternative was to add a Service Manager permission row on Repair Estimate. Rejected because that applies the unapproved role matrix.

## ADR-016 — Proposed Repair Order status list (N-3, not applied)

Date: 9 December 2026 (Asia/Manila). Read from `origin/develop` at `d90253c`. N-3 and B-11 stay gated. This row writes the list. It does not change `autods/service/doctype/repair_order/repair_order.json`, `autods/service/report/open_repair_orders/open_repair_orders.py`, or `autods/service/report/open_repair_orders/open_repair_orders.js`. Stored status values stay as they are.

The form and Open Repair Orders can share these four values, in this order:

1. Draft
2. Submitted
3. Completed
4. Cancelled

Draft is the field default and the only Repair Order status a controller writes. `RepairEstimate.create_repair_order` and `ServiceAppointment.create_repair_order` set the new order to Draft. The order is submittable. `RepairOrder.before_submit` requires an entry Gate Pass and does not change status. The class has no `on_submit` or `on_cancel` that writes status.

Submitted is already on the form Select. It is the word for a submitted order (`docstatus` 1) that is still open. The controller does not set it today, so a submitted order can still say Draft.

Completed and Cancelled are the two strings `open_repair_orders.py` already excludes (`r.status not in ('Completed', 'Cancelled')`). They are not options on the form, so that exclusion removes nothing the Select can store. Putting them on the same list makes the exclusion a real closed state. The Repair Order controller does not write either word today. Job Card completion and Gate Pass exit stay on those documents.

When a later pull request applies this list, it changes the form and Open Repair Orders together. The report keeps `docstatus in (0, 1)`. It excludes Completed and Cancelled. Its client filter offers a blank, Draft, and Submitted. That is the whole open set. N-3 is met only in that later pull request.

These words stay where the code already uses them. They are not Repair Order header statuses:

| Word | Where the code uses it |
|---|---|
| Approved, Rejected, Converted to RO | Repair Estimate Select. `create_repair_order` accepts an estimate in Submitted or Approved, then sets the estimate to Converted to RO and the order to Draft. |
| In Progress | Service Appointment, which must be Confirmed or In Progress before it creates an order, and ShopFloor Schedule. The Open Repair Orders client filter offers it. No Repair Order method sets it. |
| Paint | `Service Type.order_type_category` in `autods/service/queries.py`, beside Body, to choose a repair type. The same client filter offers it as a status. |
| Pending, In Progress, Completed, Rejected | `map_si_status_to_ro` writes the quality-inspection row on the order, not `Repair Order.status`. |

Alternative considered: leave the form as Draft, Submitted, Approved, Rejected, Converted to RO, and change only the report to that list. Rejected because the report is an open-order list and that Select has no closed value, and Converted to RO is written on the estimate. Another alternative was to adopt the report filter Draft, In Progress, Paint, Completed, Cancelled as the form. Rejected because In Progress and Paint are not values the order controller sets.

## ADR-017 — Service User and Service Manager exist as Role records

Date: 9 December 2026 (Asia/Manila). `autods.service.setup.ensure_service_roles` runs from `after_install` and `after_migrate`. It inserts a Role named Service Manager and a Role named Service User when that name is missing. An existing Role with the same name is left as the site saved it. The insert sets `role_name` only. Desk access and the other Role fields stay on the Frappe Role defaults. The function does not assign either role to a user.

Permission rows, report role lists, and Custom DocPerm are unchanged. ADR-015 still decides who may set Repair Estimate to Approved: the caller must be Administrator or hold Service Manager or System Manager. The wider role matrix in `ROLE_PERMISSION_MATRIX.md` stays unapplied. Service Advisor, Technician, Parts User, and Warranty Officer are not created.

General Repair Manager stays the allow-role on `autods/service/module_onboarding/service/service.json`. It is not a DocType permission and not a role the service controllers check, so this change does not create it.

`hooks.fixtures` is not set. A fixture export would write whatever Role rows the site holds. These two records are created by the install path instead.

Alternative considered: ship the roles as JSON under `autods/fixtures/`. Rejected because Frappe imports that folder on every migrate by deleting and reinserting the document, which would reset a site's later edits to the same Role. Another alternative was to add the roles to a Role Profile or to Administrator. Rejected because that grants the roles to users.

## ADR-018 — Job Card submits its Material Request when permitted

`JobCard.create_material_request` still creates one ERPNext Material Request of type Material Issue for the job's parts. After insert, it submits that request when the caller has Material Request submit permission. A caller without that permission keeps the draft and is told to submit it before issuing parts. Submitting the request does not create a Stock Entry and does not post a journal. Parts leave stock only when the Stock Entry from that request is submitted.

ERPNext's Material Request submit calls `validate_incoming_material_demand` and `set_requested_qty` on the linked Job Card. Those manufacturing methods read the hidden `job_card_item` field. The service Job Card implements both as no-ops so a service request can be submitted. Legacy spareparts child rows stay. No column is dropped.

Alternative considered: leave every request as a draft and only document the manual submit. Rejected because ERPNext 16 rejects that submit unless the Job Card accepts the manufacturing calls, so the documented step still failed. Another alternative was a second parts ledger on the Job Card. Rejected because stock stays on ERPNext.

## ADR-019 — Delivery COGS journal uses the cost-ledger amount

Date: 10 December 2026 (Asia/Manila). On Vehicle Delivery Note submit, the COGS Journal Entry amount is the Vehicle Cost Ledger row passed into `_post_cogs_journal_entry` (field `amount`). It is not a second read of Vehicle Unit `current_cost`. `auto_post_je` still gates the journal. A missing row or an amount of zero or less skips the journal. Debit `cogs_account`, credit `vehicle_inventory_account`. A submit error may leave a new draft. Submitted journals already on sites are not rewritten. Accessory and installation amounts are not new ledger rows. The receiving journal, `add_cost_to_vehicle_serial`, and the cost-ledger formula stay.

## ADR-020 — A draft receiving journal does not own the inventory debit

Date: 10 December 2026 (Asia/Manila). A receiving Journal Entry owns the vehicle-inventory debit only when `docstatus` is 1. A draft (0) does not. On a vehicle line that would debit the receiving inventory account or the company inventory account, a draft journal leaves the account unchanged and stops the Purchase Invoice. The message names the journal and tells the accountant to submit it or cancel it, then bill again. A posted journal still points that line at stock received but not billed, and a missing clearing account still stops the invoice. A cancelled journal or no journal does not hold the line. A vehicle line on any other expense account stays. This app does not insert a GL Entry. When a draft and a posted journal both match the same line, the draft hold wins and the line is not redirected.

## ADR-021 — user_data_fields stays the commented template

Date: 10 December 2026 (Asia/Manila). `user_data_fields` stays the commented template in `autods/hooks.py`. Frappe matches `filter_by` to the User id and the request email only. No customer row on Repair Order, Vehicle Sales Quote, Vehicle Sales Order, or Vehicle Delivery Note stores that value. `contact_email`, `owner`, and `released_by` are not used as `filter_by`. No field is added. No saved row is rewritten. `partial` is not set. This is not a finding that the Data Privacy Act is met.

## ADR-022 — The stub Vehicle Unit stays

Date: 10 December 2026 (Asia/Manila). The stub Vehicle Unit at `autods/autods/doctype/vehicle_unit` stays. Removal still waits on the copied-site rehearsal in `docs/autods/MIGRATION_PLAN.md`. This cycle does not run it. No field is added there.

## ADR-023 — charges stays the repair amount source

Date: 10 December 2026 (Asia/Manila). `charges` stays the repair amount source. `table_wlxj`, `insurance_bills`, and the other legacy children stay. No column is dropped.

## ADR-024 — Chassis remains Vehicle Unit code

Date: 10 December 2026 (Asia/Manila). Receiving still copies the chassis into Vehicle Unit `code`. No mapped migrate and no rename in this cycle. ADR-013 stays in force.

## ADR-025 — Service roles stay as ADR-017 left them

Date: 10 December 2026 (Asia/Manila). Service User and Service Manager stay as ADR-017 left them. The target role matrix is not applied. Service Advisor, Technician, Parts User, Warranty Officer, and General Repair Manager are not created. No permission row is added or removed.

## ADR-026 — Repair Order series stays GR

Date: 10 December 2026 (Asia/Manila). Repair Order `naming_series` stays `GR.#########`.

## ADR-027 — Pricing Strategy options stay Pricing Rule

Date: 10 December 2026 (Asia/Manila). Pricing Strategy child table options stay the string `Pricing Rule`. The JSON is not edited. There is no migrate log.

## ADR-028 — Repair Order status is not allow_on_submit

Date: 10 December 2026 (Asia/Manila). Repair Order status is not `allow_on_submit`. A submitted order keeps the status it had at submit. The controller still does not write Submitted, Completed, or Cancelled. ADR-016 stays in force.

## ADR-029 — Delivery cancel follows the order on that delivery

Date: 10 December 2026 (Asia/Manila). On Vehicle Delivery Note cancel, the unit is Reserved only while the Vehicle Sales Order named on that delivery is still submitted. Otherwise Available. Another submitted order for the same unit does not reserve it. The controller already does this. This row does not change it.

## ADR-030 — No Phase 2 or Phase 3 DocType in this cycle

Date: 10 December 2026 (Asia/Manila). This cycle adds no test-drive, registration, warranty-claim, financing-application, trade-in, principal-target, or portal DocType. `customer_portal.html` stays unwired. Service BOM's vehicle field stays a link to Item. Vehicle Item stays. No branch field is added. ADR-012 stays in force.

## ADR-031 — Warranty Claim field list

Date: 10 December 2026 (Asia/Manila). The roadmap had no field list for a warranty claim. This row is that list, for the smallest slice. ADR-030 still covers trade-in, financing, registration, principal targets, and the portal.

Service DocType **Warranty Claim** (`autods/service/doctype/warranty_claim`). Series `WC-.YYYY.-`. System Manager may create, submit, and cancel. Warranty Officer is not created. ADR-025 stays.

| Field | Choice |
|---|---|
| `vehicle_unit` | Link, required, to Vehicle Sales Vehicle Unit. Save requires status Sold. Plate, engine, chassis, and `code` stay on the unit. |
| `repair_order` | Link, required, to Repair Order. The order must name the same Vehicle Unit. |
| `sales_invoice` | Link to Sales Invoice. Optional. This is the only money field. The claim has no Currency amount. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change the unit. |

A linked Sales Invoice must still be open (`docstatus` 0 or 1). When that invoice has `vehicle_unit` or `repair_order`, the value must match the claim. A missing dimension field does not block the link. The claim does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. Warranty billing stays Repair Order `make_sales_invoice`.

Still open on this document: eligibility, coverage, campaign, partial approval, failed-part return, and a recall population. VINCheck stays a shell.

## ADR-032 — Trade In field list

Date: 10 December 2026 (Asia/Manila). The process note describes a trade-in and does not name fields. This row is that list, for the smallest slice. ADR-030 still covers financing, registration, principal targets, and the portal.

Vehicle Sales DocType **Trade In** (`autods/vehicle_sales/doctype/trade_in`). Series `TI-.YYYY.-`. System Manager and Sales User may create, submit, and cancel. No new role is created.

| Field | Choice |
|---|---|
| `vehicle_sales_order` | Link, required, to Vehicle Sales Order. The order must name the Vehicle Unit being sold. That unit is the sold identity. It is not copied onto the trade-in. |
| `acquired_vehicle_unit` | Link, required, to Vehicle Unit. It must be a different unit from the one on the order. Plate, engine, chassis, and `code` stay on the unit. The trade-in does not create the unit. |
| `sales_invoice` | Link to Sales Invoice. Optional. This is the only money field. The trade-in has no Currency amount and no allowance column. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change either unit. |

A linked Sales Invoice must still be open (`docstatus` 0 or 1). When that invoice has `vehicle_sales_order`, it must be this order. When it has `vehicle_unit`, it must be the unit on the order, the unit being sold. A missing dimension field does not block the link. The trade-in does not insert a Sales Invoice line, a Journal Entry, a Payment Entry, a GL Entry, or a Vehicle Cost Ledger row.

Supplier versus Customer for the person selling the used unit stays open. Odometer, condition, encumbrance, the incoming registration, and the transfer document stay open. The allowance amount stays on the Sales Invoice until a later decision adds the line or a journal. Company stays on the order and the invoice.

## ADR-033 — Financing field list

Date: 10 December 2026 (Asia/Manila). The roadmap had no field list for a financing application. This row is that list, for the smallest slice. ADR-032 is the Trade In field list already on develop. This row does not change it. ADR-030 kept a financing DocType out of that earlier cycle. Registration, the insurance policy link, principal targets, and the portal stay out. ADR-031 stays the Warranty Claim list.

Vehicle Sales DocType **Financing** (`autods/vehicle_sales/doctype/financing`). Series `FN-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role. Financing Institution stays the code-and-name master and is not a field here.

| Field | Choice |
|---|---|
| `vehicle_sales_order` | Link, required, to Vehicle Sales Order. The order must be found and must name a Vehicle Unit. That unit is not copied. The order's docstatus is not a gate. The unit is not required to be Sold. |
| `sales_invoice` | Link to Sales Invoice. Optional. This is the only money field. Financing has no Currency amount. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change the order or the unit. |

A linked Sales Invoice must still be open (`docstatus` 0 or 1). When that invoice has `vehicle_sales_order` or `vehicle_unit`, the value must match this order and the unit on the order. A missing or empty dimension does not block the link. Financing does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row.

Still open: approval, condition, and decline; the lender party; the split of the customer's down payment and the financier's proceeds; the policy; amortization; registration.

## ADR-034 — Registration field list

Date: 10 December 2026 (Asia/Manila). The process note describes registration and does not name fields. This row is that list, for the smallest slice. ADR-033 left registration open. This row does not change ADR-033. ADR-030 still covers principal targets and the portal.

Vehicle Sales DocType **Registration** (`autods/vehicle_sales/doctype/registration`). Series `RG-.YYYY.-`. System Manager and Sales User may create, submit, and cancel. No new role is created. The Vehicle Unit link is not unique.

| Field | Choice |
|---|---|
| `vehicle_unit` | Link, required, to Vehicle Sales Vehicle Unit. Save requires status Sold. Plate, engine, chassis, `code`, and customer stay on the unit. Vehicle Sales Order is not a field on this document. |
| `sales_invoice` | Link to Sales Invoice. Optional. This is the only money field. The registration has no Currency amount. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change the unit. |

A linked Sales Invoice must still be open (`docstatus` 0 or 1). When that invoice has `vehicle_unit`, the value must be this unit. A missing dimension field does not block the link. `vehicle_sales_order` on the invoice is not compared. The registration does not insert a Sales Invoice, a Journal Entry, a Payment Entry, a GL Entry, or a Vehicle Cost Ledger row.

Still open: filing date, who filed, receipt number, certificate number, paper-release date, conduction sticker, chattel mortgage, compulsory cover, a financing link, a Vehicle Delivery Note link, and a Customer link. LTO, OR, and CR stay configuration and are not field labels.

## ADR-035 — Trade In appraisal facts

Date: 10 December 2026 (Asia/Manila). ADR-032 left the allowance, the odometer, the condition, and the encumbrance open, and it left Supplier versus Customer open. This row closes the first four. It does not choose Supplier or Customer. `docs/autods/council/PROCESS.md` still does not choose that party, so the open choice stands. The incoming registration and the transfer document stay open. ADR-032's links and status list stay.

| Field | Choice |
|---|---|
| `odometer` | Int. Optional. A whole number of zero or more when set. Blank is allowed on draft and on submit. It is the reading on the acquired unit at appraisal. It is not the delivery's `odometer_reading`, and it is not copied onto the Vehicle Unit. |
| `condition` | Select. Optional. Blank, `Good`, `Fair`, or `Poor`. Any other value is rejected. This is the appraiser's grade of the acquired unit. |
| `encumbered` | Check. Default clear. Checked means the incoming registration carries a security interest. It stores no payoff amount. |
| Allowance | Not a field. A Currency amount would be a second ledger beside the Sales Invoice. The optional Sales Invoice remains the only money link. The allowance line or journal stays on that invoice. |

No Supplier link and no Customer link is added. The trade-in still does not insert a Sales Invoice line, a Journal Entry, a Payment Entry, a GL Entry, or a Vehicle Cost Ledger row. Status stays Draft, then Submitted.

## ADR-036 — Financing lender, without a second ledger

Date: 10 December 2026 (Asia/Manila). ADR-033 left the lender, the split of down payment and proceeds, and amortization open. This row closes those three. Approval, condition, decline, and the policy stay open. ADR-033's order link, Sales Invoice link, and status list stay. ADR-035 is unchanged.

| Field | Choice |
|---|---|
| `financing_institution` | Link, required, to Financing Institution. The institution must exist. It is the lender. The master stays code and name. This is not a Customer link and it stores no balance. |
| Down payment and proceeds | Not fields. Currency amounts would be a second ledger. Both stay on the one optional Sales Invoice. A second Sales Invoice link is not added. |
| Amortization | Not a field and not a child table. No term, rate, or installment amount. A schedule stays on the Sales Invoice payment schedule, or on an ERPNext loan tool if a later decision adopts one. This document does not start that ledger. |

Financing still does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. Status stays Draft, then Submitted.

## ADR-037 — Registration fee and authority names

Date: 10 December 2026 (Asia/Manila). ADR-034 left a fee amount off the document and said LTO, OR, and CR are not field labels. This row closes both leftovers. Filing date, who filed, a country-neutral receipt number, a country-neutral certificate number, and paper release stay open. ADR-036 is unchanged.

| Field | Choice |
|---|---|
| Fee | Not a field. A Currency amount would be a second ledger. The optional Sales Invoice remains the only money link. No second invoice, journal, or payment is added. |
| LTO, OR, and CR | Not labels, not links, and not statuses. A link would need an authority master this document does not create. Status stays `Draft` then `Submitted`, so those names are not workflow values. They stay the Philippine configuration values of the authority, the receipt, and the certificate. |

The registration still does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. No column is dropped.

## ADR-038 — Customer Notice field list

Date: 10 December 2026 (Asia/Manila). Phase 3 starts with one customer event and no new ledger. The roadmap names notifications on Service Appointment and Sales Invoice, and a portal only after roles and `user_data_fields` exist. The static HTML file is not that portal. This row is the smallest field list. ADR-030 kept a portal DocType out of that earlier cycle. ADR-021 stays: `user_data_fields` remains the commented template. Principal targets stay out. This row does not change a workspace, a desktop icon, or a module desktop file.

Service DocType **Customer Notice** (`autods/service/doctype/customer_notice`). Series `CN-.YYYY.-`. System Manager, Service User, and Service Manager may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `service_appointment` | Link to Service Appointment. Optional on the form. The notice names this appointment or a Sales Invoice, not both. The appointment must exist, must not be cancelled, and must name a Customer. The customer, the unit, and the plate are not copied. |
| `sales_invoice` | Link to Sales Invoice. Optional on the form. Used only when the appointment is blank. This is the only money field. The notice has no Currency amount. The invoice must exist, must still be open (`docstatus` 0 or 1), and must name a Customer. The customer is not copied. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change the appointment or the invoice. |

The controller does not send mail, enqueue a job, publish a realtime event, or insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. It does not route `customer_portal.html`. `hooks.py` is not edited.

Still open: sending the notice, a website route, a portal session, and principal targets. A target quantity, an incentive, and a holdback are not fields.

## ADR-039 — Send the Customer Notice

Date: 10 December 2026 (Asia/Manila). ADR-038 records the notice and does not send it. This row is the send. The same row is in `docs/autods/DECISION_LOG.md`. A website route, a portal session, and principal targets stay out. No new Frappe module is created, so no desktop icon and no Module Workspace are added. Service already has its icon and workspace. Customer Notice stays off the workspace JSON.

Submit queues one email with `frappe.sendmail`. `delayed=True` leaves delivery to the Email Queue. `add_unsubscribe_link=0`. The controller does not call `frappe.enqueue`. The recipient is `Customer.email_id` on the customer named by the Service Appointment or the Sales Invoice. The address, the customer, the subject, and the message are not stored. No new column.

| Choice | What submit does |
|---|---|
| Address | Read at submit. Empty, no `@`, or any whitespace inside the address raises `Customer has no email address.` `before_submit` throws before the row is updated, so the saved notice stays Draft and no mail is queued. |
| Subject | `Customer Notice {name}` |
| Message | `Your service advisor recorded Customer Notice {name} for Service Appointment {name}.` or the same sentence for Sales Invoice. No amount, plate, or URL. |
| Save | Does not send. |
| Cancel | Does not send. Status returns to Draft. The appointment and the invoice are unchanged. The form says the earlier queued mail still stands. |

The form script `customer_notice.js` calls `preview_notice` and shows the intro. The intro is not saved. `preview_notice` is whitelisted, is not guest, and checks read permission. A cancelled appointment or invoice keeps the existing rule sentence. A cancelled notice is a separate flag.

The controller still does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. `customer_portal.html` stays unwired. `hooks.py` is not edited. `user_data_fields` stays the commented template. The Email permission flag stays 1. That menu is a different send from Submit.

Still open: a website route, a portal session, and principal targets. A target quantity, an incentive, and a holdback are not fields.

## ADR-040 — Customer Notice website route and portal session

Date: 10 December 2026 (Asia/Manila). ADR-039 left the route and the session open. This row is both. The same row is in `docs/autods/DECISION_LOG.md`. Principal targets stay out. `DEVELOPMENT_ROADMAP.md` still has no field list for them. A target quantity, an incentive, and a holdback are not fields.

The route is `/customer-notice`, from `autods/www/customer-notice.html` and `autods/www/customer_notice.py`. Frappe turns the hyphen in the page name into the underscore in the controller name. `no_cache = 1` and `sitemap = 0`. `hooks.py` is not edited, so the logo hook and the favicon hook stay as they are. `user_data_fields` stays the commented template. `website_route_rules` stays absent. `customer_portal.html` stays unwired.

No new DocType, column, role, or Frappe module. No desktop icon and no Module Workspace. Service already has its icon and workspace. Customer Notice stays off the workspace JSON.

| Choice | What the page does |
|---|---|
| Portal session | The logged-in website user with an ERPNext Portal User row whose `parenttype` is Customer. Several rows list the notices for each of those customers. |
| Guest | `frappe.redirect("/login?redirect-to=/customer-notice")` before any `frappe.db` read. Guest is not a session. |
| No Portal User row | The sentence “This login is not a portal user for a customer.” No notices are read. |
| Listed notice | `docstatus` 1, exactly one of Service Appointment or Sales Invoice, and that document’s customer is a Portal User parent for this login. The line is the ADR-039 sentence. No amount, plate, address, or customer name. |

The page reads through `frappe.db`. It does not add Customer Notice permissions for Website User. `visible_customer_notices` is the filter. It does not import Frappe.

Still open: principal targets. A target quantity, an incentive, and a holdback are not fields.

## ADR-041 — Principal Target field list

Date: 10 December 2026 (Asia/Manila). The roadmap had no field list for a principal target. This row is that list, for the smallest slice. The same row is in `docs/autods/DECISION_LOG.md`. ADR-040 left principal targets out. No new Frappe module is created, so no desktop icon and no Module Workspace are added. Vehicle Sales already has its icon and workspace. This row does not add the target to that workspace.

Vehicle Sales DocType **Principal Target** (`autods/vehicle_sales/doctype/principal_target`). Series `PT-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_make` | Link, required, to Vehicle Make. The make must exist. It is the principal. The master stays code and description. This record does not copy those fields. |
| `sales_invoice` | Link to Sales Invoice. Optional. This is the only money field. The record has no Currency amount. When the link is set, the invoice must exist and must not be cancelled (`docstatus` 2). A blank link is allowed. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. A draft cannot be labeled Submitted. Submit stores Submitted. Cancel stores Draft and does not change the make or the invoice. |
| Quantity | Not a field. |
| Incentive and holdback | Not fields. A Currency amount would be a second ledger beside the Sales Invoice. |

The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. `hooks.py` is not edited. Logo and favicon files are not edited.

Still open: a target quantity, an incentive, and a holdback, each as its own later decision. Incentive and holdback stay on the Sales Invoice.

## ADR-042 — Principal Target quantity

Date: 11 December 2026 (Asia/Manila). ADR-041 left a target quantity, an incentive, and a holdback open. This row closes those three. The quantity is one Int. Incentive and holdback are not fields. A Currency amount for either would be a second ledger beside the Sales Invoice. Both stay on that invoice. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon and no Module Workspace are added. Vehicle Sales already has its 12-column workspace. Principal Target stays off that workspace JSON. `hooks.py` is not edited. Logo and favicon files are not edited.

| Field | Choice |
|---|---|
| `quantity` | Int. Optional. `non_negative`. A whole number of zero or more when set. Blank is allowed on draft and on submit. It is the target count for the Vehicle Make. It is not copied onto the make. |
| Incentive | Not a field. It stays on the Sales Invoice. |
| Holdback | Not a field. It stays on the Sales Invoice. |

The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. Status stays Draft, then Submitted. No column is dropped.

## ADR-043 — Financing decision and policy

Date: 11 December 2026 (Asia/Manila). ADR-036 left approval, condition, decline, and the policy open. This row closes those four. The same row is in `docs/autods/DECISION_LOG.md`. The document status stays Draft, then Submitted. The lender's answer is a separate Select. The policy is a link to the existing Insurance master, which stays code and name. Neither field stores an amount. Down payment, proceeds, and amortization stay as ADR-036 left them, on the optional Sales Invoice. No new Frappe module is created, so no desktop icon and no Module Workspace are added. Vehicle Sales already has its 12-column workspace. Financing stays off that workspace JSON. `hooks.py` is not edited. Logo and favicon files are not edited.

| Field | Choice |
|---|---|
| `decision` | Select. Optional. Blank, `Approval`, `Condition`, or `Decline`. Any other value is rejected. These are not Currency amounts and they are not values of `status`. Not `allow_on_submit`. Blank is allowed on draft and on submit. |
| `policy` | Link to Insurance. Optional. When set, the Insurance row must exist. Code and name are not copied. The link stores no premium. A blank link is allowed. |
| Amounts | Not fields. No premium, approval amount, condition amount, or decline amount. |

The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row, and it does not change the Insurance row. No column is dropped.

Still open: a chattel mortgage, a premium on this document, and any use of an ERPNext loan tool. Those stay off this record.

## ADR-044 — Registration filing facts

Date: 11 December 2026 (Asia/Manila). ADR-037 left the filing date, who filed, a country-neutral receipt number, a country-neutral certificate number, and paper release open. This row closes the first four. Paper release stays open. The same row is in `docs/autods/DECISION_LOG.md`. The fee stays off the document. LTO, OR, and CR stay off the labels, the links, and the statuses. The optional Sales Invoice remains the only money link. No new Frappe module is created, so no desktop icon and no Module Workspace are added. Vehicle Sales already has its 12-column workspace. Registration stays off that workspace JSON. `hooks.py` is not edited. Logo and favicon files are not edited.

| Field | Choice |
|---|---|
| `filing_date` | Date. Optional. Blank is allowed on draft and on submit. A value must be a date (`YYYY-MM-DD`). It is not a fee and it is not copied onto the unit. |
| `filed_by` | Link to User. Optional. When set, the user must exist. Blank is allowed. The user's name is not copied. |
| `receipt_number` | Data. Optional. Text. Blank is allowed. The label is Receipt Number. It is not a fee. |
| `certificate_number` | Data. Optional. Text. Blank is allowed. The label is Certificate Number. It is not a fee. |
| Fee | Not a field. ADR-037 stands. |
| LTO, OR, and CR | Not labels, not links, and not statuses. ADR-037 stands. |

Paper release, a conduction sticker, a chattel mortgage, compulsory cover, a financing link, a Vehicle Delivery Note link, and a Customer link are not fields. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row. Status stays Draft, then Submitted. No column is dropped.

## ADR-045 — Aligned leftovers

Date: 11 December 2026 (Asia/Manila). The facts below have one home. The same row is in `docs/project/DECISION_LOG.md` and `docs/autods/DECISION_LOG.md`. No new DocType, no new role, no Currency, no workspace, no `hooks.py`, and no dropped column. Status lists stay as they are.

Registration (`autods/vehicle_sales/doctype/registration`):

| Field | Choice |
|---|---|
| `paper_release_date` | Date. Label Paper Release Date. Optional. `allow_on_submit` 1. This is the only Registration field with `allow_on_submit`. It is placed after `certificate_number`. Blank is allowed. When both this date and `filing_date` are set, the paper date must be on or after the filing date, compared as calendar dates. A paper date with a blank filing date saves. Whitespace is blank. An unparseable date raises `RegistrationError`. Vehicle Delivery Note `released_on` is not read. |
| `financing` | Link to Financing. Optional. No `allow_on_submit`. It is placed before `sales_invoice`. When set, the Financing row must exist, its `vehicle_sales_order` must exist, and that order's `vehicle_unit` must equal Registration `vehicle_unit`. A blank unit on the order fails. A blank unit is not skipped. |
| `vehicle_delivery_note` | Link to Vehicle Delivery Note. Optional. No `allow_on_submit`. It is placed before `sales_invoice`. When set, the delivery must exist and its `vehicle_unit` must equal Registration `vehicle_unit`. A blank delivery unit fails. |

No Customer field, no fee, and no LTO, OR, or CR labels. Status stays Draft, then Submitted.

Trade In (`autods/vehicle_sales/doctype/trade_in`), placed after `encumbered`:

| Field | Choice |
|---|---|
| `incoming_registration` | Data. Label Incoming Registration. Optional. No `allow_on_submit`. |
| `transfer_document` | Data. Label Transfer Document. Optional. No `allow_on_submit`. |

No Supplier, no Customer, no allowance, and no Registration link. `evaluate_trade_in` still does not require a party. Blank stays blank. Status stays Draft, then Submitted.

Repair Order (`autods/service/doctype/repair_order`). The rules live in `autods/service/repair_order_rules.py`, which does not import Frappe. `RepairOrder.validate` calls those rules and does not assign `self.status` from `principal_decision`.

| Field | Choice |
|---|---|
| `failure_date` | Date. Label Failure Date. Optional. No `allow_on_submit`. |
| `coverage` | Data. Label Coverage. Optional. No `allow_on_submit`. |
| `campaign` | Data. Label Campaign. Optional. No `allow_on_submit`. |
| `failed_part_return` | Check. Label Failed Part Return. Default 0. No `allow_on_submit`. |
| `principal_decision` | Select. Label Principal Decision. Options are blank, then Accepted, Partial, and Rejected. `allow_on_submit` 1. This is the only Repair Order field with `allow_on_submit`. It is not `status`. |

Blank `principal_decision` saves. Accepted, Partial, and Rejected save. Any other value raises. Partial adds no amount. Mileage stays the existing `odometer` Data field. No Int named `mileage` is added. No Currency is added. Warranty Claim JSON gains no fields. Repair Order status stays Draft, Submitted, Completed, and Cancelled.

These controllers do not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row.

## ADR-046 — Discount Approval field list

Date: 11 December 2026 (Asia/Manila). The quote and the order already store the discount. No controller records a second approver. This row is that record. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already has its 12-column workspace. This row adds one shortcut, Discount Approval, on its own row at col 4, after the Sales Invoice shortcut. `hooks.py` is not edited. Logo and favicon files are not edited. No column is dropped.

Vehicle Sales DocType **Discount Approval** (`autods/vehicle_sales/doctype/discount_approval`). Series `DA-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_sales_quote` | Link to Vehicle Sales Quote. Optional on the form. Exactly one of this and `vehicle_sales_order`. Whitespace is empty. When set, the quote must exist. `docstatus` 2 is rejected. `docstatus` 0 and 1 are accepted. |
| `vehicle_sales_order` | Link to Vehicle Sales Order. The same pair rule. When set, the order must exist. `docstatus` 2 is rejected. |
| `customer_name` | Data. Label Customer Name. Read only. The user does not type it. On validate and before submit the controller copies it from the named quote or order. A blank source stays blank. A client value that differs does not persist. Not `allow_on_submit`. |
| `vehicle_unit` | Link to Vehicle Unit. Read only. The controller copies it from the named document. Blank stays blank. When set, the unit must exist. Plate, chassis, engine, and `code` are not copied. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the quote, the order, the unit, or the invoice. A draft cannot be labeled Submitted. |
| `sales_invoice` | Link to Sales Invoice. Optional. The only money link. No Currency, percent, or amount. When set, the invoice must exist and must not be cancelled. |
| Amounts | Not fields. `discount_amount` and `additional_discount_percentage` stay on the quote and the order. |

`show_title_field_in_link` is set on Vehicle Unit so the link shows `plate_no`. No Vehicle Unit column is added. `autoname` stays `field:code`. Permissions stay System Manager only. The form script reads the customer name and the unit when the quote or the order is chosen, and it clears the other link. The controller overwrites both on save and on submit.

The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row.

Still open: blocking submit of the quote, the order, or the invoice until an approval exists; a second approval for the same deal; requiring the invoice to match the order; a threshold.

## ADR-047 — Pre-Delivery Inspection field list

Date: 11 December 2026 (Asia/Manila). The delivery checklist, odometer reading, and Gate Pass No stay on Vehicle Delivery Note. Service Inspection stays the workshop inspection. This row is the inspection a salesperson fills before that delivery. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already owns the unit at handover and already has its 12-column workspace. This row adds one shortcut, Pre-Delivery Inspection, at col 4 beside Discount Approval. `hooks.py` is not edited. No column is dropped. No Currency, percent, or amount.

Vehicle Sales DocType **Pre-Delivery Inspection** (`autods/vehicle_sales/doctype/pre_delivery_inspection`). Series `PDI-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_sales_order` | Link to Vehicle Sales Order. Required. The order must exist. `docstatus` 2 is rejected. `docstatus` 0 and 1 are accepted. |
| `customer_name` | Data. Label Customer Name. Read only. The controller copies it from the order. A blank source stays blank. The salesperson does not type it. Not `allow_on_submit`. |
| `vehicle_unit` | Link to Vehicle Unit. Read only. The controller copies it from the order. The order must name a unit, and that unit must exist. Plate, chassis, engine, and `code` are not copied. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the order or the unit. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No Sales Invoice link. |

The form script reads the customer name and the unit when the order is chosen. The controller overwrites both on save and on submit. The delivery checklist, `odometer_reading`, and `gate_pass` stay on Vehicle Delivery Note. This document does not link that note. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row, and it does not create a Vehicle Delivery Note.

## ADR-048 — Release Authorization field list

Date: 11 December 2026 (Asia/Manila). The delivery checklist, odometer reading, Gate Pass No, `released_on`, and `released_by` stay on Vehicle Delivery Note. Paper release stays `paper_release_date` on Registration. This row is the authorization a salesperson records that the unit may be released. It is not a checklist line. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already owns the unit at handover and already has its 12-column workspace. This row adds one shortcut, Release Authorization, at col 4 beside Pre-Delivery Inspection. Those three shortcuts, with Discount Approval, fill one row. `hooks.py` is not edited. No column is dropped. No Currency, percent, or amount.

Vehicle Sales DocType **Release Authorization** (`autods/vehicle_sales/doctype/release_authorization`). Series `RA-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_sales_order` | Link to Vehicle Sales Order. Required. The order must exist. `docstatus` 2 is rejected. `docstatus` 0 and 1 are accepted. |
| `customer_name` | Data. Label Customer Name. Read only. The controller copies it from the order. A blank source stays blank. The salesperson does not type it. Not `allow_on_submit`. |
| `vehicle_unit` | Link to Vehicle Unit. Read only. The controller copies it from the order. The order must name a unit, and that unit must exist. Plate, chassis, engine, and `code` are not copied. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the order or the unit. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No Sales Invoice link. |

The form script reads the customer name and the unit when the order is chosen. The controller overwrites both on save and on submit. The delivery checklist, `odometer_reading`, `gate_pass`, `released_on`, and `released_by` stay on Vehicle Delivery Note. This document does not link that note and does not write those stamps. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row, and it does not create a Vehicle Delivery Note.

Still open: blocking Vehicle Delivery Note submit until this authorization exists; a second authorization for the same order.

## ADR-049 — Assignment field list

Date: 11 December 2026 (Asia/Manila). This row records which User is responsible for a vehicle sale. The quote, the order, and the delivery already have `salesperson` as a link to Sales Person. Those fields stay. This document does not copy that link and does not write it. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already has its 12-column workspace. This row adds one shortcut, Assignment, at col 4 after Release Authorization. Discount Approval, Pre-Delivery Inspection, and Release Authorization already fill the row above it. `hooks.py` is not edited. No column is dropped. No Currency, percent, or amount.

Vehicle Sales DocType **Assignment** (`autods/vehicle_sales/doctype/assignment`). Series `AS-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_sales_order` | Link to Vehicle Sales Order. Required. The order must exist. `docstatus` 2 is rejected. `docstatus` 0 and 1 are accepted. |
| `salesperson` | Link to User. Label Salesperson. Required. Whitespace is empty. When set, the User must exist. The user's name is not copied. Not read only. Not `allow_on_submit`. Not fetched from the order's Sales Person. |
| `customer_name` | Data. Label Customer Name. Read only. The controller copies it from the order. A blank source stays blank. Not `allow_on_submit`. |
| `vehicle_unit` | Link to Vehicle Unit. Read only. The controller copies it from the order. The order must name a unit, and that unit must exist. Plate, chassis, engine, and `code` are not copied. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the order, the User, or the unit. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No percent. No commission amount. No Sales Invoice link. |

The form script reads the customer name and the unit when the order is chosen. It does not set `salesperson`. The controller overwrites the User, the name, and the unit on save and on submit. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row, and it does not change the Sales Person link on the quote, the order, or the delivery.

Still open: requiring one assignment before the order is submitted; a second User for the same order.

## ADR-050 — Test Drive field list

Date: 11 December 2026 (Asia/Manila). This row records a drive. The desk names the unit, one Customer or a prospect name, the User responsible for the drive, and when it starts. The prospect name is text. It is not a link to Prospect, Lead, or Opportunity. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already has its 12-column workspace. This row adds one shortcut, Test Drive, at col 4 after Assignment. `hooks.py` is not edited. No column is dropped. No Currency, percent, or amount.

Vehicle Sales DocType **Test Drive** (`autods/vehicle_sales/doctype/test_drive`). Series `TD-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_unit` | Link to Vehicle Unit. Required. The unit must exist. The desk chooses it. It is not read only and it is not copied from an order. Plate, chassis, engine, and `code` are not copied. Not `allow_on_submit`. |
| `customer` | Link to Customer. Optional on the form. Exactly one of this and `prospect_name`. Whitespace is empty. When set, the Customer must exist. Not read only. Not `allow_on_submit`. |
| `prospect_name` | Data. Label Prospect Name. Optional on the form. The desk types it. Exactly one of this and `customer`. Whitespace is empty. Not a link. Not read only. Not `allow_on_submit`. |
| `salesperson` | Link to User. Label Salesperson. Required. Whitespace is empty. When set, the User must exist. The user's name is not copied. Not the Sales Person link on the quote, the order, or the delivery. Not `allow_on_submit`. |
| `starts_on` | Datetime. Label Starts On. Required. Whitespace is empty. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the unit or the User. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No percent. No end time. No odometer. No Sales Invoice link. No Vehicle Sales Order link. |

The form script clears `prospect_name` when a Customer is set, and clears `customer` when a prospect name is typed. It does not read the Customer, the unit, or the User. The controller overwrites the unit, the party, the User, and the start on save and on submit. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row.

Still open: an end time, a return odometer, and blocking another sale of the unit while the drive is out.

## ADR-051 — Desk documentation link

Date: 11 December 2026 (Asia/Manila). The same row is in `docs/autods/DECISION_LOG.md`. Every AutoDS DocType sets `documentation` to `/autods-docs/<slug>`. Frappe version-16 reads that property. The form Menu and the list Menu show an item labeled Documentation, and it opens the page. Any desk user who can open the form or the list can use it. On a new unsaved document, Frappe hides the form Menu. The list Menu still shows the item.

The pages are markdown in `autods/www/autods-docs/`. Each page lists the fields on that DocType. The pages do not state a price, a rate, a tax, or a balance. Money stays on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents.

No new DocType, role, module, or workspace shortcut. `hooks.py` is not edited. No column is dropped. The legacy Vehicle Unit file is not given new fields. Both Vehicle Unit JSON files point at `/autods-docs/vehicle-unit`. That page describes the Vehicle Sales form and lists the legacy file's fields under a separate heading. Child tables get the same property and their own page.

## ADR-052 — VIN Decode field list

Date: 12 December 2026 (Asia/Manila). Phase 4 starts with a saved decode. The desk names an existing Vehicle Unit. The controller writes the unit's make, model, and year as text. This row does not add a vehicle identity. VINCheck stays the shell ADR-031 left. Chassis stays Vehicle Unit `code`. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Vehicle Sales already has its 12-column workspace. This row adds one shortcut, VIN Decode, at col 4 after Test Drive. `hooks.py` is not edited. No column is dropped. No Currency, percent, or amount. Parts demand and workshop load stay out of this row.

Vehicle Sales DocType **VIN Decode** (`autods/vehicle_sales/doctype/vin_decode`). Series `VIN-.YYYY.-`. System Manager and Sales User may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `vehicle_unit` | Link to Vehicle Unit. Required. The unit must exist. The desk chooses it. Plate, chassis, engine, and `code` are not copied. The controller does not write the unit. Not `allow_on_submit`. |
| `decoded_make` | Data. Label Make. Read only. The controller writes the make stored on the unit, as text. Blank stays blank. Not a Vehicle Make link. Not `allow_on_submit`. |
| `decoded_model` | Data. Label Model. Read only. The controller writes the model stored on the unit, as text. Blank stays blank. Not a Vehicle Model link. Not `allow_on_submit`. |
| `decoded_year` | Data. Label Year. Read only. The controller writes `year_model` from the unit as text. Blank stays blank. A stored zero stays blank. A negative year is rejected. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the unit or the three texts. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No Sales Invoice link. |

The form shows the three texts when the unit is chosen. The controller writes them again on save and on submit. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row. It does not read VINCheck.

Still open: parts demand from compatibility, and workshop load from ShopFloor Schedule.

## ADR-053 — Parts Demand Suggestion field list

Date: 12 December 2026 (Asia/Manila). The desk names one Item and records a suggested quantity. The quantity is an Int. It is a count. No Currency. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Spareparts already has its workspace. This row adds one shortcut, Parts Demand Suggestion, at col 3 after Sales Invoice. `hooks.py` is not edited. No column is dropped. Workshop load stays out of this row. Parts Compatibility is not read.

Spareparts DocType **Parts Demand Suggestion** (`autods/spareparts/doctype/parts_demand_suggestion`). Series `PDS-.YYYY.-`. System Manager and Stock Manager may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `item` | Link to Item. Required. The Item must exist. The item code and name are not copied. The controller does not write the Item. Not `allow_on_submit`. |
| `suggested_quantity` | Int. Label Suggested Quantity. Required. `non_negative`. Zero or more. Blank is rejected. A negative number is rejected. Not an amount. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the Item or the quantity. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No Sales Invoice link. No Material Request. No Stock Entry. |

The controller writes the Item and the count again on save and on submit. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row.

Workshop load stays open.

## ADR-054 — Workshop Load Suggestion field list

Date: 12 December 2026 (Asia/Manila). The desk names one date and records a suggested job count. The count is an Int. It is a number of jobs. No Currency. The same row is in `docs/autods/DECISION_LOG.md`. No new Frappe module is created, so no desktop icon is added. Service already has its workspace. This row adds one shortcut, Workshop Load Suggestion, at col 3 after Sales Invoice. `hooks.py` is not edited. No column is dropped. ShopFloor Schedule is not read.

Service DocType **Workshop Load Suggestion** (`autods/service/doctype/workshop_load_suggestion`). Series `WLS-.YYYY.-`. System Manager, Service User, and Service Manager may create, submit, cancel, and amend. System Manager may also delete. No new role.

| Field | Choice |
|---|---|
| `load_date` | Date. Label Date. Required. A calendar day. Blank is rejected. A value that is not a date is rejected. Not `allow_on_submit`. |
| `suggested_job_count` | Int. Label Suggested Job Count. Required. `non_negative`. Zero or more. Blank is rejected. A negative number is rejected. Not an amount. Not `allow_on_submit`. |
| `status` | Select `Draft` then `Submitted`. Default Draft. Read only. Not copied on amend. Not `allow_on_submit`. Save stores Draft. Submit stores Submitted. Cancel stores Draft and does not change the date or the count. A draft cannot be labeled Submitted. |
| Amounts | Not fields. No Sales Invoice link. No Job Card. |

The controller writes the date and the count again on save and on submit. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row.

## ADR-055 — Customer repair history

Date: 12 December 2026 (Asia/Manila). The route is `/repair-history`, from `autods/www/repair-history.html` and `autods/www/repair_history.py`. The same section is in `docs/autods/DECISION_LOG.md` and `docs/project/DECISION_LOG.md`.

The portal session is the logged-in website user who has a Portal User row on a Customer (`user`, `parent`, `parenttype` Customer). Guest, a blank user, and a whitespace user are not a session. They are redirected to `/login?redirect-to=/repair-history` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." A portal user with a loaded list that produces no lines sees "There is no repair history."

History is Repair Order `docstatus` integer 1 and status Draft, Submitted, or Completed. Status Cancelled is absent. `docstatus` 0 and `docstatus` 2 are absent. A submitted order whose status is still Draft is shown on purpose. ADR-028: status is not `allow_on_submit`, and the controller does not write Submitted, Completed, or Cancelled. The JSON default is Draft, so a submitted order can still say Draft.

The line is the order name, the repair date (`YYYY-MM-DD` or blank), the Repair Type description or the stored code when that description is blank, and the status. One line per order name. No amounts. The page does not show plate, chassis, engine, address, email, mobile, odometer, advisor, or customer name.

Later, not built: records of insurance, warranty details, next PMS, and requesting a service appointment. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Customer Notice and `/customer-notice` are unchanged. No commission DocType.

## ADR-056 — Customer warranty details

Date: 12 December 2026 (Asia/Manila). The route is `/warranty-details`, from `autods/www/warranty-details.html` and `autods/www/warranty_details.py`. The same section is in `docs/autods/DECISION_LOG.md` and `docs/project/DECISION_LOG.md`.

The portal session is the logged-in website user who has a Portal User row on a Customer (`user`, `parent`, `parenttype` Customer). Guest, a blank user, and a whitespace user are redirected to `/login?redirect-to=/warranty-details` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." A portal user with a loaded list that produces no lines sees "There are no warranty details."

A Warranty Claim is shown when `docstatus` is integer 1, status is Submitted, and the Repair Order named on the claim has a customer that is one of this login's Portal User parents. Draft and cancelled claims are absent. Status Draft is absent. Submit writes Submitted. The unit's document name is not shown. The Sales Invoice is not shown. The line is the claim name, the repair order name, the failure date on that repair order (`YYYY-MM-DD` or blank), the coverage text on that repair order (or blank), and the status. Campaign, principal decision, failed-part return, and the warranty provider stay off the page. No amount, plate, chassis, engine, address, email, mobile, odometer, advisor, or customer name.

Later, not built: records of insurance, next PMS, and requesting a service appointment. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. Customer Notice and `/repair-history` are unchanged. No commission DocType.

## ADR-057 — Customer insurance records

Date: 12 December 2026 (Asia/Manila). The route is `/insurance-records`, from `autods/www/insurance-records.html` and `autods/www/insurance_records.py`. The same section is in `docs/autods/DECISION_LOG.md` and `docs/project/DECISION_LOG.md`.

The portal session is the logged-in website user who has a Portal User row on a Customer (`user`, `parent`, `parenttype` Customer). Guest, a blank user, and a whitespace user are redirected to `/login?redirect-to=/insurance-records` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." A portal user with a loaded list that produces no lines sees "There are no insurance records."

A record is a Repair Order with `docstatus` integer 1 and status Draft, Submitted, or Completed, whose customer is one of this login's Portal User parents, and which stores a claim number or an insurer. Status Cancelled is absent. `docstatus` 0 and `docstatus` 2 are absent. A submitted order whose status is still Draft is included because ADR-028 does not rewrite status. The insurer spot is `insurance_company` when that link has text, and `insurance` when the company is blank. Both links point at a Customer marked as an insurer. The vehicle owner's name is not shown. An order with neither a claim number nor an insurer is absent. The Insurance master, which stores only a code and a name, is not read. The line is the order name, the claim number (or blank), the insurer, and the status. No amount, plate, chassis, engine, address, email, mobile, or odometer.

Later, not built: next PMS, and requesting a service appointment. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. `/repair-history` and `/warranty-details` are unchanged. No commission DocType.

## ADR-058 — Customer appointment request

Date: 12 December 2026 (Asia/Manila). The route is `/appointment-request`, from `autods/www/appointment-request.html` and `autods/www/appointment_request.py`. The same section is in `docs/autods/DECISION_LOG.md` and `docs/project/DECISION_LOG.md`.

The portal session is the logged-in website user who has a Portal User row on a Customer (`user`, `parent`, `parenttype` Customer). Guest, a blank user, and a whitespace user are redirected to `/login?redirect-to=/appointment-request` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." and no form.

A request inserts one draft Service Appointment. Status is Scheduled. The page does not submit it. Submitting on the desk sets Confirmed. The customer is one of this login's Portal User parents. A posted customer that is not one of those parents is rejected. One parent and a blank posted customer uses that parent. The date, the start, and the end are required. The end must be after the start. Expected completion is the appointment date, because the desk requires that date. Subject is optional and at most 140 characters. No vehicle, plate, advisor, or mobile. No amount. The portal user has no Service User permission, so the page inserts with `ignore_permissions` only after the rules accept the request. No Website User row is added. The page then lists that login's appointments as the name, the date, and the status. Another customer's appointment stays off the list.

Later, not built: next PMS. No date for it is stored. No new DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. `/repair-history`, `/warranty-details`, and `/insurance-records` are unchanged. No commission DocType.

## ADR-059 — Customer next PMS

Date: 12 December 2026 (Asia/Manila). The route is `/next-pms`, from `autods/www/next-pms.html` and `autods/www/next_pms.py`. The same section is in `docs/autods/DECISION_LOG.md`.

Repair Order gains an optional Date, `next_pms_date`, label Next PMS Date, on the Details tab immediately after Repair Date. No default. Not read only. Not allow_on_submit. The advisor types it on the draft. After submit it stays. It is not a status. It stores no amount.

The portal session is the logged-in website user who has a Portal User row on a Customer. Guest, a blank user, and a whitespace user are redirected to `/login?redirect-to=/next-pms` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." A portal user whose loaded orders produce no date on or after the site date sees "There is no next PMS."

The page shows one line: the repair order name and the date `YYYY-MM-DD`. The date is the earliest `next_pms_date` on or after the site date among that login's Repair Orders with `docstatus` integer 1 and status Draft, Submitted, or Completed. A tie keeps the name that sorts first. Another customer's order stays off the page. No amount, plate, chassis, engine, address, email, mobile, odometer, advisor, or customer name.

Later, not built: a Principal Management module. Dealer Management is not a module, workspace, DocType, or desktop icon on develop. Vehicle Make and Principal Target stay in Vehicle Sales. No new module, desk icon, Module Workspace, or fifth dock button. No commission DocType. `hooks.py` is not edited. `customer_portal.html` stays unwired. `/repair-history`, `/warranty-details`, `/insurance-records`, and `/appointment-request` are unchanged.

## ADR-060 — Principal Management

Date: 13 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Principal Management is a Frappe module. Dealer Management is not a module, workspace, DocType, or desktop icon on develop. The principal records that exist are Vehicle Make and Principal Target. Both stay in Vehicle Sales. This module does not copy them and does not add a DocType.

The desktop icon Principal Management uses link type Workspace Sidebar and opens the Principal Management sidebar. The sidebar Home item opens the Principal Management workspace. The sidebar and the workspace link Vehicle Make and Principal Target. The workspace rows are 12 columns: a header, the two shortcuts, a header, and one card. There is no chart and no number card. There is no amount. Money stays on the Sales Invoice named by Principal Target.

There is no dock button. The dock stays Vehicle Sales, Service, Spareparts, and Sales and Pricing. The desktop icon reaches the module. `hooks.py` is not edited. No new role. No commission DocType. The Vehicle Sales workspace still does not list Principal Target. The AutoDS mark is unchanged.

## ADR-061 — Customer portal home

Date: 13 December 2026 (Asia/Manila). The route is `/customer-portal`, from `autods/www/customer-portal.html` and `autods/www/customer_portal.py`. The same section is in `docs/autods/DECISION_LOG.md`.

The portal session is the logged-in website user who has a Portal User row on a Customer (`user`, `parent`, `parenttype` Customer). Guest, a blank user, and a whitespace user are redirected to `/login?redirect-to=/customer-portal` before any database read. The page reads `frappe.session.user` and does not assign it. A login with no Customer portal parent sees "This login is not a portal user for a customer." and no cards. A portal user whose loaded records include no vehicle sees "There are no vehicles." The cards still show.

A vehicle is a Vehicle Unit whose customer is one of this login's Portal User parents, or whose document name is the vehicle unit on a qualifying Repair Order or Service Appointment for one of those customers. A qualifying Repair Order is `docstatus` integer 1 and status Draft, Submitted, or Completed, with the status text stripped. A qualifying Service Appointment is one this login's appointment page would list, including a cancelled appointment. The line is the make, the model, the variant, the year, the color, and the status. Blank parts are omitted. A positive year is shown. Zero, a negative year, and a status outside Available, Reserved, Sold, and In Service are omitted. When every part is blank the line is "Vehicle". The Vehicle Unit name is not shown, because that name is `code` and `code` is the chassis. Plate, engine, chassis, amounts, and the customer name are not shown. Another customer's unit stays off the page unless one of this login's qualifying repair orders or appointments names it.

The dashboard counts are integers from those same records. Vehicles is the number of lines. Repair orders is the number of qualifying repair orders. Warranty claims is the number of submitted Warranty Claims whose repair order is one of those. Insurance records is the number of those repair orders that store a claim number or an insurer. Appointments is the number of qualifying service appointments. Next PMS is the number of those repair orders whose Next PMS Date is on or after the site date, using the unstripped status, the same rule as `/next-pms`. Notices is the number of submitted Customer Notices `/customer-notice` would list. One detail shows the earliest of those Next PMS dates as `Next PMS` and `YYYY-MM-DD`, without the repair order name. The cards are links to `/repair-history`, `/warranty-details`, `/insurance-records`, `/appointment-request`, `/next-pms`, and `/customer-notice`. The page does not copy those lists.

No new DocType. No new module, desk icon, or dock button. No commission DocType. `hooks.py` is not edited. `autods/public/customer_portal.html` stays unwired. The six existing routes are unchanged.

## ADR-062 — Vehicle Unit ownership

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Unit records who owns the vehicle. `ownership` is a Select labeled Ownership on the Vehicle Sales Vehicle Unit. The options are a blank line, Dealership, and Customer. There is no default. The DocType does not require it.

`company` is a Link to Company. The DocType does not require it and does not default it. The form shows Company and marks it required only while Ownership is Dealership. A Dealership unit names a Company that exists. The controller reads `frappe.db.exists` and does not read Global Defaults or `default_company`.

`customer` stays the existing Customer link. The form marks it required only while Ownership is Customer. A Customer already filled stays when Ownership is blank or Dealership. A Customer unit stores no Company. A blank Customer on a Customer unit is rejected. The Customer must exist.

A blank Ownership saves. It stores no Company. `ownership_ambiguous` is 1. That Check is hidden and read only. While Ownership is blank, the line under the select is "Choose Dealership or Customer." Choosing Dealership or Customer clears that line. The client script clears a Company value when Ownership is not Dealership, and it sets Company required off. It does not clear Customer. It does not write `ownership_ambiguous`.

The patch `autods.patches.post_model_sync.set_vehicle_unit_ownership_ambiguous` is listed under `[post_model_sync]` in `autods/patches.txt`. It sets `ownership_ambiguous` to 1 where ownership is null or blank and the flag is not already 1. It does not set company or ownership. A second run writes nothing. It does not rewrite a submitted Sales Invoice, Payment Entry, Journal Entry, Stock Entry, or Vehicle Cost Ledger row.

The fields sit in the first column after Plate No: Ownership, then Company. Ownership Ambiguous is in the field order and is hidden. Status stays Available, Reserved, Sold, and In Service.

No new DocType. `hooks.py` is not edited. The legacy file `autods/autods/doctype/vehicle_unit` is not given these fields. No Currency field is added.

Later, not built: AUTODS-002 through AUTODS-011, fixtures, and the docs/remediation set.

The route stays `/autods-docs/vehicle-unit`. The opening sentence stays "Vehicle Unit is the vehicle in stock."

## ADR-063 — Vehicle Receiving ownership check

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Receiving checks a Vehicle Unit that is already selected or resolved from the chassis. A Dealership unit whose Company differs from the receiving Company is rejected. The check writes nothing on that unit: not company, not warehouse, and not cost. A Dealership unit of the same Company is received as before, including the existing warehouse and purchase price update. A Customer unit is not inventory and is rejected, so it is not overwritten. A blank ownership is not treated as Dealership or Customer. The check does not write an ownership or a company onto it.

No new DocType. This check does not insert or rewrite a Journal Entry or a Vehicle Cost Ledger row. `hooks.py` is not edited.

Later, not built: AUTODS-003 through AUTODS-011, fixtures, and the docs/remediation set.

## ADR-064 — Vehicle Delivery ownership check

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Delivery Note checks the selected Vehicle Unit. A Dealership unit whose Company differs from the delivery Company is rejected before cost is posted. The check writes nothing on that unit: not company, not warehouse, and not cost. A Dealership unit of the same Company is delivered as before, including the existing COGS cost ledger and journal. A Customer unit is not inventory and is rejected, so it is not delivered as stock. A blank ownership is not treated as Dealership or Customer. The check does not write an ownership or a company onto it.

No new DocType. Rejecting the bad case does not rewrite a Journal Entry. `hooks.py` is not edited.

Later, not built: AUTODS-004 through AUTODS-011, fixtures, and the docs/remediation set.

## ADR-065 — Journal account check

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

When Vehicle Sales Settings `auto_post_je` is on, Vehicle Receiving and Vehicle Delivery Note reject submit if a required account or the cost center is missing, was not found, is disabled, is a group, or belongs to another company. Receiving checks the Vehicle Inventory Account, Stock Received But Not Billed, and the Cost Center already on that document. Delivery checks the Vehicle Inventory Account, the Cost of Goods Sold Account, and the Cost Center. Those values still come from the document or the existing per-company Vehicle Sales Settings row. A blank company is not replaced with another company. The check runs before a Vehicle Cost Ledger row or a Journal Entry is written. It does not skip the journal with a message. When `auto_post_je` is off, this check does not run.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-005 through AUTODS-011, fixtures, and the docs/remediation set.

## ADR-066 — Company link check

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Sales Settings checks each per-company row on the server. Company is required and must exist. A duplicate company row is still rejected. An account, warehouse, or cost center on that row must exist, belong to that company, and be usable: not disabled, and not a group. A blank optional link stays blank. A blank company is not replaced from a linked account, warehouse, or cost center.

Service Settings and Spareparts Settings store a warehouse, a cost center, or an account, and they do not store a company. This check does not assign them one.

No new DocType. `hooks.py` is not edited. Frappe and ERPNext core are not changed. Client filters are not the check.

Later, not built: AUTODS-005 through AUTODS-009, AUTODS-011, fixtures, and the docs/remediation set.

## ADR-067 — Vehicle Cost Ledger company

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Cost Ledger no longer reads the user's default company. A blank company is taken from the originating submitted voucher when that document stores a company, or from the Vehicle Unit when Ownership is Dealership and that company is already stored. A blank ownership is not treated as Dealership, and a Customer unit is not a source. A company that differs from the vehicle's owning company or from the submitted reference document's company is rejected. No intercompany transfer is created.

The existing cost types stay. No second ledger. The opening backfill skips a unit that is not a Dealership unit with a stored company. It does not read a user default. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-005 through AUTODS-009, fixtures, and the docs/remediation set.

## ADR-068 — Journal failure stops the source

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Vehicle Receiving and Vehicle Delivery Note no longer keep going when a Journal Entry insert or submit fails. The error is not caught, and the controller does not commit. The source stores the journal, links the cost ledger, and updates the vehicle only after that journal call returns. A document that already stores a journal reuses that name and does not insert a second journal. The account check from ADR-065 still runs before a new journal is built.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-006 through AUTODS-009, fixtures, and the docs/remediation set.

## ADR-069 — Repair Order submitted status

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A new Repair Order stays Draft. Submit sets status to Submitted, unless it is already Completed. Cancel sets status to Cancelled. A submitted Repair Order cannot be saved back to Draft. An ordinary save leaves Completed as Completed. Creating a Sales Invoice does not set Completed. The migration sets Submitted where the document is submitted and the status is still blank or Draft, and Cancelled where the document is cancelled and the status is still blank, Draft, or Submitted. It leaves Completed, and it reports any other mismatch without changing it.

No new DocType. Sales Invoice amounts stay on the Sales Invoice. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: structured repair invoice links, duplicate payer billing, insurance fee item checks, AUTODS-006 through AUTODS-009, fixtures, and the docs/remediation set.

## ADR-070 — Repair invoice link

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Sales Invoice created from a Repair Order stores that Repair Order on `repair_order`. That is the fieldname the mapper and the accounting dimension already use. Install and migrate create the custom field when it is missing, and leave an existing custom field with that fieldname as the site saved it. The mapper writes the Repair Order name when the field is present. Sales Invoice amounts stay on the Sales Invoice. Historical invoices are not rewritten.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: duplicate payer billing, insurance fee item checks, AUTODS-006 through AUTODS-009, fixtures, and the docs/remediation set.

## ADR-071 — One payer per repair charge

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Repair Order charge is billed to one payer. The invoice mapper keeps each charge in one bill-type group. The same charge name in a second payer group stops the Sales Invoice. Frappe's copy of Repair Order Charges stays switched off, so the invoice items are the selected group's lines. The desk stores the payer on `frappe.flags.args`; the mapper reads that when its own argument is empty. An explicit argument still wins.

Sales Invoice amounts stay on the Sales Invoice. No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: insurance fee item checks, AUTODS-006 through AUTODS-009, fixtures, and the docs/remediation set.

## ADR-072 — Cancel stops when the journal or cost ledger cancel fails

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Cancelling a Vehicle Receiving or a Vehicle Delivery Note cancels the submitted Journal Entry and then the submitted Vehicle Cost Ledger before the source is marked cancelled. If either cancel fails, that error propagates and the source stays uncancelled. A missing link, and a link that is not submitted, is left as it is. This change does not set a vehicle status. Submitted journal and ledger rows are not rewritten. ADR-068, on the open journal-post pull request, is a different record, so this one is ADR-072.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-007 through AUTODS-009, insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-073 — Appointment company stays on the estimate and the order

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Service Appointment stores a Company. A new appointment with no company uses the user's default company. An appointment that already names a company keeps that company. A Repair Estimate and a Repair Order created from the appointment use that appointment company. The servicing company does not have to own the customer vehicle.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-008, AUTODS-009, insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-074 — Job Card keeps the Repair Order company

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Job Card created from a Repair Order stores that order's company. Job Card had no Company field, so this record adds one and sets it from the order. A company already on the Job Card stays. The user's default company is not written onto the Job Card. The servicing company does not have to own the vehicle.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-008, AUTODS-009, insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-075 — Spareparts Request uses the Repair Order or Job Card company

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Spareparts Request stores the Job Card company, or the Repair Order company when the Job Card has none. The Material Request created from that Spareparts Request uses the same company. The Material Request created from a Job Card by `_create_material_request_from_repair_order` uses that same company. A warehouse of another company stops either Material Request. The company is not taken from a selected warehouse or from the user's default. No intercompany purchase is created.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: AUTODS-009, insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-076 — A settings default belongs to the transaction company

Date: 14 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

Service Settings default warehouse is copied onto a Job Card Material Request when a sparepart line has no warehouse. That warehouse must belong to the Repair Order or Job Card company. A warehouse of another company stops the Material Request. A missing default stays missing and is not replaced with another company's warehouse.

Service Settings default cost center is not copied onto a transaction. Spareparts Settings default warehouse and default cost center are not copied onto a transaction. Stock Entry reads `default_parts_warehouse`, which is not a Service Settings field, so it does not apply the default warehouse. Those settings are not given a company. No new settings DocType is added.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-077 — Read-only vehicle cost comparison

Date: 15 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A Dealership Vehicle Unit that already stores a company can be compared with its submitted Vehicle Cost Ledger rows and the related Journal Entry GL lines. The stored cost is `current_cost`. The ledger total adds every submitted row and subtracts COGS, which is the existing cost formula. The GL total is the movement on the account stored on each of those rows for this company: a debit minus a credit, and COGS reduces the cost. A difference is reported. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from a ledger row, a journal, or a user default.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted journal, a cost ledger, or a vehicle cost. Delivery-versus-COGS and service reconciliation stay later.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-078 — Master records are named by the code they already store

Date: 15 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-077 is the read-only vehicle cost comparison on open pull request 243. This record is ADR-078.

Body Type, Financing Institution, Insurance, and Repair Concern store a `code` and were named by a prompt. Each now uses `autoname` `field:code` and `naming_rule` `By fieldname`. `code` is required and unique.

Work Area was named by `work_area_name`. It now uses `autoname` `field:work_area_code`. `work_area_code` is required. It was already unique. `naming_rule` stays `By fieldname`.

Concern Category already uses `autoname` `field:code`, and `code` is already required and unique. The DocType now stores `naming_rule` `By fieldname`.

VINCheck is named by `vin`. `vin` is required and unique. `notice_code` stays optional and is not the document name.

Masters that already name by their code are unchanged. That includes a title field that shows a description, a name, or a plate. Vehicle Unit stays `field:code`. The Vehicle Sales record keeps the plate as its title.

A migrate patch renames an existing row to its code only when that code is already filled and that value is unique among the rows of that DocType, and the target name is free or becomes free because another row in the same set moves off it. A blank code is not given a value. A repeated code is not rewritten, and those rows keep their names. The patch does not raise, so a row it cannot rename does not stop install.

An empty string in the code column is stored as NULL before the unique index is added. Frappe saves an empty unique field as NULL, and more than one empty value can remain. Where the same filled code is already on more than one row, MariaDB migrate would stop when it adds the unique index. The patch leaves a non-unique index with that field's name so Frappe keeps the index and install continues. The stored codes are not changed. New documents still validate the field as required and unique.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

Later, not built: insurance fee item checks, fixtures, and the docs/remediation set.

## ADR-079 — Delivery cost comparison

Date: 15 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A submitted Vehicle Delivery Note for a Dealership Vehicle Unit that already stores a company can be compared with three amounts. The unit cost relieved is the net credit on that delivery's Vehicle Inventory Account in its Journal Entry. The Vehicle Cost Ledger amount is the submitted COGS row for that delivery and that company. The Journal Entry COGS line is the net debit on that delivery's Cost of Goods Sold Account. A difference is reported. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from the delivery, a ledger row, or a journal.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted delivery, journal, cost ledger, or vehicle cost. Service reconciliation stays later.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-080 — Repair charge and invoice comparison

Date: 15 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A submitted Repair Order that already stores a company, and whose charges are each already placed on one payer, can be compared with the open Sales Invoices that store that Repair Order on `repair_order`. A charge is placed when its bill type is Customer, Insurance, or Warranty and its party is already stored: `bill_to` when that is set, otherwise the order's customer, insurance company, or warranty for that bill type. The charge amount is the amount on those charges. The invoice amount for the same payer is the sum of the item amounts on the draft or submitted Sales Invoices for that customer and `custom_repair_bill_type`, in that company. Item lines for the insurance fee items stored in Service Settings are left out of that sum. When a charge item is one of those fee items, the amounts cannot be separated, and the order is not compared. A difference is reported. A charge that is not placed is not compared and is not given a payer. A Sales Invoice with no customer or no repair bill type is not given a payer. A blank company is not filled from an invoice or a user default. A stored currency that differs is not converted.

The comparison does not rewrite a Repair Order, a charge, a Sales Invoice, or a journal. It does not insert a ledger.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-081 — Insurance fee comparison

Date: 15 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-080 is the repair invoice comparison. This record is ADR-081.

A submitted Repair Order that already stores a company can be compared with the insurance fee amounts it stores and the customer Sales Invoice lines that use the insurance fee items stored in Service Settings. The fees are participation, depreciation, and other fees charged to the customer. Each fee amount is the amount stored on the order. The invoice amount is the sum of the item amounts on the draft or submitted Customer Sales Invoices for that order's customer and company, on the item Service Settings stores for that fee. A difference is reported. A fee with an amount and no item is reported and is not given an item. A fee item that is also a charge item, or that is shared by two fees, is not split. A blank customer is not used as the payer for a fee that has an amount. A blank company is not filled from an invoice. A stored currency that differs is not converted.

The comparison does not rewrite a Repair Order, a fee, a Sales Invoice, or a journal. It does not insert a ledger.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-082 — Receiving cost comparison

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

A submitted Vehicle Receiving for a Dealership Vehicle Unit that already stores a company can be compared with three amounts. The received cost is the total cost stored on the receiving. The Vehicle Cost Ledger amount is the submitted rows for that receiving and that company. The Journal Entry inventory line is the net debit on that receiving's Vehicle Inventory Account. A difference is reported. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from the receiving, a ledger row, or a journal.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted receiving, journal, cost ledger, or vehicle cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-083 — Receiving clearing comparison

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-082 compares the inventory debit. This record is ADR-083.

A submitted Vehicle Receiving for a Dealership Vehicle Unit that already stores a company can be compared with two amounts. The received cost is the total cost stored on the receiving. The clearing credit is the net credit on that receiving's Stock Received But Not Billed account in its Journal Entry. A difference is reported. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from the receiving or a journal. The Vehicle Inventory Account is not the clearing amount.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted receiving, journal, cost ledger, or vehicle cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-084 — Receiving purchase price comparison

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-083 is the clearing comparison. This record is ADR-084.

A submitted Vehicle Receiving for a Dealership Vehicle Unit that already stores a company can be compared when that unit already stores this receiving. The purchase price is the purchase price stored on the unit. The received base cost is the base cost stored on the receiving. A difference is reported. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from the receiving. A unit that stores a different receiving is not a source. Freight, other landed cost, and the total cost are not the purchase price.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted receiving, journal, cost ledger, or vehicle cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-085 — Receiving purchase date comparison

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-084 is the purchase price comparison. This record is ADR-085.

A submitted Vehicle Receiving for a Dealership Vehicle Unit that already stores a company can be compared when that unit already stores this receiving. The purchase date is the purchase date stored on the unit. The receiving date is the posting date stored on the receiving. A difference is reported. A blank date is left blank. A blank ownership is not compared and is not treated as Dealership. A Customer unit is not a source. A blank company is not filled from the receiving. A unit that stores a different receiving is not a source.

The comparison does not insert a Vehicle Cost Ledger row. It does not rewrite a submitted receiving, journal, cost ledger, or vehicle cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-086 — Warranty claim and invoice links

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-085 is the purchase date comparison. This record is ADR-086.

A submitted Warranty Claim that already stores a Sales Invoice can be compared with that invoice. The claim stores no amount. The comparison is the stored links. When the invoice stores a Vehicle Unit, it is compared with the claim's Vehicle Unit. When the invoice stores a Repair Order, it is compared with the claim's Repair Order. When the Repair Order already stores a company and the invoice's company differs, that is reported. A blank invoice link is not filled from the claim. A blank company is not filled from the invoice. A claim with no Sales Invoice is not compared. A cancelled invoice is reported.

The comparison does not rewrite a claim, a repair order, or an invoice. It does not insert a ledger.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-087 — Material Issue and Stock Ledger

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-086 is the warranty claim and invoice link comparison. This record is ADR-087.

A submitted Stock Entry that already stores a company and whose purpose is Material Issue can be compared with its Stock Ledger Entry rows. The movement quantity is the quantity stored on the Stock Entry lines for each item. The ledger quantity is the outgoing quantity: the stored actual quantity with its sign reversed. A Material Issue stores a negative stock ledger quantity. A Stock Ledger row for another voucher, a cancelled row, or a row for a different company is not part of that quantity. A different company is reported. A blank company is not filled from a ledger row. A draft Stock Entry is not compared. A purpose other than Material Issue is not compared.

The comparison does not rewrite a stock entry. It does not insert a Stock Ledger Entry.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-088 — Material Transfer and Stock Ledger

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-087 is the Material Issue comparison. This record is ADR-088.

A submitted Stock Entry that already stores a company and whose purpose is Material Transfer can be compared with its Stock Ledger Entry rows. The movement quantity is the transfer quantity stored on the Stock Entry lines for each item. The outgoing quantity is the stored actual quantity at the line's source warehouse, with its sign reversed. The incoming quantity is the stored actual quantity at the line's target warehouse. A Material Transfer stores a negative stock ledger quantity at the source and a positive stock ledger quantity at the target. A row for another voucher, a cancelled row, or a row for a different company is not part of those quantities. A different company is reported. A blank company is not filled from a ledger row. A blank source or target warehouse is not filled from another warehouse. A draft Stock Entry is not compared. A purpose other than Material Transfer is not compared.

The comparison does not rewrite a stock entry. It does not insert a Stock Ledger Entry.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-089 — Material Receipt and Stock Ledger

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-088 is the Material Transfer comparison. This record is ADR-089.

A submitted Stock Entry that already stores a company and whose purpose is Material Receipt can be compared with its Stock Ledger Entry rows. The movement quantity is the transfer quantity stored on the Stock Entry lines for each item. The ledger quantity is the stored actual quantity at the line's target warehouse. A Material Receipt stores a positive stock ledger quantity at the target. A row for another voucher, a cancelled row, or a row for a different company is not part of that quantity. A different company is reported. A blank company is not filled from a ledger row. A blank target warehouse is not filled from another warehouse. A draft Stock Entry is not compared. A purpose other than Material Receipt is not compared.

The comparison does not rewrite a stock entry. It does not insert a Stock Ledger Entry.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-090 — Vehicle Sales Order unit company

Date: 16 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-089 is the Material Receipt comparison. This record is ADR-090.

A Vehicle Sales Order that names a Vehicle Unit checks that unit before the order is saved and again before the unit is reserved. A customer-owned unit cannot be reserved. A Dealership unit whose stored company differs from the company already stored on the order cannot be ordered for that company. A blank ownership is not treated as Dealership. A blank company is not filled from the unit or from the order. The check does not write a company, an ownership, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-091 — Vehicle Receiving creates a dealership unit

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-090 is the Vehicle Sales Order unit company check. This record is ADR-091.

When Vehicle Receiving submits with no Vehicle Unit, and auto-create is on, the new Vehicle Unit is Dealership-owned by the company already stored on that receiving. Customer is cleared before insert. A blank company is not filled from a user default, a warehouse, or another company. Vehicle Unit ownership validation still runs on insert. That validation is not skipped.

A unit already selected or resolved from the chassis is not given an ownership or a company by this creation. ADR-063 still rejects a customer-owned unit and a Dealership unit of another company. A blank ownership on an existing unit is not written. Cancel clears the receiving link on the unit and does not write ownership or company.

Total cost remains base cost plus freight plus other landed cost. This record does not post a second ledger.

No new DocType. No new field. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-092 — One submitted order per Vehicle Unit

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-091 is the automatic Vehicle Receiving ownership. This record is ADR-092.

A Vehicle Unit has at most one submitted Vehicle Sales Order. Submit locks that Vehicle Unit row, then rejects the order when another submitted Vehicle Sales Order already names the unit, when the unit status is Reserved, or when the unit status is Sold. The same customer and a different customer are both rejected. A draft that names the unit is rejected on those same conflicts. A draft is not itself an active reservation. A cancelled order is not an active reservation. The first submitted order sets the unit to Reserved and stores that order's customer when the status is empty or Available. A status other than empty, Available, Reserved, or Sold, including In Service, is left unchanged when no other submitted order names the unit. Cancelling the submitted order sets a Reserved unit back to Available, and a later order may reserve it. The check does not write a company, an ownership, or a cost. It does not insert a ledger.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-093 — Vehicle Sales Order cancel keeps a surviving reservation

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-092 is one submitted order per Vehicle Unit. This record is ADR-093.

ADR-092 stops a new order from submitting while another submitted Vehicle Sales Order names the same Vehicle Unit. A unit that already has two submitted orders, from before that rule or from older data, is not rewritten by this record. Cancelling one of those orders sets the unit from Reserved to Available only when no other submitted Vehicle Sales Order still names that unit. A surviving submitted order keeps the unit Reserved. Sold, In Service, and Available are not rewritten. The customer stored on the unit is not rewritten. Release locks the Vehicle Unit row before reading its status. Vehicle Delivery Note cancel is unchanged.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-094 — Parts Supersession chain

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-093 is the Vehicle Sales Order cancel that keeps a surviving reservation. This record is ADR-094.

Parts Supersession save rejects a blank Original Part, a blank Superseded Part, and the same item in both fields. The message names both fields. Desk and the API both use this check.

An Active Direct Replacement that is not Two-Way is a directed edge from Original Part to Superseded Part. Save reads the other Active Direct Replacement rows that are not Two-Way. It rejects the edge when the Superseded Part leads back to the Original Part. The message shows that cycle. An Inactive row is not an edge. A Two-Way row is not an edge. Upgrade, Downgrade, and Alternative are not edges. A chain that ends at a part with no further direct replacement is saved. A Two-Way alternative is saved. A mutual Alternative is saved.

The check does not choose a part on a quotation, a sales order, a delivery, or a stock transaction. It does not change Item quantity. It does not rewrite a supersession that is already saved. A self-reference saved before this check fails on the next save. Delete that row.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-095 — Repair Estimate approval saves status only

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-094 is the Parts Supersession chain. This record is ADR-095. ADR-015 still decides who may set Approved: Administrator, Service Manager, or System Manager. The Select options stay Draft, Submitted, Approved, Rejected, and Converted to RO.

`RepairEstimate.approve` reloads the stored estimate, then saves status from Submitted to Approved. `docstatus` stays 1. `status` is the only Repair Estimate field with `allow_on_submit`. Frappe does not call `validate` on that save. `before_update_after_submit` allows that one transition, and only when `approve` set it. A direct edit of status on a submitted estimate is rejected, including Rejected, Draft, Converted to RO, and Approved typed into the Select. An unchanged status still saves. A draft may still be saved as Rejected. A draft or cancelled estimate is not approved. Approving an estimate that is already Approved does not save again.

Charge lines stay locked. Repair Estimate Charges has no `allow_on_submit`. The approval save does not set `ignore_validate_update_after_submit`. Submit still stores Submitted with `db.set_value` in `on_submit`. Creating a Repair Order still stores Converted to RO with `db.set_value`.

No new DocType. No new field. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-096 — Service Template warehouse follows the transaction company

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-095 is the Repair Estimate approval that saves status only. This record is ADR-096.

A shared Service Template may name a warehouse on a parts row. Loading that template onto a Repair Estimate or a Repair Order copies the warehouse only when it is an enabled leaf warehouse of the company already stored on that document. A warehouse of another company is not copied. A disabled warehouse is not copied. A group warehouse is not copied. A warehouse is not copied when the document has no company. The load tells the user to set a warehouse of the document company. The omitted warehouse is not replaced with a different warehouse.

Saving a Repair Estimate or a Repair Order rejects a charge warehouse that is not an enabled leaf of the document company. A blank warehouse stays blank. A company change does not keep a warehouse of the previous company. A manual warehouse of another company is rejected. Creating a Repair Order from an estimate copies the estimate warehouse, and the order check rejects one that does not belong to the order company.

A Material Request created from those parts still takes its company from the Repair Order or the Job Card. `check_warehouses` still rejects a warehouse of another company. A disabled warehouse and a group warehouse are also rejected. A missing line warehouse is still filled only from Service Settings default warehouse when that default belongs to the service company. A disabled or group default is not used. A missing warehouse is not filled from another company.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-097 — Customer Vehicle Unit company default

Date: 18 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-096 is the Service Template warehouse that follows the transaction company. This record is ADR-097.

Creating a Vehicle Unit whose Ownership is Customer leaves Company unset when the caller omits it. A null Company is the same as an omitted Company. Frappe fills a missing Company from the signed-in user's default before validation. That filled value is removed for Customer ownership before the ownership check runs. An empty Company is kept empty. The form script still clears Company when Ownership is not Dealership, and insert accepts that empty Company. A Company the caller named is kept, and Customer ownership still rejects it. Dealership ownership still keeps a Company that was filled because the caller omitted it. A blank Ownership still keeps that filled Company, and the ownership check still rejects it. The check does not read Global Defaults. It does not clear a Company while saving an existing Vehicle Unit.

No new DocType. No new field. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-098 — Vehicle Sales Quote unit company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-097 is the Customer Vehicle Unit company default. This record is ADR-098.

A Vehicle Sales Quote that names a Vehicle Unit checks that unit before the quote is saved and again before the quote is submitted. A customer-owned unit cannot be quoted. A Dealership unit whose stored company differs from the company already stored on the quote cannot be quoted for that company. A quote with no Vehicle Unit is left as it is. A blank ownership is not treated as Dealership. A blank company is not filled from the unit or from the quote. The check does not reserve the unit. It does not write a company, an ownership, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-099 — Connections tab on transaction documents

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-098 is the Vehicle Sales Quote unit company. This record is ADR-099.

Each AutoDS transaction document gains the standard Frappe Connections tab: a Tab Break named `connections_tab`, labeled Connections, with Show Dashboard on. The tab is the last field. Dashboard links name only relationships already stored as a Link field, a Dynamic Link, or a child-table Link. A document with no such stored relationship still has the tab, and the links list stays empty. Masters, child tables, settings, Vehicle Unit, and VINCheck are unchanged. Existing dashboard links stay. Legacy child tables stay. No business field is added. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-100 — Vehicle Sales Order quote company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-099 is the Connections tab on transaction documents. This record is ADR-100.

A Vehicle Sales Order that names a Vehicle Sales Quote checks that quote before the order is saved and again before the unit is reserved. A quote whose stored company differs from the company already stored on the order cannot be ordered for that company. An order with no Vehicle Sales Quote is left as it is. A blank company is not filled from the quote or from the order. The check does not write a company, a quote, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-101 — Vehicle Delivery Note order company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-100 is the Vehicle Sales Order quote company. This record is ADR-101.

A Vehicle Delivery Note that names a Vehicle Sales Order checks that order before the delivery is saved and again before cost is posted. An order whose stored company differs from the company already stored on the delivery cannot be delivered for that company. A delivery with no Vehicle Sales Order is left as it is. A blank company is not filled from the order or from the delivery. The check does not write a company, an order, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-102 — Vehicle Receiving purchase order company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-101 is the Vehicle Delivery Note order company. This record is ADR-102.

A Vehicle Receiving that names a Purchase Order checks that order before the receiving is saved and again before a unit is created or cost is posted. A purchase order whose stored company differs from the company already stored on the receiving cannot be received for that company. A receiving with no Purchase Order is left as it is. A blank company is not filled from the purchase order or from the receiving. The check does not write a company, a purchase order, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-103 — Sales Invoice order company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-102 is the Vehicle Receiving purchase order company. This record is ADR-103.

A Sales Invoice that names a Vehicle Sales Order checks that order before the invoice is saved and again before the invoice link is written on the unit or the delivery. An order whose stored company differs from the company already stored on the invoice cannot be invoiced for that company. An invoice with no Vehicle Sales Order is left as it is. A blank company is not filled from the order or from the invoice. The check does not write a company, an order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-104 — Sales Invoice delivery company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-103 is the Sales Invoice order company. This record is ADR-104.

A Sales Invoice that names a Vehicle Delivery Note checks that delivery before the invoice is saved and again before the invoice link is written on the unit or the delivery. A delivery whose stored company differs from the company already stored on the invoice cannot be invoiced for that company. An invoice with no Vehicle Delivery Note is left as it is. A blank company is not filled from the delivery or from the invoice. The check does not write a company, a delivery, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-105 — Sales Invoice unit company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-104 is the Sales Invoice delivery company. This record is ADR-105.

A Sales Invoice that names a Vehicle Unit checks that unit before the invoice is saved and again before the invoice link is written on the unit or the delivery. A customer-owned unit cannot be invoiced. A Dealership unit whose stored company differs from the company already stored on the invoice cannot be invoiced for that company. An invoice with no Vehicle Unit is left as it is. A repair invoice that is not a vehicle sale is left as it is. A blank ownership is not treated as Dealership. A blank company is not filled from the unit or from the invoice. The check does not write a company, a unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-106 — Vehicle Delivery Note order unit

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-105 is the Sales Invoice unit company. This record is ADR-106.

A Vehicle Delivery Note that names a Vehicle Sales Order checks that order's Vehicle Unit before the delivery is saved and again before cost is posted. An order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the delivery cannot be delivered as that unit. A delivery with no Vehicle Sales Order is left as it is. A blank unit is not filled from the order or from the delivery. The check does not write a unit, an order, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-107 — Vehicle Sales Order quote unit

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-106 is the Vehicle Delivery Note order unit. This record is ADR-107.

A Vehicle Sales Order that names a Vehicle Sales Quote checks that quote's Vehicle Unit before the order is saved and again before the unit is reserved. A quote whose stored Vehicle Unit differs from the Vehicle Unit already stored on the order cannot be ordered as that unit. An order with no Vehicle Sales Quote is left as it is. A quote with no Vehicle Unit is left as it is. A blank unit is not filled from the quote or from the order. The check does not write a unit, a quote, or a cost.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-108 — Sales Invoice order unit

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-107 is the Vehicle Sales Order quote unit. This record is ADR-108.

A Sales Invoice that names a Vehicle Sales Order checks that order's Vehicle Unit before the invoice is saved and again before the invoice link is written on the unit or the delivery. An order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the invoice cannot be invoiced as that unit. An invoice with no Vehicle Sales Order is left as it is. A repair invoice that is not a vehicle sale is left as it is. A blank unit is not filled from the order or from the invoice. The check does not write a unit, an order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-109 — Sales Invoice delivery unit

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-108 is the Sales Invoice order unit. This record is ADR-109.

A Sales Invoice that names a Vehicle Delivery Note checks that delivery's Vehicle Unit before the invoice is saved and again before the invoice link is written on the unit or the delivery. A delivery whose stored Vehicle Unit differs from the Vehicle Unit already stored on the invoice cannot be invoiced as that unit. An invoice with no Vehicle Delivery Note is left as it is. A repair invoice that is not a vehicle sale is left as it is. A blank unit is not filled from the delivery or from the invoice. The check does not write a unit, a delivery, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-110 — Principal Settings brand

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-109 is the Sales Invoice delivery unit. This record is ADR-110.

Principal Settings is a Single in Principal Management. The only field is `brand`, a required Data with default Principal Management. The desk icon name is that brand. A blank brand keeps Principal Management. Saving Principal Settings writes the brand onto the existing Desktop Icon named Principal Management, as `label`. The record name stays Principal Management, so migrate still finds `autods/desktop_icon/principal_management.json` and does not add a second icon. The icon still opens the Principal Management sidebar. `read_desk_icon_name` reads `brand` from Principal Settings. After install and after migrate, `apply_desk_icon_name` writes that name onto the icon, because migrate reimports the shipped label.

Vehicle Make and Principal Target stay in Vehicle Sales. No warranty claim, order management, advisory, or ERPNext sync. No amount. No dock button. No second ledger.

## ADR-111 — Sales Invoice delivery order

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-109 is the Sales Invoice delivery unit. ADR-110 is recorded on open pull request 296. This record is ADR-111.

A Sales Invoice that names a Vehicle Delivery Note checks that delivery's Vehicle Sales Order before the invoice is saved and again before the invoice link is written on the unit or the delivery. A delivery whose stored Vehicle Sales Order differs from the Vehicle Sales Order already stored on the invoice cannot be invoiced as that order. An invoice with no Vehicle Delivery Note is left as it is. A repair invoice that is not a vehicle sale is left as it is. A blank order is not filled from the delivery or from the invoice. The check does not write an order, a delivery, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-112 — Job Card Repair Order company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-111 is the Sales Invoice delivery order. ADR-110 is recorded on open pull request 296. This record is ADR-112.

A Job Card that names a Repair Order checks that order's company before the Job Card is saved and again before submit marks the Job Card completed. A Repair Order whose stored company differs from the company already stored on the Job Card cannot be used on a Job Card for that company. A Job Card with no Repair Order is left as it is. A blank company is not filled from the Repair Order or from the Job Card. The check does not write a company, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-113 — Job Card Repair Order unit

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-110 is the Principal Settings brand. ADR-111 is the Sales Invoice delivery order. ADR-112 is the Job Card Repair Order company. This record is ADR-113.

A Job Card that names a Repair Order checks that order's Vehicle Unit before the Job Card is saved and again before submit marks the Job Card completed. A Repair Order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the Job Card cannot be used on a Job Card for Vehicle Unit other than the order unit. A Job Card with no Repair Order is left as it is. A blank unit is not filled from the Repair Order or from the Job Card. The check does not write a unit, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-114 — Principal Management connection

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-113 is the Job Card Repair Order unit. ADR-112 is the Job Card Repair Order company. ADR-110 is Principal Settings brand. This record is ADR-114.

Principal Management holds the dealer connection to the principal ERPNext. Principal Settings keeps `brand` as the desk icon name and adds `auto_sync` and a table of Principal Connection. Each connection names Company, Vehicle Make, Supplier, an HTTPS remote URL, Remote Company, Password API Key and API Secret, and the remote claim, order, and advisory DocType names. Company is typed. It is never filled from the user default or Global Defaults. Secrets stay on the site. Connect uses token auth, refuses a redirect to another host, confirms the remote company, and writes Principal Sync Log with secrets redacted.

Warranty Claim stays in Service. After submit, sync posts the claim, the Vehicle Unit chassis (`code`), and the Repair Order warranty facts. Inbound sync writes only Repair Order `principal_decision`. The claim shows that decision and the Repair Order company. It stores no amount. Principal Order is the dealer request. Rates stay on Purchase Order. Create Purchase Order copies item and quantity. Rate comes from the buying Item Price when one exists, otherwise buying types the rate. Principal Advisory, Principal Coverage Rule, and Principal Catalog Row stage inbound records. Catalog Accept writes the existing make, model, variant, or Item and does not write `base_price`. A submitted recall may open or create a Repair Order with company left blank. Principal Target stays in Vehicle Sales. Inbound quantity writes a Draft.

Vehicle Make and Principal Target stay in Vehicle Sales. Warranty Claim stays in Service. Money stays on ERPNext documents. No second ledger. No second Vehicle Unit. No second Warranty Claim. No dock button. No hardcoded brand. `hooks.py` adds the hourly sync job and the Repair Order and Job Card notice script.

## ADR-115 — Pre-Delivery Inspection checklist

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-047 is the Pre-Delivery Inspection field list. ADR-114 is the Principal Management connection. This record is ADR-115.

Pre-Delivery Inspection gains a Checklist table. Each row is Pre-Delivery Inspection Checklist. The row names Delivery Checklist Item. Description is copied from that item and is read only. The salesperson ticks Checked and may write Remarks. When the table is empty, save and the form load every Delivery Checklist Item, ordered by code. Load Checklist adds a master line that is not already on the inspection. A blank item, a missing item, and a duplicate item are rejected. Submit does not require every line to be ticked. An empty master leaves the table empty. Sales User may read Delivery Checklist Item. Sales User may not create, write, or delete that master. System Manager keeps those rights.

The delivery checklist, odometer reading, and gate pass stay on Vehicle Delivery Note. Service Inspection stays the workshop inspection. No checklist line is hardcoded. No Currency, percent, or amount. No new role. No new module. `hooks.py` is not edited. The controller does not insert a Sales Invoice, Journal Entry, Payment Entry, Stock Entry, or Vehicle Cost Ledger row, and it does not create a Vehicle Delivery Note.

## ADR-116 — Vehicle Unit photo gallery

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-115 is the Pre-Delivery Inspection checklist. ADR-114 is the Principal Management connection. This record is ADR-116.

The Vehicle Unit desk form keeps the same DocType fields, status strings Available, Reserved, Sold, and In Service, and the Vehicle Sales workspace link. Details shows attachment photos on the left, with previous, next, a larger view, and Add Photo. An empty gallery shows a car placeholder. The right side shows plate, status, a short make-model summary, and the existing fields in a Vehicle Information card. Comments and Activity stay under the form, full width. Specifications, Vehicle Sales, Configurations & Accessories, and Insurance stay as they are. No new DocType. No new field. The hidden Image field is filled from the first added photo when it is blank, so existing photo readers still find a picture. `hooks.py` loads the Vehicle Unit form script and stylesheet.

## ADR-117 — Principal app API and webhook

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-116 is the Vehicle Unit photo gallery. ADR-114 is the Principal Management connection. This record is ADR-117.

Principal Management talks to a separate site that runs the AutoDS Principal app. Principal Settings keeps `brand` and adds `site_identifier` and `dealer_code`. Those two values are typed. Company is still typed on each connection. Connect still uses HTTPS token auth and now also calls the principal ping method.

The dealer site publishes `get_export`. The payload holds submitted or cancelled Vehicle Delivery Note and Warranty Claim rows only: name, docstatus, dates, chassis, make, Repair Order warranty facts. Customer contact, plate, cost, and ledger lines stay off. After a delivery or claim submit or cancel, Auto Sync posts that row to the principal webhook `receive_export`. The principal writes a decision or a target quantity through `receive`. A decision writes Repair Order `principal_decision`. A target writes a Draft Principal Target quantity. Warranty Claim stays in Service. Money stays on ERPNext documents. No second ledger. No dock button.

## ADR-118 — Principal webhook replaces generic claim upsert

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-117 is the principal app API and webhook. This record is ADR-118.

A successful Connect now requires the AutoDS Principal ping method, so the remote site is that app. Warranty Claim submit posts the least-privilege webhook. It does not upsert a generic remote claim DocType. Hourly Auto Sync posts the current export, grouped by company and make. `get_export` may return empty delivery and claim lists so the principal site can pull. Principal Order sync stays on ADR-114. Warranty Claim stays in Service. No second ledger. No dock button.

## ADR-119 — Repair Estimate appointment company

Date: 21 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-110 is the Principal Settings brand. ADR-111 is the Sales Invoice delivery order. ADR-112 is the Job Card Repair Order company. ADR-113 is the Job Card Repair Order unit. ADR-114 is the Principal Management connection. ADR-115 is the Pre-Delivery Inspection checklist. ADR-116 is the Vehicle Unit photo gallery. ADR-117 is the principal app API and webhook. ADR-118 is the principal webhook that replaces the generic claim upsert. This record is ADR-119.

A Repair Estimate that names a Service Appointment checks that appointment's company before the estimate is saved and again before submit. A Service Appointment whose stored company differs from the company already stored on the estimate cannot be used on a Repair Estimate for that company. An estimate with no Service Appointment is left as it is. A blank company is not filled from the Service Appointment or from the estimate. The check does not write a company, a Service Appointment, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-120 — Repair Estimate appointment unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-119 is the Repair Estimate appointment company. ADR-113 is the Job Card Repair Order unit. This record is ADR-120.

A Repair Estimate that names a Service Appointment checks that appointment's Vehicle Unit before the estimate is saved and again before submit. A Service Appointment whose stored Vehicle Unit differs from the Vehicle Unit already stored on the estimate cannot be used on a Repair Estimate for that Vehicle Unit. An estimate with no Service Appointment is left as it is. A blank unit is not filled from the Service Appointment or from the estimate. The check does not write a unit, a Service Appointment, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-122 — Repair Order appointment unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-120 is the Repair Estimate appointment unit. ADR-123 is the Repair Order appointment company. The Repair Order appointment company check is on develop. This record is ADR-122.

A Repair Order that names a Service Appointment checks that appointment's Vehicle Unit before the order is saved and again before submit. A Service Appointment whose stored Vehicle Unit differs from the Vehicle Unit already stored on the order cannot be used on a Repair Order for that Vehicle Unit. An order with no Service Appointment is left as it is. A blank unit is not filled from the Service Appointment or from the order. The check does not write a unit, a Service Appointment, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-123 — Repair Order appointment company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-119 is the Repair Estimate appointment company. ADR-122 is the Repair Order appointment unit. This record is ADR-123.

A Repair Order that names a Service Appointment checks that appointment's company before the order is saved and again before submit. A Service Appointment whose stored company differs from the company already stored on the order cannot be used on a Repair Order for that company. An order with no Service Appointment is left as it is. A blank company is not filled from the Service Appointment or from the order. The check does not write a company, a Service Appointment, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-124 — Repair Order estimate company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-122 is the Repair Order appointment unit. ADR-123 is the Repair Order appointment company. This record is ADR-124.

A Repair Order that names a Repair Estimate checks that estimate's company before the order is saved and again before submit. A Repair Estimate whose stored company differs from the company already stored on the order cannot be used on a Repair Order for that company. An order with no Repair Estimate is left as it is. A blank company is not filled from the Repair Estimate or from the order. The check does not write a company, a Repair Estimate, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-125 — Repair Order estimate unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-122 is the Repair Order appointment unit. ADR-123 is the Repair Order appointment company. ADR-124 is the Repair Order estimate company. This record is ADR-125.

A Repair Order that names a Repair Estimate checks that estimate's Vehicle Unit before the order is saved and again before submit. A Repair Estimate whose stored Vehicle Unit differs from the Vehicle Unit already stored on the order cannot be used on a Repair Order for that Vehicle Unit. An order with no Repair Estimate is left as it is. A blank unit is not filled from the Repair Estimate or from the order. The check does not write a unit, a Repair Estimate, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-126 — ShopFloor Schedule Job Card unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-125 is the Repair Order estimate unit on develop. ADR-113 is the Job Card Repair Order unit. ADR-124 is the Repair Order estimate company. This record is ADR-126.

A ShopFloor Schedule that names a Job Card checks that Job Card's Vehicle Unit before the schedule is saved and again before submit. A Job Card whose stored Vehicle Unit differs from the Vehicle Unit already stored on the schedule cannot be used on a ShopFloor Schedule for that Vehicle Unit. A schedule with no Job Card is left as it is. A blank unit is not filled from the Job Card or from the schedule. The check does not write a unit, a Job Card, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-127 — Service Appointment amend

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-126 is the ShopFloor Schedule Job Card unit. This record is ADR-127.

A cancelled Service Appointment can be amended. The form has Amended From, a read-only link to the cancelled appointment. Status and Cancellation Reason are not copied. A new amended draft starts as Scheduled, with a blank Cancellation Reason. Repair Estimate and Repair Order stay uncopied. The cancelled appointment stays cancelled. Submit of the replacement still moves Scheduled to Confirmed.

No new DocType. One new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-128 — Service Appointment cancel reason

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-127 is the Service Appointment amend. ADR-125 is the Repair Order estimate unit. This record is ADR-128.

A submitted Service Appointment is cancelled from Cancel. The desk asks for Cancellation Reason, stores that text, and then cancels. A blank reason is rejected. The field stays hidden on a draft and on a submitted appointment. After cancel, Cancellation Reason is shown read only, and status is Cancelled. No-show stays a separate status. No new DocType. No new field. `hooks.py` is not edited.

## ADR-129 — ShopFloor Schedule Repair Order unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-128 is the Service Appointment cancel reason on develop. ADR-127 is the Service Appointment amend. ADR-126 is the ShopFloor Schedule Job Card unit. ADR-113 is the Job Card Repair Order unit. ADR-125 is the Repair Order estimate unit. This record is ADR-129.

A ShopFloor Schedule that names a Repair Order checks that Repair Order's Vehicle Unit before the schedule is saved and again before submit. A Repair Order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the schedule cannot be used on a ShopFloor Schedule for that Vehicle Unit. A schedule with no Repair Order is left as it is. A blank unit is not filled from the Repair Order or from the schedule. The check does not write a unit, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-130 — ShopFloor Schedule Job Card Repair Order

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-129 is the ShopFloor Schedule Repair Order unit on develop. ADR-126 is the ShopFloor Schedule Job Card unit. ADR-113 is the Job Card Repair Order unit. This record is ADR-130.

A ShopFloor Schedule that names a Job Card and a Repair Order checks that Job Card's Repair Order before the schedule is saved and again before submit. A Job Card whose stored Repair Order differs from the Repair Order already stored on the schedule cannot be used on a ShopFloor Schedule for that Repair Order. A schedule with no Job Card is left as it is. A schedule with no Repair Order is left as it is. A blank Repair Order is not filled from the Job Card or from the schedule. The check does not write a Job Card, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-131 — Gate Pass Job Card unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-130 is the ShopFloor Schedule Job Card Repair Order on develop. ADR-126 is the ShopFloor Schedule Job Card unit. ADR-113 is the Job Card Repair Order unit. This record is ADR-131.

A Gate Pass that names a Job Card checks that Job Card's Vehicle Unit before the Gate Pass is saved and again before submit. A Job Card whose stored Vehicle Unit differs from the Vehicle Unit already stored on the Gate Pass cannot be used on a Gate Pass for that Vehicle Unit. A Gate Pass with no Job Card is left as it is. A blank unit is not filled from the Job Card or from the Gate Pass. The check does not write a unit, a Job Card, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-132 — Gate Pass Repair Order unit

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-131 is the Gate Pass Job Card unit on develop. ADR-130 is the ShopFloor Schedule Job Card Repair Order. ADR-129 is the ShopFloor Schedule Repair Order unit. ADR-113 is the Job Card Repair Order unit. This record is ADR-132.

A Gate Pass that names a Repair Order checks that Repair Order's Vehicle Unit before the Gate Pass is saved and again before submit. A Repair Order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the Gate Pass cannot be used on a Gate Pass for that Vehicle Unit. A Gate Pass with no Repair Order is left as it is. A blank unit is not filled from the Repair Order or from the Gate Pass. The check does not write a unit, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-133 — Gate Pass Job Card Repair Order

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-131 is the Gate Pass Job Card unit on develop. ADR-130 is the ShopFloor Schedule Job Card Repair Order. ADR-132 is the Gate Pass Repair Order unit on open pull request 329. This record is ADR-133.

A Gate Pass that names a Job Card and a Repair Order checks that Job Card's Repair Order before the Gate Pass is saved and again before submit. A Job Card whose stored Repair Order differs from the Repair Order already stored on the Gate Pass cannot be used on a Gate Pass for that Repair Order. A Gate Pass with no Job Card is left as it is. A Gate Pass with no Repair Order is left as it is. A blank Repair Order is not filled from the Job Card or from the Gate Pass. The check does not write a Job Card, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-134 — Spareparts Request Job Card Repair Order

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-133 is the Gate Pass Job Card Repair Order on develop. ADR-132 is the Gate Pass Repair Order unit. ADR-131 is the Gate Pass Job Card unit. This record is ADR-134.

A Spareparts Request that names a Job Card and a Repair Order checks that Job Card's Repair Order before the request is saved and again before submit. A Job Card whose stored Repair Order differs from the Repair Order already stored on the request cannot be used on a Spareparts Request for that Repair Order. A request with no Job Card is left as it is. A request with no Repair Order is left as it is. A blank Repair Order is not filled from the Job Card or from the request. The check does not write a Job Card, a Repair Order, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-135 — Repair Estimate Repair Order company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-133 is the Gate Pass Job Card Repair Order. ADR-124 is the Repair Order estimate company. This record is ADR-135.

A Repair Estimate that names a Repair Order checks that order's company before the estimate is saved and again before submit. A Repair Order whose stored company differs from the company already stored on the estimate cannot be used on a Repair Estimate for that company. An estimate with no Repair Order is left as it is. A blank company is not filled from the Repair Order or from the estimate. The check does not write a company, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-138 — Job Card Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-133 is the Gate Pass Job Card Repair Order on develop. ADR-112 is the Job Card Repair Order company. ADR-113 is the Job Card Repair Order unit. ADR-134 is the Spareparts Request Job Card Repair Order on open pull request 331. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. This record is ADR-138.

A Job Card that names a Vehicle Unit checks that unit's stored company before the Job Card is saved and again before submit marks the Job Card completed. A Vehicle Unit whose stored company differs from the company already stored on the Job Card cannot be used on a Job Card for that company. A Job Card with no Vehicle Unit is left as it is. A blank company is not filled from the Vehicle Unit or from the Job Card. The check does not write a company, a Vehicle Unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-139 — Warranty Claim Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-133 is the Gate Pass Job Card Repair Order. ADR-031 is the Warranty Claim. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. ADR-138 is the Job Card Vehicle Unit company on open pull request 335. This record is ADR-139.

A Warranty Claim that names a Vehicle Unit checks that unit's stored company before the claim is saved and again before submit. A Vehicle Unit whose stored company differs from the company already stored on the Warranty Claim cannot be used on a Warranty Claim for that company. A Warranty Claim with no Vehicle Unit is left as it is. A blank company is not filled from the Vehicle Unit or from the Warranty Claim. The check does not write a company, a Vehicle Unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-142 — Repair Estimate Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-135 through ADR-141 stay on open pull requests 332 through 338. This record is ADR-142.

A Repair Estimate that names a Vehicle Unit checks that unit's stored company before the estimate is saved and again before submit. A Vehicle Unit whose stored company differs from the company already stored on the estimate cannot be used on a Repair Estimate for that company. An estimate with no Vehicle Unit is left as it is. A blank company is not filled from the Vehicle Unit or from the estimate. The check does not write a company, a Vehicle Unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-147 — Spareparts Request Repair Order company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-146 is the Spareparts Request Job Card company on open pull request 344. ADR-075 stores the Repair Order company on the request when that company is blank. This record is ADR-147.

A Spareparts Request that names a Repair Order checks that Repair Order's company before the request is saved and again before submit. A Repair Order whose stored company differs from the company already stored on the request cannot be used on a Spareparts Request for that company. The check runs before the request copies a company from the Repair Order. A request with no Repair Order is left as it is. A blank company is not filled from the Repair Order or from the request. The check does not write a Repair Order, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-150 — Service Appointment Repair Order unit

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-139 is the Warranty Claim Vehicle Unit company on develop. ADR-122 is the Repair Order appointment unit. ADR-149 is the Repair Estimate Repair Order unit on open pull request 350. ADR-136 is the Service Appointment Repair Order company on open pull request 333. This record is ADR-150.

A Service Appointment that names a Repair Order checks that Repair Order's Vehicle Unit before the appointment is saved and again before submit. A Repair Order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the appointment cannot be used on a Service Appointment for that Vehicle Unit. An appointment with no Repair Order is left as it is. A blank unit is not filled from the Repair Order or from the appointment. The check does not write a unit, a Repair Order, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-149 — Repair Estimate Repair Order unit

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-125 is the Repair Order estimate unit. ADR-120 is the Repair Estimate appointment unit. ADR-148 is the Warranty Claim Repair Order company on open pull request 349. This record is ADR-149.

A Repair Estimate that names a Repair Order checks that Repair Order's Vehicle Unit before the estimate is saved and again before submit. A Repair Order whose stored Vehicle Unit differs from the Vehicle Unit already stored on the estimate cannot be used on a Repair Estimate for that Vehicle Unit. An estimate with no Repair Order is left as it is. A blank unit is not filled from the Repair Order or from the estimate. The check does not write a unit, a Repair Order, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-152 — Service Appointment Repair Estimate unit

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-149 is the Repair Estimate Repair Order unit on develop. ADR-147 is the Spareparts Request Repair Order company on develop. ADR-142 is the Repair Estimate Vehicle Unit company on develop. ADR-150 is the Service Appointment Repair Order unit on develop. ADR-138 is the Job Card Vehicle Unit company on develop. ADR-135 is the Repair Estimate Repair Order company on develop. ADR-120 is the Repair Estimate appointment unit. ADR-151 is the Vehicle Sales Quote leftover history on open pull request 352. ADR-136 is the Service Appointment Repair Order company on open pull request 333. This record is ADR-152.

A Service Appointment that names a Repair Estimate checks that Repair Estimate's Vehicle Unit before the appointment is saved and again before submit. A Repair Estimate whose stored Vehicle Unit differs from the Vehicle Unit already stored on the appointment cannot be used on a Service Appointment for that Vehicle Unit. An appointment with no Repair Estimate is left as it is. A blank unit is not filled from the Repair Estimate or from the appointment. The check does not write a unit, a Repair Estimate, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-153 — Service Appointment Repair Estimate company

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-142 is the Repair Estimate Vehicle Unit company on develop. ADR-147 is the Spareparts Request Repair Order company on develop. ADR-149 is the Repair Estimate Repair Order unit on develop. ADR-150 is the Service Appointment Repair Order unit on develop. ADR-152 is the Service Appointment Repair Estimate unit on develop. ADR-119 is the Repair Estimate appointment company. ADR-151 is taken by open pull request 352. ADR-136 is the Service Appointment Repair Order company on open pull request 333. This record is ADR-153.

A Service Appointment that names a Repair Estimate checks that estimate's company before the appointment is saved and again before submit. A Repair Estimate whose stored company differs from the company already stored on the appointment cannot be used on a Service Appointment for that company. An appointment with no Repair Estimate is left as it is. A blank company is not filled from the Repair Estimate or from the appointment. The check does not write a company, a Repair Estimate, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-136 — Service Appointment Repair Order company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-150 is the Service Appointment Repair Order unit on develop. ADR-135 is the Repair Estimate Repair Order company. ADR-134 is the Spareparts Request Job Card Repair Order. ADR-123 is the Repair Order appointment company. This record is ADR-136.

A Service Appointment that names a Repair Order checks that Repair Order's company before the appointment is saved and again before submit. A Repair Order whose stored company differs from the company already stored on the appointment cannot be used on a Service Appointment for that company. An appointment with no Repair Order is left as it is. A blank company is not filled from the Repair Order or from the appointment. The check does not write a company, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-148 — Warranty Claim Repair Order company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-136 is the Service Appointment Repair Order company on develop. ADR-153 is the Service Appointment Repair Estimate company. ADR-152 is the Service Appointment Repair Estimate unit. ADR-149 is the Repair Estimate Repair Order unit. ADR-147 is the Spareparts Request Repair Order company. ADR-142 is the Repair Estimate Vehicle Unit company. ADR-138 is the Job Card Vehicle Unit company. ADR-135 is the Repair Estimate Repair Order company. ADR-150 is the Service Appointment Repair Order unit. ADR-139 is the Warranty Claim Vehicle Unit company. ADR-134 is the Spareparts Request Job Card Repair Order. ADR-031 is the Warranty Claim. This record is ADR-148.

A Warranty Claim that names a Repair Order checks that Repair Order's company before the claim is saved and again before submit. A Repair Order whose stored company differs from the company already stored on the Warranty Claim cannot be used on a Warranty Claim for that company. The check runs before the claim copies a company from the Repair Order. A Warranty Claim with no Repair Order is left as it is. A blank company is not filled from the Repair Order or from the Warranty Claim. The check does not write a Repair Order, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-145 — ShopFloor Schedule Job Card company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-130 is the ShopFloor Schedule Job Card Repair Order. ADR-112 is the Job Card Repair Order company. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. ADR-138 is the Job Card Vehicle Unit company on open pull request 335. ADR-139 is the Warranty Claim Vehicle Unit company on develop. ADR-140 is the ShopFloor Schedule Vehicle Unit company on open pull request 337. ADR-141 is the Service Appointment Vehicle Unit company on open pull request 338. ADR-142 is the Repair Estimate Vehicle Unit company on open pull request 339. ADR-143 is the Gate Pass Vehicle Unit company on open pull request 341. ADR-144 is the Gate Pass Job Card company on open pull request 342. ShopFloor Schedule has no company field. This record is ADR-145.

A ShopFloor Schedule that names a Job Card and a Repair Order checks that Job Card's stored company against that Repair Order's stored company before the schedule is saved and again before submit. A Job Card whose stored company differs from the Repair Order's stored company cannot be used on a ShopFloor Schedule for that company. A schedule with no Job Card is left as it is. A schedule with no Repair Order is left as it is. A blank company is not filled from the Job Card, the Repair Order, or the schedule. The check does not write a company, a Job Card, a Repair Order, or an amount. ShopFloor Schedule has no company field, so the companies this check reads are the companies already stored on the Job Card and the Repair Order.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-144 — Gate Pass Job Card company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-133 is the Gate Pass Job Card Repair Order. ADR-112 is the Job Card Repair Order company. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. ADR-138 is the Job Card Vehicle Unit company on open pull request 335. ADR-139 is the Warranty Claim Vehicle Unit company on open pull request 336. ADR-140 is the ShopFloor Schedule Vehicle Unit company on open pull request 337. ADR-141 is the Service Appointment Vehicle Unit company on open pull request 338. ADR-142 is the Repair Estimate Vehicle Unit company on open pull request 339. ADR-143 is the Gate Pass Vehicle Unit company on open pull request 341. Gate Pass has no company field. This record is ADR-144.

A Gate Pass that names a Job Card and a Repair Order checks that Job Card's stored company against that Repair Order's stored company before the Gate Pass is saved and again before submit. A Job Card whose stored company differs from the Repair Order's stored company cannot be used on a Gate Pass for that company. A Gate Pass with no Job Card is left as it is. A Gate Pass with no Repair Order is left as it is. A blank company is not filled from the Job Card, the Repair Order, or the Gate Pass. The check does not write a company, a Job Card, a Repair Order, or an amount. Gate Pass has no company field, so the companies this check reads are the companies already stored on the Job Card and the Repair Order.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-140 — ShopFloor Schedule Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-129 is the ShopFloor Schedule Repair Order unit. ADR-126 is the ShopFloor Schedule Job Card unit. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. ADR-138 is the Job Card Vehicle Unit company on open pull request 335. ADR-139 is the Warranty Claim Vehicle Unit company on open pull request 336. This record is ADR-140.

A ShopFloor Schedule that names a Vehicle Unit and a Repair Order checks that unit's stored company against that Repair Order's stored company before the schedule is saved and again before submit. A Vehicle Unit whose stored company differs from the Repair Order's stored company cannot be used on a ShopFloor Schedule for that company. A schedule with no Vehicle Unit is left as it is. A schedule with no Repair Order is left as it is. A blank company is not filled from the Vehicle Unit, the Repair Order, or the schedule. The check does not write a company, a Vehicle Unit, a Repair Order, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-137 — Repair Order Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-140 is the ShopFloor Schedule Vehicle Unit company on develop. ADR-144 is the Gate Pass Job Card company. ADR-125 is the Repair Order estimate unit. ADR-105 is the Sales Invoice unit company. This record is ADR-137.

A Repair Order that names a Vehicle Unit checks that unit's company before the Repair Order is saved and again before submit. A Vehicle Unit whose stored company differs from the company already stored on the Repair Order cannot be used on a Repair Order for that company. A Repair Order with no Vehicle Unit is left as it is. A blank company is not filled from the Vehicle Unit or from the Repair Order. The check does not write a company, a Vehicle Unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-143 — Gate Pass Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-132 is the Gate Pass Repair Order unit. ADR-131 is the Gate Pass Job Card unit. ADR-135 is the Repair Estimate Repair Order company on open pull request 332. ADR-136 is the Service Appointment Repair Order company on open pull request 333. ADR-137 is the Repair Order Vehicle Unit company on open pull request 334. ADR-138 is the Job Card Vehicle Unit company on open pull request 335. ADR-139 is the Warranty Claim Vehicle Unit company on open pull request 336. ADR-140 is the ShopFloor Schedule Vehicle Unit company on open pull request 337. ADR-141 is the Service Appointment Vehicle Unit company on open pull request 338. ADR-142 is the Repair Estimate Vehicle Unit company on open pull request 339. Gate Pass has no company field. This record is ADR-143.

A Gate Pass that names a Vehicle Unit and a Repair Order checks that unit's stored company against that Repair Order's stored company before the Gate Pass is saved and again before submit. A Vehicle Unit whose stored company differs from the Repair Order's stored company cannot be used on a Gate Pass for that company. A Gate Pass with no Vehicle Unit is left as it is. A Gate Pass with no Repair Order is left as it is. A blank company is not filled from the Vehicle Unit, the Repair Order, or the Gate Pass. The check does not write a company, a Vehicle Unit, a Repair Order, or an amount. Gate Pass has no company field, so the company already stored on the Repair Order is the company this check reads.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-146 — Spareparts Request Job Card company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-134 is the Spareparts Request Job Card Repair Order on develop. ADR-145 is the ShopFloor Schedule Job Card company on open pull request 343. ADR-075 stores the Job Card company on the request when that company is blank. This record is ADR-146.

A Spareparts Request that names a Job Card checks that Job Card's company before the request is saved and again before submit. A Job Card whose stored company differs from the company already stored on the request cannot be used on a Spareparts Request for that company. The check runs before the request copies a company from the Job Card. A request with no Job Card is left as it is. A blank company is not filled from the Job Card or from the request. The check does not write a Job Card, a company, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-141 — Service Appointment Vehicle Unit company

Date: 22 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-146 is the Spareparts Request Job Card company on develop. ADR-143 is the Gate Pass Vehicle Unit company. ADR-137 is the Repair Order Vehicle Unit company. ADR-140 is the ShopFloor Schedule Vehicle Unit company. ADR-144 is the Gate Pass Job Card company. ADR-145 is the ShopFloor Schedule Job Card company. ADR-148 is the Warranty Claim Repair Order company. ADR-136 is the Service Appointment Repair Order company. ADR-153 is the Service Appointment Repair Estimate company. ADR-152 is the Service Appointment Repair Estimate unit. ADR-149 is the Repair Estimate Repair Order unit. ADR-150 is the Service Appointment Repair Order unit. ADR-147 is the Spareparts Request Repair Order company. ADR-142 is the Repair Estimate Vehicle Unit company. ADR-138 is the Job Card Vehicle Unit company. ADR-135 is the Repair Estimate Repair Order company. ADR-139 is the Warranty Claim Vehicle Unit company. This record is ADR-141.

A Service Appointment that names a Vehicle Unit checks that unit's stored company before the appointment is saved and again before submit. A Vehicle Unit whose stored company differs from the company already stored on the appointment cannot be used on a Service Appointment for that company. An appointment with no Vehicle Unit is left as it is. A blank company is not filled from the Vehicle Unit or from the appointment. The check does not write a company, a Vehicle Unit, or an amount.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-154 — Trade In customer

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-032 left Supplier versus Customer open. ADR-035 did not choose that party. ADR-045 kept Supplier and Customer off Trade In. Jeff chose Customer as the party: the person selling the used vehicle. ADR-153 is the Service Appointment Repair Estimate company on develop. ADR-141 is the Service Appointment Vehicle Unit company on develop. ADR-151 is taken by open pull request 352. This record is ADR-154.

Trade In (`autods/vehicle_sales/doctype/trade_in`), placed after `acquired_vehicle_unit`:

| Field | Choice |
|---|---|
| `customer` | Link to Customer. Optional. Label Customer. No `allow_on_submit`. Blank stays blank. When set, the Customer must exist. The customer is the person selling the used vehicle. It is not copied from the Vehicle Sales Order. It is not copied onto the acquired Vehicle Unit. |

No Supplier. No Currency amount. No journal, Sales Invoice line, Payment Entry, GL Entry, or Vehicle Cost Ledger row. The allowance stays on the optional Sales Invoice. Status stays Draft, then Submitted. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-155 — Registration and financing cover

Date: 23 December 2026 (Asia/Manila). The same row is in `docs/autods/DECISION_LOG.md`. ADR-044 left a conduction sticker, a chattel mortgage, and compulsory cover out. ADR-045 closed paper release, the financing link, and the delivery link, and kept Customer off Registration. ADR-043 left a chattel mortgage and an ERPNext loan tool out. ADR-036 keeps down payment and proceeds on the one Sales Invoice. ADR-151 is taken by open pull request 352. ADR-154 is taken by open pull request 355. This record is ADR-155.

Registration (`autods/vehicle_sales/doctype/registration`) gains three optional fields, placed after `paper_release_date`:

| Field | Choice |
|---|---|
| `temporary_authority` | Data. Label Temporary Authority. Optional. Blank stays blank. Text. No fee. |
| `security_interest` | Link to Financing. Label Security Interest. Optional. When set, that Financing row must exist, its `vehicle_sales_order` must exist, and that order's `vehicle_unit` must equal Registration `vehicle_unit`. A blank unit on the order fails. Blank stays blank. |
| `compulsory_cover` | Link to Insurance Company. Label Compulsory Cover. Optional. When set, that insurer must exist. Blank stays blank. No premium. |

LTO, OR, and CR are not labels, links, or statuses. No Customer field. No fee amount. The optional Sales Invoice remains the only money link. The existing `financing` link stays.

Financing (`autods/vehicle_sales/doctype/financing`) gains one optional field, placed after `policy`:

| Field | Choice |
|---|---|
| `security_interest` | Data. Label Security Interest. Optional. Blank stays blank. Text. No amount. |

No second Sales Invoice. No ERPNext loan tool. Down payment and proceeds stay on the one Sales Invoice. Status stays Draft, then Submitted. No new module, desktop icon, or Module Workspace. `hooks.py` is not edited. No column is dropped. These controllers do not insert a Sales Invoice, Journal Entry, Payment Entry, GL Entry, or Vehicle Cost Ledger row.

## ADR-159 — Warranty coverage and reimbursement

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-031 is the Warranty Claim. ADR-086 is the warranty claim and invoice links. ADR-114 stores the Principal Coverage Rule. ADR-153 is the Service Appointment Repair Estimate company on develop. ADR-155 is the Registration and financing cover on develop after pull request 356. ADR-151 is taken by open pull request 352. ADR-154 is taken by open pull request 355. ADR-156 is taken by open pull request 357. ADR-157 is taken by open pull request 358. ADR-158 is taken by open pull request 360. This record is ADR-159.

On submit, a Warranty Claim is checked against the matching Principal Coverage Rule: coverage months and distance. The matching rule is the submitted rule for the Vehicle Unit make, preferring a rule that also names the unit model. When the Repair Order already stores coverage text, that text selects the rule. A claim outside that coverage is rejected. A blank coverage value stays blank and is not filled from the rule. A blank months, distance, failure date, delivery date, or odometer is not filled. The check does not guess a company.

A reimbursement Payment Entry is matched to the warranty Sales Invoice already linked on the claim. A Payment Entry that does not match that invoice is rejected. The claim stores no Currency amount. Money stays on the Sales Invoice and the Payment Entry. No reimbursement ledger.

No new DocType. No new field on Warranty Claim. No second ledger. `hooks.py` adds the Payment Entry lifecycle hook this match requires. Frappe and ERPNext core are not changed.

## ADR-156 — Principal app dealer connection

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-141 is the Service Appointment Vehicle Unit company on develop. ADR-118 is the principal webhook. ADR-117 is the principal app API. ADR-114 is the Principal Management connection. ADR-151 is the Vehicle Sales Quote leftover history on open pull request 352. ADR-154 is the Trade In customer on open pull request 355. ADR-155 is the registration and financing cover on develop. ADR-159 is the warranty coverage and reimbursement on develop. This record is ADR-156.

The dealer connection aligns with the documents the AutoDS Principal app has now: Make, Network Warranty Claim, Retail Delivery Report, Principal Target Issue, Recall and Bulletin, ping, receive_export, and Dealer Connection. Connect still requires the principal ping. Claim and delivery export still post `receive_export`, and the principal still writes a decision or a target quantity through `receive`. Catalog pull reads Principal Make `code` and `description` into a Principal Catalog Row of kind Make. Principal Order sync stops with `The Principal app has no order document.` Coverage pull stops with `The Principal app has no Principal Coverage Rule document.` Model, variant, and Item catalog pulls stop because the Principal app has no Vehicle Model, Vehicle Variant, or Item catalog document. Advisory pull stops and does not map Recall and Bulletin onto Principal Advisory. Target pull stops and does not map Principal Target Issue onto Principal Target. This change does not add Principal Order, coverage, model, variant, or Item documents on the Principal app.

Warranty Claim stays in Service. Principal Target stays in Vehicle Sales. Vehicle Make stays the dealer master. Money stays on ERPNext documents. No second ledger. No dock button. `hooks.py` is not edited.

## ADR-160 — Lead replaces Vehicle Lead

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-135 is the Repair Estimate Repair Order company on develop. ADR-156 is the Principal app dealer connection on develop. ADR-159 is the Warranty coverage and reimbursement on develop. ADR-151 is taken by open pull request 352. ADR-157 is taken by open pull request 358. ADR-158 is taken by open pull request 360. This record is ADR-160. Issue 114 asks to remove Vehicle Lead.

An inquiry stays on ERPNext Lead. AutoDS does not add a Vehicle Lead DocType. Vehicle Sales lists Lead before Vehicle Sales Quote. The Lead form still opens Vehicle Sales Quote through `make_from_lead`.

A site that still has a Vehicle Lead DocType copies each named row onto Lead. A linked Lead, a matching email, or a matching mobile number reuses that Lead. A linked CRM Lead fills a blank name, phone, or email before the copy. Desk links that open Vehicle Lead are removed. The Vehicle Lead DocType is deleted only when it is custom or its module belongs to AutoDS. Another app's Vehicle Lead stays until that app removes it. A row with no name stops the delete.

No new AutoDS DocType. No amount. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-161 — Workshop parts demand uses Material Request

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-160 is Lead replaces Vehicle Lead on develop. ADR-135 is the Repair Estimate Repair Order company. ADR-075 is the Spareparts Request company. ADR-134 is the Spareparts Request Job Card Repair Order. ADR-146 is the Spareparts Request Job Card company. ADR-147 is the Spareparts Request Repair Order company. ADR-151 is taken by open pull request 352. ADR-157 is taken by open pull request 358. ADR-158 is taken by open pull request 360. Issue 110 asked to delete Spareparts Request because Material Request already asks stock for the parts. This record is ADR-161. The user approved that removal.

Workshop parts demand is a Material Request. Job Card `create_material_request` stays the workshop path. Spareparts Request and Spareparts Request Item are removed. Job Card Spareparts Request stays: those rows are the Job Card parts list that Material Request and Stock Entry update. Service navigation points at Material Request in place of Spareparts Request. Repair Order and Job Card no longer link Spareparts Request.

Migrate copies an open Spareparts Request that still has items onto a draft Material Request of type Material Issue, unless that request is Cancelled or Rejected, a Material Request already names that Spareparts Request, or a Material Request already names the same Job Card. The copy does not submit the Material Request and does not issue stock. Then the Spareparts Request DocTypes are deleted. ADR-075, ADR-134, ADR-146, and ADR-147 stay as the earlier Spareparts Request rules.

No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-157 — Trade In journal entry

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-032 left the allowance amount on the Sales Invoice until a later decision added the line or a journal. ADR-035 kept that amount off Trade In. ADR-154 kept Customer on Trade In and left the allowance off the trade-in. Jeff chose a Journal Entry for the allowance. The desk types the Journal Entry. ADR-154 is the Trade In customer on develop. ADR-151 is taken by open pull request 352. ADR-155 is the registration and financing cover on develop. ADR-156 is the Principal app dealer connection on develop. ADR-159 is the warranty coverage and reimbursement on develop. ADR-160 is the Lead replacement on develop. ADR-161 is the workshop parts demand on develop. This record is ADR-157.

Trade In (`autods/vehicle_sales/doctype/trade_in`), placed after `sales_invoice`:

| Field | Choice |
|---|---|
| `journal_entry` | Link to Journal Entry. Optional. Label Journal Entry. No `allow_on_submit`. Blank stays blank. When set, the Journal Entry must exist and must not be cancelled. The desk types that Journal Entry. Trade In does not write it. |

No allowance amount. No Currency field. The optional Sales Invoice link stays. The Customer link from ADR-154 stays. Status stays Draft, then Submitted. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-158 — Filtered Principal desk links

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-114 is the Principal Management connection. ADR-141 is the Service Appointment Vehicle Unit company. ADR-154 is the Trade In customer on develop. ADR-155 is the Registration and financing cover on develop. ADR-156 is the Principal app dealer connection on develop. ADR-159 is the Warranty coverage and reimbursement on develop. ADR-160 is the Lead replacement on develop. ADR-161 is the Spareparts Request removal on develop. ADR-157 is the Trade In journal entry on develop. ADR-151 is taken by open pull request 352. This record is ADR-158.

Spareparts workspace, sidebar, and workspace sidebar open Principal Order filtered to `order_kind` Parts, and Principal Catalog Row filtered to kind Item. Vehicle Sales workspace and sidebar open Principal Catalog Row filtered to kind in Make, Model, and Variant. The DocType names stay Principal Order and Principal Catalog Row. Principal Management keeps the unfiltered lists. Sidebar and workspace sidebar rows store the Frappe filters. Workspace card links have no filter field, so the list scripts apply the same filter when that desk opens the list. No dock button. Money documents stay unchanged. No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-162 — One Repair Order per Service Appointment

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-158 is the Filtered Principal desk links on develop. ADR-161 is the Spareparts Request removal on develop. ADR-135 is the Repair Estimate Repair Order company on develop. This record is ADR-162. It closes GitHub issue 118.

A Service Appointment keeps one Repair Order. Creating a Repair Order from a Repair Estimate writes that Repair Order onto the appointment when the appointment link is still blank. A second Repair Order from the same appointment is refused when the appointment already stores one, when the linked estimate already stores one, or when a Repair Order that is not cancelled already names the appointment. The desk hides Create Repair Order in those cases and offers Open Repair Order. The appointment Repair Order field is read only. A walk-in Repair Order with no appointment stays allowed. Existing duplicate orders are not rewritten. A blank appointment link is filled only when the estimate creates the order, or when the appointment later finds the order that already exists and then refuses a second create.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-151 — Vehicle Sales Quote leftover history

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-162 is One Repair Order per Service Appointment on develop. ADR-149 is the Repair Estimate Repair Order unit on develop. This record is ADR-151.

A new Vehicle Sales Quote was opening with submit and cancel lines from an earlier quote that had used the same number. Frappe reuses the last number after delete, and timeline cleanup after delete runs later. A cancelled Vehicle Sales Quote now stays. A draft may still be deleted. Draft delete clears Version, Comment, View Log, Document Follow, and Notification Log for that quote name in the same delete, then keeps the series number so the next quote does not reuse it. A migrate patch removes leftover timeline rows whose Vehicle Sales Quote name is gone. Live quote history stays. The Activity list stays the Frappe timeline. `track_changes` stays on. Naming series stays `VSQ-.YYYY.-`.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-163 — Vehicle Sales Quote sold unit

Date: 23 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-151 is the Vehicle Sales Quote leftover history on develop. This record is ADR-163. It closes GitHub issue 121.

A Vehicle Sales Quote that names a Vehicle Unit checks that unit's status before the quote is saved and again before the quote is submitted. A Sold unit is already sold and cannot be quoted. The desk list hides Sold units. Available, Reserved, and In Service stay quotable. A blank status is not treated as Sold. A quote with no Vehicle Unit is left as it is. Delivery still marks the unit Sold. There is no separate Delivered status. The check leaves the unit status unchanged. It does not write a company, an ownership, a status, or a cost. ADR-098 still rejects a customer-owned unit and a Dealership unit of another company.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-164 — Repair Estimate status is read only

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-163 is the Vehicle Sales Quote sold unit on develop. This record is ADR-164. It closes GitHub issue 193. ADR-015 still decides who may set Approved: Administrator, Service Manager, or System Manager. ADR-095 still decides that a submitted estimate changes status only from Submitted to Approved, and only through `approve`.

Status is read only. The Select stays Draft, Submitted, Approved, Rejected, and Converted to RO. The desk does not type Status. A new estimate starts as Draft. Submit stores Submitted. Approve stores Approved. Creating a Repair Order stores Converted to RO. A save that changes Status is rejected, including Rejected typed onto a draft. An unchanged Status still saves, including a stored Rejected draft. `status` stays the only Repair Estimate field with `allow_on_submit`, so Approve can still save that one transition.

ADR-015 had left Status editable because Rejected was still a Select value. This record makes the field read only. Rejected stays on the list for stored estimates and list filters. This change does not add a Reject action.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-165 — Inspected By stores Employee

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-164 is Repair Estimate status is read only on develop. This record is ADR-165. It closes GitHub issue 207.

Inspected By on Service Inspection, Repair Estimate Service Inspection, and Repair Order Service Inspection stays a Link to Employee. A blank Service Inspection uses the current user's Employee. A login user is mapped to that Employee. A login with no Employee is not stored. Repair Estimate and Repair Order map Inspected By before the Employee link check, and they also map the linked Service Inspection so fetch_from does not copy a login back onto the row. A migrate patch rewrites stored login values. The field is not changed back to User.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-166 — Repair Order budget column

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-165 is Inspected By stores Employee on develop. This record is ADR-166. It closes GitHub issue 125.

A Purchase Order submit runs the ERPNext budget check. That check selects every accounting dimension column, including `repair_order`. The Repair Order dimension can already exist while Budget has no `repair_order` column. Submit then fails with Unknown column 'repair_order', and the order stays Draft. A regular parts order does not need a Repair Order value. The column still has to exist.

Migrate creates the Repair Order dimension when it is missing, then re-runs the ERPNext dimension installer for that dimension. The installer adds a missing Budget field. When the field is already on the DocType and the database column is missing, migrate adds the column. Install and every later migrate recheck both Vehicle Unit and Repair Order the same way. This change does not skip the budget check. It does not remove the Repair Order dimension. It does not write a Repair Order onto a parts Purchase Order. It does not post money.

No new DocType. No second ledger. `hooks.py` adds the install and migrate recheck. Frappe and ERPNext core are not changed.

## ADR-167 — Repair Estimate concern copy

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-166 is the Repair Order budget column on develop. This record is ADR-167. It closes GitHub issue 228.

Create → Repair Order on a submitted Repair Estimate copies the valid Concern rows and Diagnostic rows onto the new Repair Order. The converter reloads the stored estimate first, so the copy uses the saved tables. A blank concern row is skipped. A blank diagnostic row is skipped. Description stays as stored. When Description is blank and Concern Code is set, the copy fills Description from Repair Concern. After insert, a Repair Order that still has no valid concern rows receives those estimate rows. A new Repair Order that names a Repair Estimate and has no valid concern rows copies them the same way. Customer Concern, Concern Category, Concern Code, and Notes come from the estimate. Concern Category and Repair Concern stay the Service masters the advisor picks from. The Service Appointment still does not store concerns. Load Service Template still does not fill concerns.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-168 — Repair Estimate inspection link

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-167 is the Repair Estimate concern copy on develop. This record is ADR-168. It closes GitHub issue 235.

Create → Repair Order on a submitted Repair Estimate still copies the Service Inspection rows onto the new Repair Order. After insert, conversion also sets Repair Order on that Service Inspection when the inspection is blank or already names this order. A Service Inspection already named on a different Repair Order stays. The Repair Order Inspection tab can then show the copied row, and the Service Inspection picker, which lists inspections for this Repair Order, can find the same inspection. A migrate links inspections already named on a Repair Order inspection row or on the converted estimate. A draft Repair Order that names the estimate also receives any estimate inspection rows it does not already have. A submitted Repair Order is not rewritten. An inspection named on two Repair Orders is left blank.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-169 — Principal identity, claim export diagnostics

Date: 28 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-168 is the Repair Estimate inspection link on develop. This record is ADR-169.

Principal Settings adds Principal Integration Enabled. Site Identifier and Dealer Code are required when that field is checked, a Principal Connection exists, or Auto Sync is on. A site that does not participate may leave identity blank. Auto Sync stays the outbound push flag. Pull export works while Auto Sync is off. Connect and inbound receive use the same identity check. Migrate turns the new field on when a connection, both identity fields, or Auto Sync is already stored.

Warranty Claim export still requires Failure Date, because the principal importer rejects a blank Failure Date. Repair Order still allows a blank Failure Date. Export no longer hides that skip. System Manager Export Diagnostics reports document type, local name, eligibility, company, vehicle make, skip category, skip reason, and counts. Diagnostics omit customer contact, credentials, cost, and ledger data, and they do not write a Principal Sync Log row on each hourly export.

Claim make comes from the linked Vehicle Unit. A blank make may fall back to the same unit on the Repair Order or to the Vehicle Delivery Note named on that unit. Conflicting vehicle identity is rejected. Export does not invent a make and does not rewrite submitted documents.

`get_export` keeps the existing payload fields. Warranty Claim stays in Service. No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-170 — Job Card Repair Order required

Date: 29 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-169 is Principal identity and claim export diagnostics on develop. This record is ADR-170. It closes GitHub issue 251.

A Job Card must name a Repair Order. The Repair Order field is required. Save and Submit reject a blank Repair Order with “Repair Order is required.” A named Repair Order that does not exist is rejected. The same check runs on validate and before submit. Job Cards created from a Repair Order already set that link. Existing submitted Job Cards are not rewritten. No migrate fills a blank Repair Order.

No new DocType. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-171 — One Repair Order per Repair Estimate

Date: 29 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-170 is the Job Card Repair Order required record on develop. ADR-162 is One Repair Order per Service Appointment. This record is ADR-171. It closes GitHub issue 253.

A Repair Estimate keeps one non-cancelled Repair Order. Saving a Repair Order that names a Repair Estimate is rejected when another Repair Order that is not cancelled already names that estimate. The message is “Repair Estimate {name} is already used on Repair Order {existing}.” The same check runs before submit. Saving the same Repair Order again stays allowed. A cancelled Repair Order does not block a new one. A Repair Order with no Repair Estimate stays allowed. Create Repair Order on the estimate still refuses a second conversion when the estimate already stores a Repair Order. The appointment still keeps one Repair Order. Existing duplicate orders are not rewritten. A later save of either duplicate is rejected while both remain not cancelled. No unique database constraint is added, so a replacement can be saved after cancel.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

## ADR-172 — Service Inspection template load persists

Date: 30 December 2026 (Asia/Manila). The same section is in `docs/autods/DECISION_LOG.md`.

ADR-171 is One Repair Order per Repair Estimate on develop. This record is ADR-172. It closes GitHub issue 277.

Load from Template on a saved draft Service Inspection copies the template rows onto the inspection and saves them. Each loaded row starts as Pending, and Overall Result is recalculated. The form calls the document method and then reloads the saved record, so the checklist remains after reload. An unsaved inspection must be saved first. A Completed or Rejected inspection cannot load a template. An inspection that already has items keeps those rows and their results. The method checks write permission. Existing inspections are not rewritten by a migrate.

No new DocType. No new field. No second ledger. `hooks.py` is not edited. Frappe and ERPNext core are not changed.

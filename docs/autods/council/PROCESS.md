# Process

Automotive industry and business process note for the AutoDS council. It records the sale and the workshop as the controllers implement them, and the five dealer operations those controllers do not run: test drive, registration (Philippine LTO, OR, and CR), trade-in, warranty claim, and finance-and-insurance application.

Date: 9 December 2026 (Asia/Manila). Tree: `origin/develop` at `3abda7f` (`Use ERPNext setup masters in server tests`).

A step **exists** when a controller changes a status, posts, or creates the next document. A Select option with no method is listed as a label. This note does not add a DocType, change a status list, or post money. Completion of a later feature is a quality-register row after a recorded test.

The Philippine dealership is the worked example. Company, branch, brand, tax rate, registration authority, identity document, finance product, and compulsory cover stay configuration. ERPNext remains the ledger for customers, suppliers, items, stock, and money.

The vehicle in every step below is Vehicle Sales **Vehicle Unit** (`autods/vehicle_sales/doctype/vehicle_unit`). The stub under `autods/autods/doctype/vehicle_unit` is not on these paths.

## New-vehicle sale

The path a controller will run is an allocated unit: one chassis, one customer, cash-shaped billing, then handover. Invoice and delivery are independent. The order is Completed only when both have finished.

```text
Purchase Order (vehicle item)
        |  flag_vehicle_po
        v
Vehicle Receiving          one chassis; submit -> unit Available, cost ledger Base
        |
        v
Vehicle Unit               Available
        |
Lead / Opportunity / Prospect / Customer
        |  make_from_*
        v
Vehicle Sales Quote        submit -> Open; requires Customer and Vehicle Unit
        |  make_sales_order
        v
Vehicle Sales Order        submit -> Reserved when the unit is Available
        |                     \
        |                      +-> make_sales_invoice -> Sales Invoice (update_stock = 0)
        v
Vehicle Delivery Note      submit -> Sold, cost ledger COGS, optional Journal Entry
```

Standard Quotation, Sales Order, Delivery Note, and Purchase Receipt reject a vehicle item while `block_vehicle_items_in_standard_flow` is on (`autods/vehicle_sales/validators.py`, hooked from `autods/hooks.py`).

### What each controller does

| Step | Controller | Desk result |
|---|---|---|
| Vehicle item | `validate_vehicle_item` | Item with `custom_vehicle_item` must not maintain stock and must not use batches. |
| Purchase Order | `flag_vehicle_po` | Sets `is_vehicle_po`. On a submitted order, `vehicle_receiving_status` is Pending, Partially Received, or Fully Received from the count of submitted Vehicle Receiving documents against vehicle lines. |
| Vehicle Receiving | `make_vehicle_receiving_from_purchase_order`; `VehicleReceiving.validate`, `before_submit`, `on_submit`, `on_cancel` | Maps the first vehicle line only. Total cost is base plus freight plus other landed cost, posted as one cost-ledger Base row. Submit sets status Received, creates the unit when `auto_create_vehicle_unit` is on (`code` = chassis number, Dealership ownership for the receiving company, customer cleared, status Available), and can post a Journal Entry (inventory debit, stock-received-but-not-billed credit) when `auto_post_je` is on. An existing customer-owned unit, or a Dealership unit of another company, is rejected. Cancel sets status Cancelled, cancels that journal and ledger row, and clears the receiving link. It does not write ownership or company, and it leaves unit status as it is. |
| Quote from CRM | `make_from_opportunity`, `make_from_lead`, `make_from_prospect`, `make_from_customer` | Opportunity copies the customer only when Opportunity From is Customer. Lead and Prospect leave the customer empty. |
| Vehicle Sales Quote | `VehicleSalesQuote.validate`, `on_submit`, `on_cancel` | Prices accessories, discount, and tax rows. Empty status becomes Draft. A passed `valid_till` becomes Expired unless status is Ordered, Cancelled, or Lost. Submit sets Open and moves the Opportunity to Quotation. Cancel sets Cancelled and moves the Opportunity to Open. |
| Vehicle Sales Order | `make_sales_order`; `VehicleSalesOrder.validate`, `on_submit`, `on_cancel`, `update_delivery_status`, `update_billing_status` | Built from a submitted quote. Submit sets the unit Reserved and writes the customer, only when the unit status is empty or Available. Cancel sets the order Cancelled. A Reserved unit becomes Available only when no other submitted order still names it. Sold and every other status stay as they are. The customer on the unit is left in place. |
| Sales Invoice | `make_sales_invoice`; `si_integration.set_vehicle_links`, `on_si_submit`, `on_si_cancel` | One line at the order net after discount, `update_stock` forced off, due date 30 days out. Submit writes the invoice onto the unit and, when linked, the delivery, then recomputes billing. A repair invoice that only carries `vehicle_unit` is not treated as a vehicle sale. |
| Vehicle Delivery Note | `make_vehicle_delivery_note`; `VehicleDeliveryNote.validate`, `before_submit`, `on_submit`, `on_cancel` | Submit stamps Delivered, `released_on`, and `released_by`, posts COGS on the cost ledger when current cost is above zero, optionally posts the COGS journal, sets the unit Sold, and marks the order Delivered or Not Delivered. |
| Billing and overall status | `billing_status_for_amounts`, `_compute_overall_status` | Not Billed, Partly Billed, or Fully Billed from submitted Sales Invoice totals against the order grand total. Overall status is To Deliver and Bill, To Bill, To Deliver, or Completed. Completed requires Delivered and Fully Billed. |

Order type Sales, Fleet, and Lease is the same price, reservation, and billing path. Discount is a typed amount, or a percent when the amount is empty. No controller applies a threshold or a second approver.

### Sale exceptions the desk will hit

- The quote cannot be saved without a Customer and a Vehicle Unit. A lead or prospect mapper clears the customer, so the salesperson creates the Customer before the quote is saved. A model that is not yet a unit cannot be quoted.
- `make_sales_order` does not set the quote to Ordered. Ordered and Lost are labels. Expiry leaves them alone. Nothing writes them.
- A draft order is rejected when the unit is Sold. It is accepted when the unit is Reserved. Submit reserves only an Available unit, so a second order can submit and leave the unit with the first reservation.
- Cancelling the delivery sets the unit back to Reserved when this delivery is the one stored on the unit, including after the order was cancelled.
- The delivery checklist, odometer, and Gate Pass No are fields on the delivery. Submit does not require them. Gate Pass No is text. It is not the workshop Gate Pass.
- Statuses present on the forms and absent from these methods: quote Ordered and Lost, order Closed, delivery Returned, unit In Service. Vehicle Units In Service filters on In Service. No sale or workshop controller sets that status.
- COGS is skipped with a warning when current cost is zero. The journal follows `auto_post_je` and can remain Draft when submit fails. Purchase Invoice is not created by receiving. A supplier invoice posted to the same inventory account is a second debit. That posting choice stays with finance.

## Workshop

The path a controller will run is a visit: book or walk in, estimate, repair order, entry at the gate, one job card per service line, parts issued from ERPNext stock, invoice per payer, exit after the cards are completed.

```text
Service Appointment
        submit: Scheduled -> Confirmed
        |
        +-> Repair Estimate     submit requires charges; Draft -> Submitted
        |         Approved / Rejected are typed
        |         create_repair_order copies charges
        |
        +-> Repair Order        also created with no appointment
                  submit requires an entry Gate Pass
                  |
                  +-> Job Card per selected service charge
                  |         Material Request submitted when permitted, else left Draft
                  |         submitted Stock Entry Material Issue -> part row Issued
                  |
                  +-> Sales Invoice per payer (Customer, Insurance, Warranty)
                  |
                  +-> Exit Gate Pass after job cards are Completed
```

ShopFloor Schedule and Service Inspection sit beside the job card. They do not advance the repair order.

### What each controller does

| Step | Controller | Desk result |
|---|---|---|
| Service Appointment | `ServiceAppointment.validate`, `on_submit`, `on_cancel`, `create_repair_estimate`, `create_repair_order` | Expected completion is required. End time must follow start time. The same unit cannot overlap another appointment. Submit moves Scheduled to Confirmed and leaves any other status unchanged. Cancel sets Cancelled. Estimate or order creation requires a submitted appointment in Confirmed or In Progress, with customer and unit, and refuses a second link. |
| Repair Estimate | `RepairEstimate.validate`, `before_submit`, `on_submit`, `fetch_template_items`, `create_repair_order` | Sums service, parts, and overhead, splits Customer, Insurance, and Warranty, and adds insurance participation, depreciation, and other customer fees to the customer collectible. Submit requires at least one charge and, when status is Draft, sets Submitted. Conversion is allowed from Submitted or Approved, copies charges and the related child rows, and sets the estimate to Converted to RO. |
| Repair Order | `RepairOrder.validate`, `before_submit`, `create_job_cards_from_plan`, `create_gate_pass`; `make_sales_invoice` | Same charge math as the estimate. Submit requires an entry Gate Pass and does not change status. One job card is created per selected service charge; an existing card for that line is skipped. `make_sales_invoice` requires a submitted order and builds a draft Sales Invoice for one bill type and one bill-to party, with `update_stock` off. Parts stock is the Material Issue, not this invoice. |
| Job Card | `JobCard.validate`, `before_submit`, `on_submit`, `on_cancel`, `complete_job_card`, `create_material_request`, `create_shopfloor_schedule` | Copies sparepart charges onto the card. Work is refused without an entry Gate Pass while the card is not Completed or Cancelled. One non-cancelled card per service line. Submit, and `complete_job_card`, set Completed. `create_material_request` inserts one Material Request of type Material Issue and submits it when the caller may submit Material Request. Otherwise the draft stays. |
| Parts issue | `autods/overrides/stock_entry.py` | A submitted Material Issue linked to the job card sets the matching sparepart row to Issued and stores the Stock Entry. Cancel clears that link. |
| Gate Pass | `GatePass.validate`; `gate_pass_utils` | Type Entry, Exit, or Both. Status Entry Only, Exit Only, Completed, or Cancelled. An Entry pass cannot be saved as an exit status. Exit and completed passes require every open job card on the repair order to be Completed. The document has no submit method. |
| ShopFloor Schedule | `ShopFloorSchedule.validate`, `on_submit`, `on_cancel` | Rejects a bay clash, a technician clash, and a bay over capacity when Service Settings say so. The job card creates it as Scheduled. Submit sets Completed when status is empty, Scheduled, or In Progress. |
| Service Inspection | `ServiceInspection.validate`, `on_submit`, `load_from_template` | Rolls item results up to Pass, Fail, or Pending. Submit sets Completed. |

Appointment status labels beyond the submit rule are In Progress, Completed, and No-show. A user sets those by editing the field.

Repair order status options are Draft, Submitted, Approved, Rejected, and Converted to RO, the estimate list. The appointment creates the order as Draft. Submit does not move it. Open Repair Orders keeps every repair order whose status is not Completed or Cancelled. Those two words are not options, so a submitted repair order remains on that report.

Insurance lines require `insurance_company`, a Customer. Warranty lines require `warranty`, a Customer with `custom_is_warranty`. `insurance_claim_no` is text copied from the estimate to the order. It is the insurer's reference on the repair, not a claim document.

The appointment creates the order from the estimate only when that estimate is Approved and not yet converted. If the estimate already has a Repair Order, or a Repair Order already names the appointment, the appointment refuses a second order. Otherwise it creates a blank order. Creating the order from the estimate writes that order onto the appointment. The estimate's own `create_repair_order` still accepts Submitted. A walk-in order does not need an appointment. The repair order controller does not require one.

## Five operations the controllers do not run

Each operation below is daily work in a Philippine dealership. The same work in another country keeps the decisions and changes the authority, the document names, and the product names in configuration. No controller named in the sections above performs these steps. No DocType for them is added here.

### Test drive

The salesperson books a unit out of the showroom or the demo pool, records who drove, leaves with a start odometer, and brings the unit back with an end odometer, fuel, and any damage. While it is out, another salesperson must not sell it. On return it is Available again, or it stays a demo unit if the dealer treats demos as their own pool.

In the Philippines the driver record is a driver's license. That is personal data. Another country substitutes its own identity document. The document name, the retention, and whether a license image is stored are site policy. They are not a fixed field layout in this note.

What already exists is the quote path, which starts only after a Customer and a Vehicle Unit exist, and the unit statuses Available, Reserved, and Sold. Nothing books the outing, holds the unit for the drive, records the license, or returns the unit. Opportunity status is not a test-drive status. In Service is unused.

### Registration (LTO, OR, and CR)

Handover of the keys is not the end of a Philippine sale. The dealer files with the Land Transportation Office. The customer is waiting on the Official Receipt (OR) and the Certificate of Registration (CR). Until the plate is out, the unit often moves on a conduction sticker or another temporary authority. When the purchase is financed, the registration carries the chattel-mortgage annotation. Compulsory cover is part of the filing pack. The sales admin desk tracks who filed, the filing date, the OR number, the CR number, and the date the papers were released to the customer. That release is often days after the unit was driven out.

Another country uses its own registration authority, its own receipt, and its own certificate or title. Encumbrance is a security interest noted on that registration. Compulsory cover keeps its local name. LTO, OR, and CR are the Philippine values of those three roles, not hardcoded labels for every company.

What already exists is identity on the unit (plate, engine, chassis, each unique), a delivery that sets Sold and stamps who released the unit, and optional checklist, odometer, and Gate Pass No fields that submit does not require. Nothing records the filing, the OR, the CR, the plate release, or the encumbrance. The workshop Gate Pass is a service visit. It is not this registration file and not the delivery's Gate Pass No.

### Trade-in

The appraiser walks the customer's unit, reads the odometer, checks condition, and checks that the incoming registration is not encumbered. Sales and the customer agree an allowance. That allowance reduces what the customer pays for the new unit. It is its own commercial amount. The used unit then has to enter inventory as one Vehicle Unit, be paid for under ERPNext's supplier or customer rules, and often go through the workshop before it is retailed. The sold unit and the acquired unit stay two identities, linked by the deal.

The Philippine incoming file is the customer's OR/CR and a deed of sale. Another country substitutes its registration and its transfer document. The allowance is still an amount on the deal. The acquired vehicle is still one Vehicle Unit. Party and tax treatment stay on ERPNext documents. This note does not choose Supplier versus Customer for the person selling the used unit.

What already exists is Vehicle Receiving from a Supplier and a Purchase Order, and a Vehicle Unit that can hold purchase date and purchase price. The quote and the order have a discount. They have no allowance and no link to a second unit. No controller creates a unit from a retail trade. Reconditioning, once the unit exists, can use the workshop path above. The intake itself has no controller.

### Warranty claim

A franchise workshop repairs a unit under the principal's coverage, then asks the principal to pay. The advisor needs eligibility (chassis, date, mileage, coverage, campaign), a claim the principal can accept or reject in whole or in part, a decision on whether the failed part goes back, and a reimbursement that lands on the warranty receivable already created by the Sales Invoice. Recall and bulletin work is the same shape with a population of units instead of one customer complaint.

The principal, the coverage months, and the mileage cap differ by brand and by country. They are agreement data. A claim posts through Sales Invoice, Payment Entry, or Journal Entry. It does not get a private reimbursement ledger.

What already exists is billing. A charge with bill type Warranty requires a warranty Customer, and `make_sales_invoice` drafts that customer's invoice with stock update off. `insurance_claim_no` is the repair's insurance reference. Service Inspection can be typed Warranty Claim and, on submit, becomes a completed inspection. VINCheck stores a VIN, make, and model as plain text plus a notice code and message. Nothing matches that notice to a Vehicle Unit, checks coverage before the invoice, submits a claim, records an approval or a rejection, returns a part, or matches a reimbursement to the invoice.

### Finance and insurance application

Most showroom deals are not cash. The business manager sends an application to a bank or a captive finance company, records an approval, a condition, or a decline, and splits the deal into the customer's down payment and the financier's proceeds. A financed Philippine unit is released with a chattel mortgage and with the policy the lender requires, commonly comprehensive cover plus the compulsory cover the registration filing needs. The financier's balance is a receivable on that financier. It is not added into the customer's balance, and it is not a second ledger.

Another country renames the security interest, the compulsory cover, and the lender products. Term, rate, and fees come from the lender and the tax template. They are not constants.

What already exists is the cash-shaped sale: one Sales Invoice customer, a typed discount, and order types Sales, Fleet, and Lease that share one price path. Financing Institution is a code and a name. AutoDS Insurance is a code and a name. Sales and Pricing Insurance Company is a master with a Customer link, a license number, and claims contacts, and it is not a field on the quote or the order. Workshop insurance is a different event: a Customer on the repair, participation and depreciation collected from the retail customer, and an invoice to the insurer. No controller stores an application, a decision, a down payment against proceeds, a policy on the sold unit, or a financier receivable distinct from the customer on the vehicle invoice.

## Adaptation

| Philippine dealer instance | What stays configurable |
|---|---|
| Driver's license on a test drive | Local identity document and retention |
| LTO filing, OR, CR, conduction sticker, chattel mortgage on the CR | Registration authority, receipt, certificate or title, temporary movement, security interest |
| Trade-in allowance against the new unit, incoming OR/CR | Allowance amount, local transfer document, ERPNext party and tax |
| Principal warranty and campaign, mileage and time cover | Brand agreement, coverage rules, reimbursement through ERPNext |
| Bank or captive application, down payment, proceeds, comprehensive and compulsory cover | Lender, product, rate, and the local name of compulsory cover |

## Boundary

Sale and workshop, as drawn above, are the lifecycles the controllers run. Test drive, registration, trade-in, warranty claim, and finance-and-insurance application are the operational gaps. A design round can take one of them up. This file is the process record that round starts from.

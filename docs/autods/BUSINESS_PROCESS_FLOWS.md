# Business process flows

Flows below are either implemented in controllers or marked **Target**. Target steps have no DocType and are not in progress.

Date: 9 December 2026 (Asia/Manila). Tree: `b1dda31`.

## New vehicle, from supplier to customer

Implemented path:

1. Item is flagged `custom_vehicle_item` and is non-stock (`validators.validate_vehicle_item`).
2. Purchase Order that contains such an item is flagged `is_vehicle_po`. Receiving status on the PO is Pending, Partially Received, or Fully Received, counted from submitted Vehicle Receiving documents.
3. Vehicle Receiving posts. If no unit is linked, and `auto_create_vehicle_unit` is on, the controller creates a Dealership-owned Vehicle Unit for the receiving company, with customer cleared, `code = chassis_number`, status Available, and a cost ledger Base row for base cost plus freight plus other landed cost. Optional Journal Entry when `auto_post_je` is on. An existing customer-owned unit, or a Dealership unit of another company, is rejected.
4. Vehicle Sales Quote requires a Vehicle Unit today (`reqd` on the field). Submit path exists. Mappers can start a quote from Opportunity, Lead, Prospect, or Customer.
5. `make_sales_order` builds Vehicle Sales Order. Submit sets the unit Reserved when it was Available, and sets customer.
6. `make_vehicle_delivery_note` builds Vehicle Delivery Note. Submit sets the unit Sold, writes COGS on the cost ledger, and can post the COGS journal.
7. `make_sales_invoice` on the order builds a Sales Invoice. `si_integration.on_si_submit` maintains links. Billing status on the order follows the invoice grand total.

Cancel of the order releases Reserved to Available only when no other submitted Vehicle Sales Order still names the unit. A surviving submitted order keeps the unit Reserved. Cancel of the delivery sets the unit to Reserved when the delivery link matches. It does not look for another submitted order before choosing Reserved. That behavior is in `_unlink_from_vehicle_unit`.

Implemented slice (ADR-034, ADR-037, ADR-044): Registration links a Vehicle Unit whose status is Sold. Status is Draft, then Submitted. filing_date, filed_by (User), receipt_number, and certificate_number are already optional. The Sales Invoice link is the fee. The registration does not store a fee amount. LTO, OR, and CR are not labels, links, or statuses. It does not post a ledger and does not copy the unit.

**Target, no document:** test drive, unallocated quote, discount approval, commission, pre-delivery inspection as its own record, release authorization separate from the checklist. Paper release is paper_release_date on Registration. financing and vehicle_delivery_note are links on Registration. ADR-155 adds temporary_authority, security_interest, and compulsory_cover.

## Workshop

Implemented path:

1. Service Appointment (Scheduled, Confirmed, In Progress, Completed, No-show, Cancelled). Creating an estimate or a repair order requires the appointment to be submitted and Confirmed or In Progress, with customer and vehicle.
2. Repair Estimate can load a Service Template into charges and can create a Repair Order. That order is written onto the appointment. Conversion copies the valid Concern and Diagnostic rows from the estimate. The appointment refuses a second Repair Order for the same visit.
3. Repair Order validate sums charges into service, parts, sundry, and bill-type nets, and computes insurance collectibles from participation, depreciation, and other fee fields. Sales taxes use the ERPNext tax row validator when the import is available.
4. Job cards are created from selected service lines (`create_job_cards_from_plan`). One card is tied to a service charge row.
5. Gate Pass (Entry, Exit, Both) can be created from the repair order. Job Card validate checks an entry gate pass.
6. ShopFloor Schedule is a submittable bay booking with overlap checks in its controller.
7. `create_material_request` inserts one Material Request and submits it when the caller may submit Material Request. Otherwise the draft stays.
8. `make_sales_invoice` builds a draft Sales Invoice for one payer (`bill_type`, `bill_to`) from charges. Stock is not updated on that invoice (`repair_order_invoice.py` module docstring).

Repair Order status is Draft, Submitted, Completed, or Cancelled. Open Repair Orders includes docstatus 0 and 1 and excludes Completed and Cancelled. Its filter is blank, Draft, and Submitted. Repair Orders by Status, Service Repair Order Summary, and Service Revenue Analysis offer that full list. Repair Estimate Approved is set only by the server method. The controller does not write Submitted, Completed, or Cancelled on the order.

## Parts

Implemented path:

1. Item is the part. Compatibility rows restrict make, model, variant, transmission, and year.
2. `get_compatible_parts` and `is_part_compatible` are the whitelisted lookups.
3. Supersession records an original part, a replacement, a type, and dates.
4. Workshop demand becomes a Material Request from the job card.
5. Counter sale uses ERPNext Quotation, Sales Order, Delivery Note, and Sales Invoice. Those documents allow items that are not vehicle-tagged.

**Target:** backorder and min/max specified against ERPNext reorder rules before any new DocType.

## Warranty billing versus warranty claim

Implemented: a charge line with bill type Warranty, a Customer in the warranty field, and a Sales Invoice for that payer. Warranty Claim (ADR-031) links a Sold Vehicle Unit and a Repair Order. Status is Draft, then Submitted. The Sales Invoice link is the money. The claim does not post a ledger.

Failure date, coverage, campaign, principal decision, and failed-part return live on Repair Order. **Target:** reimbursement matching. VINCheck’s notice fields are a shell, not this process.

## Finance and insurance at the sale

Implemented slice: Financing (ADR-033, ADR-036, ADR-043) links a Vehicle Sales Order that names a Vehicle Unit and a Financing Institution. decision is an optional Select: blank, Approval, Condition, or Decline. It is not document status. policy is an optional link to Insurance. Document status stays Draft, then Submitted. The Sales Invoice link is the money for both the down payment and the proceeds. The record does not post a ledger. Down payment, proceeds, amortization, premium, and an ERPNext loan tool stay off the document. ADR-155 adds security_interest. There is no second invoice.

**Target:** Insurance Company in Sales and Pricing is not on the quote.

## Used vehicle and trade-in

Implemented slice (ADR-032, ADR-035): Trade In links a Vehicle Sales Order that names the unit being sold, and a different acquired Vehicle Unit. Optional fields record the appraisal odometer, the condition, and whether the incoming registration is encumbered. Status is Draft, then Submitted. The Sales Invoice link is the allowance. The trade-in does not post a ledger, does not store an allowance amount, and does not create the unit.

Incoming registration is incoming_registration on Trade In. The transfer document is transfer_document on Trade In. Customer on Trade In is the person selling the used vehicle. Blank stays blank. Journal Entry on Trade In is the allowance journal the desk types. Blank stays blank. The trade-in stores no allowance amount and does not write the journal.

## Principal

Implemented slice (ADR-041, ADR-042): Principal Target names one Vehicle Make. Status is Draft, then Submitted. An optional Sales Invoice is the only money link. quantity is an optional Int, zero or more when set, blank allowed. There is a quantity column. Incentive and holdback stay on the Sales Invoice. Vehicle Make stays the brand key.

## Customer channel

Implemented scheduling is the desk Service Appointment. The static HTML file is not a step in this flow.

Implemented slice (ADR-038, ADR-039, ADR-040): Customer Notice names one Service Appointment or one Sales Invoice. The customer stays on that document. Status is Draft, then Submitted. Submit queues one email to that customer's address and does not store it. `/customer-notice` shows that sentence to a Portal User. The notice does not post a ledger. `customer_portal.html` stays unwired.

**Target:** `user_data_fields` stays the commented template. Principal Target is ADR-041.

## Administration

Implemented: settings singles, per-company vehicle accounts, series, custom fields on migrate, accounting dimensions from the registered patches.

**Target:** branch on the operational documents, role records for the service desk, and a personal-data field list.

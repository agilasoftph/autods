# Business process flows

This file describes the path the code implements. Target steps that have no document are marked **not built**.

## New vehicle sale

```text
Lead or Opportunity or Customer or Prospect
        |  client script or whitelisted mapper
        v
Vehicle Sales Quote          company, customer, required Vehicle Unit
        |  make_sales_order
        v
Vehicle Sales Order          submit -> Vehicle Unit Reserved (only if Available)
        |                          \
        |                           +-> make_sales_invoice -> Sales Invoice
        |                                 update_stock = 0
        |                                 on_submit writes sales_invoice and billing status
        v
Vehicle Delivery Note            submit -> unit Sold, cost ledger COGS, optional Journal Entry
                                 checklist and gate pass fields on the delivery
```

Procurement, which can happen before the quote:

```text
Purchase Order (is_vehicle_po)
        |  make_vehicle_receiving_from_purchase_order
        v
Vehicle Receiving
        submit -> create Vehicle Unit if missing, cost ledger Base, optional Journal Entry
        code is set from chassis number
```

Blocked when `block_vehicle_items_in_standard_flow` is on:

- Quotation, Sales Order, and Delivery Note that contain a vehicle item
- Purchase Receipt that contains a vehicle item

Not built: test drive, financing approval, discount approval, pre-delivery inspection as its own document, release authorization, LTO, OR/CR, commission.

Reservation exception: the order only reserves a unit that is Available. It does not stop a quote from pointing at a Sold unit during validate beyond `_validate_vehicle_unit_status` on the order. Delivery cancel sets the unit back to Reserved even if the order was cancelled. That is recorded as a defect, not the desired rule.

## Workshop

```text
Service Appointment
        submit: Scheduled -> Confirmed
        |
        +-> Repair Estimate (charges required to submit)
        |         Approved is set only by RepairEstimate.approve
        |         create_repair_order copies charges
        |
        +-> Repair Order (also created directly)
                  before_submit: entry Gate Pass required
                  |
                  +-> Job Cards from the plan (one per service charge)
                  |         Material Request submitted when the user may submit it, else left Draft
                  |         submitted Material Request -> Stock Entry Material Issue
                  |         Stock Entry submit marks the job-card part row Issued
                  |
                  +-> Sales Invoice per payer (Customer, Insurance, Warranty)
                  |
                  +-> Exit Gate Pass after job cards are Completed
```

Not built: repair-order Completed status, road test, separate quality-control document, customer follow-up. Estimate approval is `RepairEstimate.approve`.

## Parts counter

ERPNext Quotation, Sales Order, Delivery Note, and Sales Invoice. No AutoDS document. Compatibility can filter items. Supersession does not rewrite the item on a document.

## Parts to the workshop

Repair Order charge with service item type Spareparts, copied onto the Job Card, then Material Request and Stock Entry as above.

## Warranty

A repair charge with bill type Warranty invoices the warranty Customer. Eligibility is not checked. Recall is not built.

## Finance and insurance

Not a sales flow. Insurance on a repair order is a Customer with `custom_is_insurance`. The Insurance Company DocType is not that link.

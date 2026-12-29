---
title: "Job Card"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Job Card

**Job Card is for work from a repair order: the technician, the work area, and the hours.**

The desk opens the Job Card list to add or update the record.

## Prerequisites

Create these records first.

- [Repair Order](/autods-docs/repair-order)

## How to create Job Card

Add the record, save it, and submit it.

1. Open the Job Card list.
2. Add Job Card.
3. Fill the form.
4. Save.
5. Submit.

### Also on this form

Create Material Request is on the form. It asks stock for the spareparts on this job. The Material Request is submitted when the user may submit Material Request. Otherwise the draft stays, and parts are issued only after that request is submitted.

## Dashboard

Dashboard (dashboard_html) is shown on the form.

## Details

Naming Series is JC.#########.

Repair Order is required. It names [Repair Order](/autods-docs/repair-order).

Company names Company.

Customer names Customer.

Vehicle Unit names [Vehicle Unit](/autods-docs/vehicle-unit).

Plate No is filled on this form.

Repair Date is filled on this form.

Expected Completion Date. Shop local time (system timezone).

Actual Completion Date is read only. It is filled on this form.

Status is Open, Work In Progress, On Hold, Completed, and Cancelled.

Work Area names [Work Area](/autods-docs/work-area).

Technician names Employee.

Required Skills Group names [Technician Skills Group](/autods-docs/technician-skills-group).

Repair Type names [Repair Type](/autods-docs/repair-type).

Repair Order charge row is read only. It is not shown on the form.

Planning summary is read only. It is filled on this form.

## Work Details

Work Details names [Job Card Work Detail](/autods-docs/job-card-work-detail).

Total Hours Spent is read only. It is filled on this form.

## Spareparts Requests

Spareparts Requests names [Job Card Spareparts Request](/autods-docs/job-card-spareparts-request).

## Time Tracking

Start Time is filled on this form.

End Time is filled on this form.

Total Hours is read only. It is filled on this form.

Notes is filled on this form.

## Related

Other pages for this form.

- [Job Card Work Detail](/autods-docs/job-card-work-detail)
- [Job Card Spareparts Request](/autods-docs/job-card-spareparts-request)
- [Gate Pass](/autods-docs/gate-pass)
- [ShopFloor Schedule](/autods-docs/shopfloor-schedule)
- [Vehicle Cost Ledger](/autods-docs/vehicle-cost-ledger)
- [AutoDS documentation index](/autods-docs)

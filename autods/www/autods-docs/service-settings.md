---
title: "Service Settings"
base_template: "autods/templates/autods_docs.html"
add_breadcrumbs: 1
sitemap: 0
no_cache: 1
---

# Service Settings

**Service Settings is a Service form.**

## Prerequisites

No other record is required.

## How to open Service Settings

Open the form, then save it.

1. Open Service Settings.
2. Fill the form.
3. Save.

## Fields

Default Warehouse names Warehouse.

Default Price List names Price List.

Default Cost Center names Cost Center.

Default Service Level Agreement names Service Level Agreement.

Auto-generate Job Card is a tick on this form.

Allow Overlapping Schedules is a tick on this form.

Notify Assigned Technician is a tick on this form.

## Job card planning

Auto-assign work area. Suggest a work area (workstation) from Service Type defaults or the fallbacks below.

Auto-assign technician. Pick the least-loaded active technician, respecting overlap rules when enabled.

Respect work area capacity. Warn in the planning preview when the work area is already at vehicle capacity for that day.

Respect technician load / overlap. Prefer technicians without overlapping job windows on the same day (unless overlapping schedules are allowed).

Max extra days for sliding slots is filled on this form.

When work area is at capacity is warn_only, omit_work_area, and slide_next_day.

When slot passes shop close is warn_only and slide_next_day.

When every technician overlaps. When no technician is free of overlapping jobs in the planned window (and overlapping schedules are not allowed).

Default work area names [Work Area](/autods-docs/work-area).

Default technician skills group names [Technician Skills Group](/autods-docs/technician-skills-group).

Workshop day starts is filled on this form.

Workshop day ends is filled on this form.

Planning slot hours. Minimum planned duration per service job card when staggering (hours).

## Repair invoicing

Insurance Participation Item. Item used on the customer Sales Invoice for the participation fee.

Insurance Depreciation Item. Item used on the customer Sales Invoice for the depreciation fee.

Insurance Other Fee Item. Item used on the customer Sales Invoice for other insurance fees charged to the customer.

## Related

Other pages for this form.

- [AutoDS documentation index](/autods-docs)

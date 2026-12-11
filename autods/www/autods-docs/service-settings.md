---
title: "Service Settings"
sitemap: 0
no_cache: 1
---

# Service Settings

Service Settings is the single settings record for Service.

Money is posted on Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. This page does not state a price, a rate, a tax, or a balance.

## Fields

- **Default Warehouse**. Link to Warehouse.
- **Default Price List**. Link to Price List.
- **Default Cost Center**. Link to Cost Center.
- **Default Service Level Agreement**. Link to Service Level Agreement.
- **Auto-generate Job Card**. Checkbox.
- **Allow Overlapping Schedules**. Checkbox.
- **Notify Assigned Technician**. Checkbox.
- **Auto-assign work area**. Checkbox. Suggest a work area (workstation) from Service Type defaults or the fallbacks below.
- **Auto-assign technician**. Checkbox. Pick the least-loaded active technician, respecting overlap rules when enabled.
- **Respect work area capacity**. Checkbox. Warn in the planning preview when the work area is already at vehicle capacity for that day.
- **Respect technician load / overlap**. Checkbox. Prefer technicians without overlapping job windows on the same day (unless overlapping schedules are allowed).
- **Max extra days for sliding slots**. Whole number. How many calendar days after the repair order date the planner may move slots when using slide rules below. 0 = same calendar day only.
- **When work area is at capacity**. Choices: warn_only, omit_work_area, slide_next_day. When the work area is already at vehicle capacity on a day. Sliding requires Max extra days > 0.
- **When slot passes shop close**. Choices: warn_only, slide_next_day. When a job would run past workshop closing time. Sliding requires Max extra days > 0.
- **When every technician overlaps**. Choices: warn_only, omit_technician, block_plan. When no technician is free of overlapping jobs in the planned window (and overlapping schedules are not allowed).
- **Default work area**. Link to Work Area.
- **Default technician skills group**. Link to Technician Skills Group.
- **Workshop day starts**. Time.
- **Workshop day ends**. Time.
- **Planning slot hours**. Number. Minimum planned duration per service job card when staggering (hours).
- **Insurance Participation Item**. Link to Item. Item used on the customer Sales Invoice for the participation fee.
- **Insurance Depreciation Item**. Link to Item. Item used on the customer Sales Invoice for the depreciation fee.
- **Insurance Other Fee Item**. Link to Item. Item used on the customer Sales Invoice for other insurance fees charged to the customer.

All forms are listed on the [AutoDS documentation index](/autods-docs).

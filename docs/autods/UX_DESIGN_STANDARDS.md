# UX and UI design standards

Standards for later desk work. They are drawn from the forms, workspaces, and scripts that exist. This phase did not restyle anything and did not open the desk in a browser.

## Desk, not a second shell

AutoDS is a Frappe Desk app. New screens are DocType forms, workspaces, and script reports. A standalone page is justified only for a channel that Desk cannot host. `autods/public/customer_portal.html` is not wired, so it is not the pattern to copy.

## Navigation that matches the document which accepts the transaction

Vehicle Sales workspace and sidebar (`autods/vehicle_sales/workspace/vehicle_sales/vehicle_sales.json`, `autods/vehicle_sales/workspace_sidebar/vehicle_sales.json`) link Vehicle Unit, the quote, the order, the delivery note, receiving, and Sales Invoice.

Service workspace links Service Appointment, Repair Estimate, Repair Order, templates, and the service reports.

Spareparts workspace links Parts Compatibility, Parts Supersession, Item, stock documents, and the standard selling documents for parts.

A new shortcut uses the DocType name a user can save. Vehicle items are rejected on Quotation, Sales Order, Delivery Note, and Purchase Receipt while the block flag is on, so those four are not vehicle-sale shortcuts.

## Status language

Status on vehicle documents is read-only on the form and set in the controller (quote, order, receiving, delivery). That is the pattern for a status the server owns.

Repair Order and Repair Estimate expose a Select: Draft, Submitted, Approved, Rejected, Converted to RO. “Submitted” repeats `docstatus`. “Converted to RO” is estimate language on the order itself. Reports do not use that list. See Open Repair Orders.

Until one list is approved, new UI does not add another status string.

Job Card (Open, Work In Progress, On Hold, Completed, Cancelled), Service Appointment, Gate Pass, and ShopFloor Schedule each have their own lists in [DOCTYPE_DICTIONARY.md](DOCTYPE_DICTIONARY.md). A workspace chart should use the same strings as the DocType it counts.

## Form layout already in use

- Naming series is the first identity field on transactions.
- Vehicle description on the quote and order is copied from the unit and marked read-only (make, model, variant, chassis, engine).
- Repair Order carries an HTML field `autods-repair-dashboard-root`. Client script `autods/public/js/repair_service_dashboard.js` is included for Repair Order, Repair Estimate, and Service Appointment.
- Charges UI is `autods/public/js/charges_overview.js`, included for Repair Estimate, Repair Order, and Service Template.
- Dates and times use `autods/public/js/service_datetime.js`.
- `docs/ro_dashboard_css_style_guide.md` is the existing note for the repair dashboard CSS. New dashboard CSS follows that note rather than inventing a second palette in an assessment.
- Vehicle Unit Details uses a photo gallery from the document attachments, then the existing fields. Status strings stay Available, Reserved, Sold, and In Service. The Vehicle Sales workspace still opens Vehicle Unit. See ADR-115.

## Customer and salesperson fields

Party is Customer. Salesperson is Sales Person. Insurance and warranty payers on the repair are also Customer, with the custom checks on the customer master. A new picker does not introduce a parallel “insurer name” text field when Insurance Company or Customer already exists. Which of those two masters wins is a finance decision still open in [FINANCIAL_INTEGRATION.md](FINANCIAL_INTEGRATION.md).

## Print and portal

No Print Format JSON was found. Print heading and letter head fields already exist on the quote. Print design uses those ERPNext links.

The customer HTML file uses its own colors and the name CElectro. It is a mock. It is not the AutoDS desk standard.

## Accessibility and density

Follow Frappe form defaults: labels from the DocType, list view columns already marked `in_list_view`, and required fields already marked `reqd`. Do not hide chassis or plate behind a dashboard-only control. Those identifiers are how the unit is found.

## Copy

Button and shortcut labels use the DocType label (“Vehicle Delivery Note”, “Repair Order”). Series prefixes such as `GR` on Repair Order are an administration topic, not a label to show as the document title.

## What a later UX change includes

A short note in the decision log: the DocType, the status strings, and the workspace link. A browser pass is required when the change is implemented. This assessment does not include one.

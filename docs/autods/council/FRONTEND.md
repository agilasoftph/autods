# Frontend

**Role:** Frontend developer.  
**Read:** `origin/develop` at `3abda7f` (9 December 2026, 7:11 PM Asia/Manila), “Use ERPNext setup masters in server tests.”  
**Client scripts:** read only. None of these files were changed.

`doctype_js` in `autods/hooks.py` is the only active client-script hook. Eight DocTypes are listed. `autods/public/customer_portal.html` is not wired.

## DocTypes in `doctype_js`

Paths are relative to the `autods` app, as Frappe resolves them. A string value is one file. A list is several files, in that order.

| DocType | `doctype_js` files |
|---|---|
| Job Card | `public/js/service_datetime.js`, `public/js/job_card_dashboard.js` |
| Repair Estimate | `public/js/service_datetime.js`, `public/js/job_card_plan_from_repair_order.js`, `public/js/charges_overview.js`, `public/js/repair_service_dashboard.js` |
| Repair Order | `public/js/service_datetime.js`, `public/js/job_card_plan_from_repair_order.js`, `public/js/charges_overview.js`, `public/js/repair_service_dashboard.js` |
| Service Template | `public/js/charges_overview.js`, `service/doctype/service_template/service_template.js` |
| Service Appointment | `public/js/service_datetime.js`, `public/js/job_card_plan_from_repair_order.js`, `public/js/repair_service_dashboard.js` |
| Opportunity | `public/js/opportunity.js` |
| Customer | `public/js/customer.js` |
| Prospect | `public/js/prospect.js` |

`doctype_list_js`, `doctype_tree_js`, and `doctype_calendar_js` are the commented templates in `hooks.py`. `app_include_js`, `web_include_js`, `webform_include_js`, and `page_js` are commented as well. No other DocType is named in `doctype_js`.

Frappe still loads a file named `{doctype}.js` that sits beside the DocType, without this hook. Those co-located scripts are not `doctype_js` entries. Service Template is the exception in the table: the hook names `service/doctype/service_template/service_template.js`, which is also that DocType’s own client script.

### What the hooked files do

`public/js/service_datetime.js` provides `autods.service_datetime` (shop-local display and parse, plus `patch_system_datetime_control`). It does not call `frappe.ui.form.on`. Job Card, Repair Estimate, and Repair Order call `patch_system_datetime_control` on `expected_completion_date` from their co-located scripts. Service Appointment includes the file and does not call that patch. `repair_service_dashboard.js` uses `format_system_datetime_long` when the helper is present.

`public/js/job_card_dashboard.js` registers `frappe.ui.form.on("Job Card")`. It draws the shopfloor dashboard (work lines, spareparts requests, start and end timer).

`public/js/job_card_plan_from_repair_order.js` does not register a form handler. It sets `window.autods_show_job_card_plan_for_ro`, which opens the service-line picker and the job-card plan dialog and calls `get_job_card_plan_by_repair_order`, `create_job_cards_from_plan_by_repair_order`, and `get_job_card_service_selection`. Repair Order and Repair Estimate call it from their co-located scripts. Service Appointment includes the file. `service_appointment.js` does not call it.

`public/js/charges_overview.js` wires Repair Order, Repair Estimate, and Service Template (and their charge child tables) when the file loads. It renders a read-only charges summary and keeps service-row links in step with the Charges table.

`public/js/repair_service_dashboard.js` registers `frappe.ui.form.on` for Repair Estimate, Repair Order, and Service Appointment. It renders the advisor dashboard and, when present, asks `autods.charges_overview.render_all` to refresh.

`service/doctype/service_template/service_template.js` registers Service Template and Service Template Charges. The item query on charge rows filters Service, Spareparts (by the template’s vehicle fields), and Overhead. Amount is quantity times rate. Standard hours do not change amount.

`public/js/opportunity.js` removes the Quotation create action and adds Vehicle Sales Quote, mapped through `vehicle_sales_quote.make_from_opportunity`. It also keeps Supplier Quotation on `custom_make_buttons`. A Lead-sourced Opportunity shows an alert that the quote still needs a Customer.

`public/js/customer.js` adds Vehicle Sales Quote under Create on a saved Customer, mapped through `vehicle_sales_quote.make_from_customer`.

`public/js/prospect.js` adds the same button on a saved Prospect when `frappe.boot.user.can_create` includes Vehicle Sales Quote, mapped through `vehicle_sales_quote.make_from_prospect`.

## `customer_portal.html`

Not wired.

The file is `autods/public/customer_portal.html`. The document title is “CElectro — Customer Portal”. It is a standalone page (its own HTML, CSS, and script). “Add service” and “Pay” call `alert`. The script does not call Frappe and does not request an API.

Nothing in the app points at it:

- `hooks.py` has no `website_route_rules`, and the website, page, and web-include hooks are commented templates. The string `customer_portal` does not appear in `hooks.py`.
- There is no `autods/www/` tree. `autods/templates/pages/` contains only `__init__.py`.
- A search of `origin/develop` for `customer_portal` outside `docs/` returns no matches. The HTML file itself does not contain that filename.

`public/` is published as a static asset after a site build, so a built site can open `/assets/autods/customer_portal.html` if someone requests that URL. No Desk link, website route, or controller does.

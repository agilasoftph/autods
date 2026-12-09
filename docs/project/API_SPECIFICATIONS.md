# API specifications

AutoDS adds whitelisted methods on top of Frappe's session authentication. None use `allow_guest`. A method that does not call `has_permission` still requires a logged-in user, and Frappe's permission check on `get_doc` applies when the method loads a document the usual way. Methods that `get_mapped_doc` or `ignore_permissions` need an explicit check. That check is not present on most mappers. Treat the list as the current surface, not as a hardened API.

## Vehicle sales

| Method | Purpose | Permission check in the method |
|---|---|---|
| `autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.make_from_opportunity` | Quote from Opportunity | No |
| `make_from_lead` | Quote from Lead. No client script calls it | No |
| `make_from_prospect` | Quote from Prospect | No |
| `make_from_customer` | Quote from Customer | No |
| `make_sales_order` | Order from a submitted quote | No |
| `autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order.make_vehicle_delivery_note` | Delivery from a submitted order | No |
| `make_sales_invoice` | Sales Invoice from the order | No |
| `autods.vehicle_sales.doctype.vehicle_receiving.vehicle_receiving.make_vehicle_receiving_from_purchase_order` | Receiving from Purchase Order | No |
| `autods.crm.lead.make_opportunity` | Replaces ERPNext `make_opportunity` and sets the contact | No |

## Service

Repair Order methods in `repair_order.py` that load the order and call `has_permission` include the job-card plan, template fetch, inspection helpers, and `make_sales_invoice`. `get_sales_invoice_payers` is whitelisted beside them.

Other whitelisted service methods, including Service Appointment and ShopFloor Schedule `get_events`, Job Card material request and technician assignment, and Repair Estimate converters, do not add a second permission check. Calendar `get_events` returns rows for the date range the client sends.

## Parts and stock

| Method | Purpose |
|---|---|
| `autods.spareparts.compatibility.get_compatible_parts` | Items matching a Vehicle Unit or filters |
| `autods.spareparts.compatibility.is_part_compatible` | Boolean match |
| `autods.overrides.material_request.make_stock_entry` | Replaces the ERPNext mapper. Keeps Material Issue for a service job card |

## Hooks that are not whitelisted

Document events are listed in `autods/hooks.py`: Item validate, Purchase Order validate, Purchase Receipt validate, Quotation, Sales Order, and Delivery Note validate, Sales Invoice validate and submit and cancel, Lead and CRM Lead before save, Stock Entry before insert, validate, submit, and cancel.

## Contract for new methods

- `@frappe.whitelist()` only, no guest.
- Load the source with the caller's permissions, or call `frappe.has_permission` and throw.
- Return a draft document. Do not submit an invoice or a journal from a mapper unless the button name says submit and the user can submit that DocType.
- Idempotent creates: if the target already exists for the source, return it instead of inserting another.

There is no stable REST schema beyond Frappe's `/api/resource` and `/api/method`. No versioned external API is published.

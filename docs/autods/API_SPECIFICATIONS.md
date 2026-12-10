# API specifications

The API that exists is Frappe’s whitelisted Python methods. There is no separate REST router in this app. Paths below are `app.module.method` names a Desk client calls with `frappe.call`. Guest access was not set on these decorators.

This list is an inventory, not a contract test. Methods were not called.

Target methods are labeled **Not in the repository.**

## Vehicle sales

| Method | File |
|---|---|
| `autods.vehicle_sales.doctype.vehicle_sales_quote.vehicle_sales_quote.make_from_opportunity` | Quote from Opportunity |
| `...make_from_lead` | Quote from Lead |
| `...make_from_prospect` | Quote from Prospect |
| `...make_from_customer` | Quote from Customer |
| `...make_sales_order` | Quote to Vehicle Sales Order |
| `autods.vehicle_sales.doctype.vehicle_sales_order.vehicle_sales_order.make_vehicle_delivery_note` | Order to Vehicle Delivery Note |
| `...make_sales_invoice` | Order to Sales Invoice |
| `autods.vehicle_sales.doctype.vehicle_receiving.vehicle_receiving.make_vehicle_receiving_from_purchase_order` | Purchase Order to Vehicle Receiving |
| `autods.vehicle_sales.add_cost_to_vehicle_serial.add_cost_to_vehicle_serial` | Stock reconciliation helper. No permission call in the file. See the risk register. |

Document events, not whitelisted, in `hooks.py`: Item validate, Purchase Order validate, Purchase Receipt validate, Quotation / Sales Order / Delivery Note validate, Sales Invoice validate, on_submit, and on_cancel.

## Workshop

| Method | File |
|---|---|
| `service_appointment.create_repair_estimate` | Appointment |
| `service_appointment.create_repair_order` | Appointment |
| `service_appointment.get_events` | Calendar |
| `repair_estimate.fetch_template_items` | Class and module-level copies exist |
| `repair_estimate.create_repair_order` | Class and module-level copies exist |
| `repair_estimate.get_expected_completion_for_appointment` | Estimate |
| `repair_estimate.get_tax_rows_from_template` | Estimate |
| `repair_order.fetch_template_items` | Order |
| `repair_order.get_job_card_plan` | Order |
| `repair_order.create_job_cards_from_plan` | Order |
| `repair_order.create_gate_pass` | Order |
| `repair_order.get_service_inspection_by_name` | Checks Repair Order read |
| `repair_order.get_repair_order_inspection_names` | Checks Repair Order read |
| `repair_order.get_job_card_service_selection` | Order |
| `repair_order.get_locked_charge_rows` | Order |
| `repair_order.get_job_card_plan_by_repair_order` | Module function |
| `repair_order.create_job_cards_from_plan_by_repair_order` | Module function |
| `repair_order.get_service_templates_filtered` | Checks Service Template read |
| `repair_order.get_tax_rows_from_template` | Order |
| `repair_order.get_sales_invoice_payers` | Order |
| `repair_order.make_sales_invoice` | Checks Repair Order read and Sales Invoice create |
| `job_card.calculate_total_hours` | Job Card |
| `job_card.assign_technician_by_skills` | Job Card |
| `job_card.get_material_request_candidates` | Job Card |
| `job_card.create_material_request` | Inserts a draft |
| `job_card.create_shopfloor_schedule` | Job Card |
| `job_card.check_technician_availability` | Class and module-level |
| `job_card.complete_job_card` | Job Card |
| `service_inspection.load_from_template` | Inspection |
| `shopfloor_schedule.get_events` | Calendar |
| `spareparts_request.make_material_request` | Spareparts Request |

Link queries in `autods/service/queries.py`: `repair_type_link_query`, `charges_item_link_query`, `spareparts_item_link_query`.

## Parts and stock

| Method | File |
|---|---|
| `autods.spareparts.compatibility.get_compatible_parts` | Compatibility |
| `autods.spareparts.compatibility.is_part_compatible` | Compatibility |
| `autods.overrides.material_request.make_stock_entry` | Replaces ERPNext’s mapper |

Stock Entry class override is `autods.overrides.stock_entry.StockEntryOverride`, registered in hooks. It is not a whitelist.

## CRM

| Method | File |
|---|---|
| `autods.crm.lead.make_opportunity` | Replaces `erpnext.crm.doctype.lead.lead.make_opportunity` |

`lead_image.clear_gravatar_image` is a document event on Lead and CRM Lead.

## Not in the repository

These names are boundaries for later specifications. They are not endpoints to call.

| Intended capability | Why it is absent |
|---|---|
| Test drive booking | No DocType, no whitelist |
| Registration status | No DocType |
| Trade-in appraisal | No DocType |
| Warranty claim submit | Bill type and invoice payer exist. No claim method. |
| Financing application | Financing Institution is a two-field master with an empty test |
| Customer portal session | ADR-040. `/customer-notice` is the logged-in website user who has a Portal User row on a Customer. Guest is redirected to login. The static HTML file stays unwired. |
| Payment allocation from AutoDS | No Payment Entry hook |

A later API review adds a method only with the DocType it reads, the permission it checks, and the ERPNext document it creates. Phase 0 adds none.

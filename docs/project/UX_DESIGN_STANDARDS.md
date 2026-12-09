# UX design standards

## Product identity

AutoDS uses the Frappe desk. It does not replace the desk chrome. Distinction comes from the workspace, the vehicle and repair headers, and the language on buttons. Say "Vehicle Sales Quote", not "Quotation", when the document is the AutoDS quote. The standard selling documents remain available for parts.

Service dashboards already have a style guide in `docs/ro_dashboard_css_style_guide.md`. Advisor screens use `.autods-sa`. Job card screens use `.autods-jc-dash`. New service UI uses those classes.

## What changed in this cycle

Vehicle Sales shortcuts are labeled Vehicle Quotation, Vehicle Sales Order, and Vehicle Delivery. The sidebar transactions are Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, Vehicle Receiving, and Sales Invoice. The old links opened documents that reject vehicle items.

## Desk rules

- A workspace shows the queue the role acts on, not every DocType.
- Quick actions create the next document in the flow. They do not open a list of a blocked DocType.
- Required fields stay visible. A required Vehicle Unit on a quote is a product defect to fix later, not something to hide.
- Status is a Select the server also sets. A status that only the user can type, such as Repair Estimate Approved, is not an approval.
- Empty states say what to create next. Errors use `frappe.throw` with the document the user must fix.
- Calendar views already exist for Service Appointment and ShopFloor Schedule. New scheduling uses those before inventing a page.
- Kanban is not defined anywhere. A sales pipeline board waits until quote and order statuses are the columns.

## Role workspaces

These are the target desks. Only Vehicle Sales, Service, and Spareparts exist today. Do not add the others as empty workspaces.

| Desk | Exists | First queue to show |
|---|---|---|
| Executive | No | Branch and brand margin, once the measures in the module spec have sources |
| Dealership manager | No | Vehicles reserved and not delivered, repair orders without an invoice |
| Sales manager | Partial, inside Vehicle Sales | Quotes, orders to deliver, orders to bill |
| Sales executive | Partial | Own quotes and orders. No owner filter exists yet |
| Vehicle inventory controller | Partial | Available, reserved, in service |
| Procurement officer | No | Purchase Orders with `is_vehicle_po` and receiving not complete |
| Service manager | Partial, Service workspace | Repair orders and open job cards |
| Service advisor | Partial, form dashboard | Appointments and estimates |
| Workshop supervisor | Partial | ShopFloor Schedule |
| Technician | Partial, Job Card dashboard | Own job cards. No role separation from Service User |
| Parts manager and personnel | Spareparts workspace | Compatibility, supersession, ERPNext stock |
| Warranty officer | No | No claim queue |
| Finance and insurance officer | No | No application queue |
| Accounting | No | Sales Invoices and Journal Entries created by AutoDS. Use ERPNext accounting workspace |
| Customer relations | No | No complaint queue |
| System administrator | Frappe settings | Vehicle Sales Settings, Service Settings, Spareparts Settings |

## Vehicle 360 and Customer 360

Not built. The Vehicle Unit form is the closest vehicle view. It has empty Insurance and a sales tab. A 360 page should read linked documents the user may already open, and omit cost from roles that cannot read Vehicle Cost Ledger. Customer 360 should list Vehicle Units, Sales Invoices, and Repair Orders for that Customer. Both wait until permissions distinguish those roles.

## Accessibility

Use Frappe form layout, field descriptions, and contrast from the active theme. Do not put instructions only in color. Status filters must also be text.

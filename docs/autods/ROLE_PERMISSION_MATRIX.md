# Role and permission matrix

Read from DocType JSON permissions at `b1dda31`. This is the current matrix, not a matrix that was applied by this pull request. Applying a wider matrix is approval item B-04 and B-06 in [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md).

## Roles named in this app

| Role | Defined in this repository? | Where it appears |
|---|---|---|
| System Manager | Frappe standard | Almost every main DocType |
| Sales User | ERPNext standard | Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note |
| Stock User | ERPNext standard | Vehicle Receiving, Vehicle Delivery Note |
| Accounts User | ERPNext standard | Vehicle Cost Ledger |
| Accounts Manager | ERPNext standard | Vehicle Sales Settings |
| Service User | **No Role document and no installer call found** | Job Card, Service Appointment |
| Service Manager | **No Role document and no installer call found** | Job Card, Service Appointment, Service Template, and some report JSON such as Open Repair Orders |

`hooks.py` does not set `permission_query_conditions` or `has_permission`. There is no row-level split by company, branch, or owner in this app. Company is a field. It is not a permission boundary here.

## Transactions

| DocType | Roles on the DocType |
|---|---|
| Vehicle Sales Quote | Sales User, System Manager |
| Vehicle Sales Order | Sales User, System Manager |
| Vehicle Delivery Note | Sales User, Stock User, System Manager |
| Vehicle Receiving | Stock User, System Manager |
| Vehicle Cost Ledger | Accounts User, System Manager |
| Vehicle Sales Settings | Accounts Manager, System Manager |
| Job Card | Service User, Service Manager, System Manager |
| Service Appointment | Service User, Service Manager, System Manager |
| Service Template | Service Manager, System Manager |
| Repair Estimate | System Manager |
| Repair Order | System Manager |
| Gate Pass | System Manager |
| ShopFloor Schedule | System Manager |
| Spareparts Request | System Manager |
| Parts Compatibility | System Manager |
| Parts Supersession | System Manager |

Sales User is not on Vehicle Unit. A salesperson who can open the order still needs another role to open the unit, unless they are System Manager.

Repair Order and Repair Estimate, which create invoices, list System Manager only.

## Masters

Body Type, Drive Type, Fuel Type, Transmission Type, Vehicle Make, Model, Variant, Edition, Accessory, Insurance, Financing Institution, Insurance Company, Pricing Strategy, and the settings singles other than Vehicle Sales Settings list System Manager. Delivery Checklist Item lists System Manager, and Sales User may read it so the pre-delivery checklist can load.

Child tables have empty permission arrays. They inherit the parent.

## Reports

Report JSON carries its own role list. Open Repair Orders includes All, System Manager, and Service Manager (`open_repair_orders.json`). “All” is the Frappe role that grants the report to every user who can reach reports. Other reports were not given a uniform role design in this assessment. Before a release, each report JSON’s `roles` array is part of the security review.

## Server methods

| Area | Permission call in the app file |
|---|---|
| Repair Order invoice and several inspection helpers | `check_permission` / `has_permission` in `repair_order.py` |
| Vehicle sales mappers (`make_sales_order`, `make_vehicle_delivery_note`, `make_sales_invoice`, quote mappers) | No direct call. They use `get_mapped_doc` or `frappe.get_doc`. This assessment did not execute them. |
| `add_cost_to_vehicle_serial` | No `has_permission` or `check_permission` in the file. The method inserts stock-side documents. |
| Receiving and delivery journal entries, cost ledger insert, auto-created Vehicle Unit | `ignore_permissions = True` |

Whitelisted methods are logged-in Desk methods (`@frappe.whitelist()` with no guest flag seen).

## Target matrix (not applied)

| Work | Suggested roles | Gate |
|---|---|---|
| Read a unit, quote, order | Sales User | Do not remove System Manager in the same change |
| Receive a unit | Stock User | Keep the vehicle-item validator |
| Post cost ledger and journals | Accounts User under the document’s own permission, with `ignore_permissions` removed only after a site test | Finance approval |
| Workshop documents including Repair Order | Service User read, Service Manager submit | Create the Role records first |
| Settings and series | Accounts Manager or System Manager | — |
| Personal data export | System Manager via the standard Frappe data protection tool, after `user_data_fields` is declared | Security approval |

Reducing a role’s rights is out of this assessment. Adding System Manager to Service Appointment was done in the previous commit and is already on the JSON.

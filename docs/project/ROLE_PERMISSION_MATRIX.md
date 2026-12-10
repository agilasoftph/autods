# Role and permission matrix

Read from DocType JSON on 9 December 2026. Child tables have no permission rows, which is normal: Frappe checks the parent.

Roles named on AutoDS DocTypes: System Manager, Service Manager, Service User, Sales User, Stock User, Accounts User, Accounts Manager.

Service Manager and Service User are Role records created by `autods.service.setup.ensure_service_roles` on install and on migrate when the name is missing (ADR-017). The function does not assign either role to a user. The permission rows below are unchanged.

Roles named on some reports but not as a DocType permission row: All, Sales Manager, Stock Manager. A report role of All exposes the report to every user who can open the ref DocType.

`permission_query_conditions` and `has_permission` are not set in `hooks.py`. There is no record-level split by branch, company, or owner.

## Transactions

| DocType | Roles with a permission row |
|---|---|
| Vehicle Sales Quote | Sales User, System Manager |
| Vehicle Sales Order | Sales User, System Manager |
| Vehicle Delivery Note | Sales User, Stock User, System Manager |
| Vehicle Receiving | Stock User, System Manager |
| Vehicle Cost Ledger | Accounts User, System Manager |
| Vehicle Sales Settings | System Manager (write), Accounts Manager (read) |
| Vehicle Unit and the sales masters | System Manager only |
| Service Appointment | Service User, Service Manager, System Manager (System Manager added this cycle) |
| Job Card | Service Manager, Service User, System Manager |
| Service Template | Service Manager, System Manager |
| Repair Order, Repair Estimate, Gate Pass, ShopFloor Schedule, Spareparts Request | System Manager only |
| Parts Compatibility, Parts Supersession | System Manager only |

Sales User can create an order that reserves a Vehicle Unit and cannot open the Vehicle Unit. Service User can run a Job Card and cannot open the Repair Order unless they are System Manager. That is the current file, not the target.

## Target, not applied

Applying this table is a later cycle. It changes who can submit money documents, so it needs a security review and a site test. This cycle only adds System Manager on Service Appointment, because that role was missing while Job Card already had it.

| Role | May create and submit | May not |
|---|---|---|
| Sales User | Quote, order, and the delivery checklist fields | Journal Entry, cost ledger, settings, cancel a delivered unit |
| Sales Manager | Discount over the threshold, cancel a quote | Post COGS |
| Stock User | Vehicle Receiving, stock transfers of parts | Sales Invoice |
| Service Advisor (new role) | Appointment, estimate, repair order, customer invoice request | Issue parts, edit cost |
| Technician (new role) | Own job card time | Prices, invoices, gate pass exit |
| Parts User (new role) | Material Request, counter Sales Invoice for parts | Vehicle Cost Ledger |
| Warranty Officer (new role) | Warranty claim, when it exists | Customer write-off |
| Accounts User | Sales Invoice submit, Payment Entry, Vehicle Cost Ledger read | Change a sold unit back to Available |
| Accounts Manager | Settings, Journal Entry cancel within ERPNext rules | — |
| System Manager | Settings and masters | Used as the daily sales role |

Segregation to preserve:

- The person who receives the vehicle does not solely approve the supplier invoice.
- The person who edits the cost ledger does not solely post the COGS Journal Entry. Today the delivery controller can do both with `ignore_permissions`.
- A salesperson does not change `current_cost`.

## Privacy

`user_data_fields` in `hooks.py` is the unused example. Before a production customer load, declare Lead, Customer, Contact, Vehicle Unit (`plate_no`, `engine_number`, `chassis_number`), and Service Appointment. That is a configuration change in hooks, not a new privacy product. It is listed in the backlog because a wrong redact list destroys support data.

No customer data files were found in the repository. CI uses the local passwords `root` and `admin` for MariaDB and the test site. Those are the Frappe CI sample values, not production secrets.

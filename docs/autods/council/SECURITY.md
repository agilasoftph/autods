# Security, risk, and compliance

Agent 09 review of `develop` at `3abda7f` (9 December 2026, Asia/Manila). Evidence is the repository. No site database was queried. This note records roles and gaps. It does not apply a permission matrix.

Canonical Vehicle Unit is `autods/vehicle_sales/doctype/vehicle_unit`. The copy under `autods/autods/doctype/vehicle_unit` is the legacy stub.

## Vehicle Unit

`autods/vehicle_sales/doctype/vehicle_unit/vehicle_unit.json` (module Vehicle Sales) has one permission row.

| Role | create | write | read | delete | submit | cancel | amend | email | export | print | report | share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| System Manager | yes | yes | yes | yes | — | — | — | yes | yes | yes | yes | yes |

The JSON has no `is_submittable` flag, and the row has no `if_owner`. Sales User, Stock User, Accounts User, Accounts Manager, Service User, and Service Manager have no row.

Search fields are `customer`, `chassis_number`, `engine_number`, `make`, `model`, and `variant`. `customer` is a Link to Customer. `plate_no`, `engine_number`, and `chassis_number` are Data fields. `index_web_pages_for_search` is 1. The permission row does not include Guest.

The legacy stub `autods/autods/doctype/vehicle_unit/vehicle_unit.json` (module AutoDS) also has a single System Manager row with the same create, write, read, delete, email, export, print, report, and share flags.

## Repair Order

`autods/service/doctype/repair_order/repair_order.json` is submittable (`is_submittable` 1, with `amended_from`). It has one permission row.

| Role | create | write | read | delete | submit | cancel | amend | email | export | print | report | share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| System Manager | yes | yes | yes | yes | absent | absent | absent | yes | yes | yes | yes | yes |

Service User and Service Manager have no row. `submit`, `cancel`, and `amend` are absent from the only row. This review did not submit a Repair Order, and it did not re-test Frappe's System Manager bypass. `track_changes`, `track_seen`, and `track_views` are on. `index_web_pages_for_search` is 1. Guest is not on the row.

A user whose AutoDS roles are only Service User or Service Manager has no DocType permission on Repair Order. Job Card is the document that names those roles.

## Service User and Service Manager

This app does not create either role.

Checked on this tree:

- No Role DocType JSON and no `fixtures/` directory.
- No `add_role`, `new_doc("Role")`, or `"doctype": "Role"` in Python, JSON, JavaScript, or CSV.
- `after_install` in `autods/hooks.py` is `autods.vehicle_sales.setup.after_install`, which calls `install_custom_fields` and `initialize_settings`.
- `autods/install.py` `before_tests` loads ERPNext setup masters (Customer Group, Territory, Item Group, UOM). It does not insert Role.

The names occur as permission strings and report role strings.

| File | Roles on the permission or report row |
|---|---|
| `autods/service/doctype/job_card/job_card.json` | System Manager (also delete), Service User, Service Manager |
| `autods/service/doctype/service_appointment/service_appointment.json` | Service User, Service Manager, System Manager |
| `autods/service/doctype/service_template/service_template.json` | Service Manager, System Manager |
| Service and spareparts report JSON | Service Manager, and the service reports below also include All |

On Job Card, the Service User row and the Service Manager row match: cancel, create, email, export, print, read, report, share, submit, write. Neither includes delete.

On Service Appointment, the Service User row and the Service Manager row match, and both include amend, cancel, create, delete, email, export, print, read, report, share, submit, and write.

A fresh install of this app does not receive these Role records from the app. A desk user can still create them by hand. This review did not open a site, so it cannot say whether a given site already has them.

Until a Role record exists, permission rows that name them do nothing. Creating the roles later, with the JSON left as it is, would grant the Job Card and Service Appointment rights already in those files, including submit and cancel. Service Appointment would also grant delete and amend. Vehicle Unit and Repair Order would stay closed to both roles.

## Permission gaps verified

### System Manager is the only row on both documents

`hooks.py` leaves `permission_query_conditions` and `has_permission` commented. This app sets no company, branch, or owner split.

### Repair Order submit flags are absent from the only row

The DocType is submittable. The System Manager row does not set submit, cancel, or amend. Any other role has no Repair Order permission row at all.

### `add_cost_to_vehicle_serial`

`autods/vehicle_sales/add_cost_to_vehicle_serial.py` defines `@frappe.whitelist()` with no `allow_guest`. The file contains no `has_permission` or `check_permission` call.

The function:

- reads Vehicle Unit with `frappe.db.get_value` (`name`, `code`, `item`, `warehouse`, `current_cost`)
- reads ``tabStock Ledger Entry`` and ``tabSerial and Batch Entry`` with SQL
- inserts and submits a Stock Reconciliation without `ignore_permissions`
- calls `frappe.db.set_value` on Stock Reconciliation Item

The amount is a caller argument. The read of Vehicle Unit and the stock ledger happens before the Stock Reconciliation insert. The insert uses the caller's Stock Reconciliation permission, because `ignore_permissions` is not set. The function does not check Vehicle Unit read, a service role, or an accounts role. When no stock row exists, the error text includes the serial and the warehouse.

Desk buttons call it:

- `autods/vehicle_sales/doctype/vehicle_unit/vehicle_unit.js`, "Add cost to inventory", when `code`, `item`, and `warehouse` are set
- `autods/service/doctype/job_card/job_card.js`, "Add installation cost to vehicle", when `vehicle_unit` is set and status is Completed

The Job Card button is the one on a DocType that names Service User. The client script does not check a role before showing it. The whitelist method remains callable apart from that button. A logged-in user who can create and submit Stock Reconciliation can post a new serial valuation without a Vehicle Unit permission row.

### Repair Order template save uses `ignore_permissions`

`RepairOrder.fetch_template_items` in `autods/service/doctype/repair_order/repair_order.py` calls `self.save(ignore_permissions=True)` when the document has a name. The module whitelist `fetch_template_items` loads the document with `frappe.get_doc` and does not call `check_permission("write")` in that function. `get_doc` enforces read. The only Repair Order read row today is System Manager, and that row already includes write. The `ignore_permissions` save is still in the file.

These Repair Order whitelists do call a permission check: `get_service_inspection_by_name`, `get_repair_order_inspection_names`, `get_job_card_service_selection`, `get_locked_charge_rows`, `get_job_card_plan_by_repair_order`, `get_service_templates_filtered` (Service Template read), `get_sales_invoice_payers`, and `make_sales_invoice` (Repair Order read and Sales Invoice create). `create_job_cards` in `autods/service/job_card_planning.py` checks Repair Order write and Job Card create.

`get_tax_rows_from_template` is whitelisted and has no permission call in the function. It returns rows from a Sales Taxes and Charges Template.

### Report role lists name roles the DocType does not

These service report JSON files set `ref_doctype` to Repair Order and list roles All, System Manager, and Service Manager:

- `open_repair_orders.json`
- `repair_order_aging.json`
- `repair_order_summary.json` (report name Service Repair Order Summary)
- `repair_orders_by_status.json`
- `revenue_by_repair_type.json`
- `top_customers_by_revenue.json`
- `cost_by_service_order_type.json`
- `labor_vs_parts_by_repair_type.json`

`parts_cost_by_bill_type.json` (`ref_doctype` Repair Order Charges) adds Stock Manager to that same set. The Repair Order DocType row does not include All, Service User, or Service Manager. This review did not run the reports.

### The two service role names are not split where they appear

On Job Card and on Service Appointment, Service User and Service Manager carry the same flags. Service Manager alone is named on Service Template. Neither role is named on Vehicle Unit or Repair Order.

## Philippine Data Privacy Act checklist

Republic Act No. 10173 (Data Privacy Act of 2012) is the statute. This table is a checklist against the repository. It is not a legal opinion, a compliance finding, or advice to Agilasoft or a dealer. The personal information controller and its counsel decide lawful basis, National Privacy Commission registration, and breach notice.

| Check | Question for the controller | What this repository shows |
|---|---|---|
| Inventory | Which fields can identify a person, or a vehicle tied to a person? | Vehicle Unit stores `customer` (Link to Customer), `plate_no`, `engine_number`, `chassis_number`, `purchase_price`, and `current_cost`. Repair Order stores `customer`, `service_advisor` (Link to Employee), `plate_no`, `vehicle_id_no`, `odometer`, `vehicle_engine_number`, `vehicle_chassis_number`, `insurance` and `insurance_company` (Link to Customer, filtered with `custom_is_insurance`), `insurance_claim_no`, and the `concerns` and `diagnostics` tables. Plate, engine, chassis, and vehicle id on the order are fetched from the unit. The Vehicle Unit Insurance tab has no fields under it. Customer name, address, phone, and email live on ERPNext Customer. This review did not reopen that DocType. |
| Sensitive personal information | Do these records hold government ID, health data, or other sensitive personal information as the Act uses that term? | These two DocTypes have no government-ID or birthdate field. Concerns and diagnostics are child tables. This file does not classify that text. |
| Lawful criterion and notice | Where are purpose, criterion, and the privacy notice recorded? | These DocTypes have no consent, purpose, or privacy-notice field. `hooks.py` does not set one. |
| Data subject rights | Can the site export or erase this data for a person? | `user_data_fields` in `autods/hooks.py` is still the commented Frappe template. N-8 stays gated, so this note does not fill that hook. The verified field names for a later declaration are ADR-P0R-009 in `docs/autods/DECISION_LOG.md`: Vehicle Unit `plate_no`, `engine_number`, `chassis_number`; Vehicle Sales Quote `contact_email` and `contact_mobile`; Repair Order and Repair Estimate have neither contact field; Service Appointment has `contact_mobile` only. Customer links include Vehicle Unit `customer`, quote `party_name`, and Repair Order `customer`. |
| Access control | Who can read, export, print, email, and share? | Both DocTypes grant those flags to System Manager only. No owner, company, or branch query condition is set. Both set `index_web_pages_for_search`. Guest is absent from both permission rows. |
| Sharing | Who else receives the record? | `email` and `share` are enabled for System Manager. This app has no processor or sharing register. |
| Retention | How long is the record kept, and who disposes of it? | These DocTypes have no retention field. `default_log_clearing_doctypes` in `hooks.py` is commented. Repair Order keeps `track_changes`, `track_seen`, and `track_views`. |
| Breach | Who notifies the National Privacy Commission and the data subject? | This app has no incident DocType and no breach runbook. Timing and content belong to the controller and counsel. |
| Accountability | Is a data protection officer named, and is a privacy impact assessment on file? | Neither is represented in this repository. |

## Limits

A site database can already contain Service User or Service Manager even though this app never inserts them. Report execution and a Repair Order submit were not run. The target table in `docs/project/ROLE_PERMISSION_MATRIX.md` is a later cycle. This note does not approve it.

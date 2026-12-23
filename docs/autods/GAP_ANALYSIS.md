# Gap analysis

Comparison of the repository at `b1dda31` with the twelve product areas. Codes are conceptual. Frappe module folders stay the five names in `autods/modules.txt` until a split is approved.

Classes: RETAIN, ENHANCE, REFACTOR, REPLACE, DEPRECATE, CREATE.

“Target” describes the intended boundary. It is not a built feature.

| Area | Code | What the repo contains | Target boundary | Class |
|---|---|---|---|---|
| Customer relationship | CRM | `autods/crm/lead.py`, `lead_image.py`, client scripts on Opportunity, Customer, Prospect. No campaign, assignment, or test-drive DocType. | ERPNext Lead, Opportunity, Customer, and Contact, plus dealership activities that those documents do not store. | ENHANCE |
| Vehicle sales | VSL | Vehicle Sales Quote, Vehicle Sales Order, Vehicle Delivery Note, Sales Invoice links, checklist child table. Quote requires a Vehicle Unit. Order types Sales, Fleet, Lease exist as a Select with no pricing engine behind them. Registration (ADR-034, ADR-037) links a Sold Vehicle Unit. The Sales Invoice link is the fee. There is no fee column and no LTO, OR, or CR label. | Allocated and unallocated quotes, controlled discount, and profit against the cost ledger. | ENHANCE |
| Vehicle inventory | VIN | Vehicle Sales Vehicle Unit (status, warehouse, cost). Stub Vehicle Unit in the AutoDS module. Identity `code` is filled from chassis on receive. | One unit record. Plate, engine, chassis, and a VIN field only after an approved rename of existing names. Warehouse is display and location, not a second quantity. | ENHANCE the sales DocType. DEPRECATE the stub. |
| Vehicle procurement | VPR | Vehicle Receiving, Purchase Order flags `is_vehicle_po` and `vehicle_receiving_status`, Purchase Receipt blocked for vehicle items. | One inventory posting per received unit, matched to ERPNext Purchase Invoice. Landed cost stays on the receiving document and the cost ledger. | ENHANCE |
| Service and workshop | SVC | Service Appointment, Repair Estimate, Repair Order, Job Card, Gate Pass, ShopFloor Schedule, inspections, templates, payer invoices. | Status values shared by the form and the reports. Approval as a server action. Parts issue that reaches a submitted Material Request or Stock Entry under a permission check. | ENHANCE |
| Parts | PRT | Parts Compatibility and reports. Parts Supersession master. Counter sale via ERPNext selling documents on the Spareparts workspace. | ERPNext Item, Bin, and Stock Entry remain the quantity system. Automotive data is compatibility, supersession, and the repair demand link. | RETAIN compatibility. ENHANCE supersession and demand. |
| Warranty and recall | WTY | Bill type Warranty on charge rows. Customer.`custom_is_warranty`. VINCheck fields for a notice. Warranty Claim (ADR-031) links a Sold Vehicle Unit, a Repair Order, and a Sales Invoice. No campaign or bulletin DocType. | Reimbursement through the Sales Invoice. Eligibility, approval, and recall when those fields are decided. | ENHANCE the claim. ENHANCE VINCheck only after the claim’s remaining data is specified. |
| Finance and insurance | FNI | Insurance Company and Pricing Strategy in Sales and Pricing. AutoDS Insurance and Financing Institution are two-field masters. Repair insurance party is a Customer. Financing (ADR-033, ADR-036) links a Vehicle Sales Order, a Financing Institution, and one Sales Invoice. No down payment, proceeds, or amortization column. | Approval, condition, or decline, and the policy, still on that Sales Invoice. No second receivable ledger. | ENHANCE the slice. REFACTOR the duplicate masters. |
| Used vehicle and trade-in | UVC | Trade In (ADR-032, ADR-035, ADR-154, ADR-157) links a Vehicle Sales Order and a different acquired Vehicle Unit, and stores odometer, condition, and encumbrance. Customer is optional and is the person selling the used vehicle. Journal Entry is optional. The desk types that journal. The Sales Invoice link and the Journal Entry link are the money. No allowance column. | Used-unit inventory intake. | ENHANCE the slice. |
| OEM / principal | OEM | Vehicle Make (code and description). Principal Target (ADR-041) links that make and an optional Sales Invoice. No quantity, incentive, or holdback column. | Make remains the brand key. Incentive and holdback stay on the Sales Invoice. | ENHANCE the slice. RETAIN Vehicle Make. |
| Customer experience | CEX | Customer Notice (ADR-038, ADR-039, ADR-040) names one Service Appointment or one Sales Invoice, queues one email on submit, and lists that sentence at `/customer-notice` for a Portal User. The address is not stored. `autods/public/customer_portal.html` stays unwired. `user_data_fields` stays commented. | Principal targets, when a field list exists. The HTML file is a mock, not the channel. | ENHANCE the notice. The mock file stays until a human decides to remove it. |
| Administration | ADM | Three settings singles plus Sales and Pricing Settings, numbering series, company account rows, patches, custom fields. No branch field. Service roles are not created by the app. | One administration story: company, brand, branch, warehouse, series, and roles, using ERPNext Company, Warehouse, and Branch. | ENHANCE |

## Cross-cutting gaps

| Topic | Evidence | Target | Class |
|---|---|---|---|
| Single vehicle identity | Two Vehicle Unit folders inside installed modules | One definition after an approved migrate | DEPRECATE the stub |
| Vehicle item flag versus Vehicle Item DocType | `setup.py` creates Item.`custom_vehicle_item`. DocType Vehicle Item still exists | Item flag is the operational switch | REFACTOR |
| Stock valuation helper | `add_cost_to_vehicle_serial.py` reads `tabStock Ledger Entry` | Cost changes go through Vehicle Cost Ledger and Journal Entry | REFACTOR |
| Repair status language | Repair Order Select versus `open_repair_orders.py` | One status list | ENHANCE |
| Parallel repair amount tables | `charges` drives totals and the invoice. `table_wlxj` and `insurance_bills` are still calculated | One charge table | DEPRECATE the legacy tables after an approved data check |
| Unregistered patch files | Four modules under `autods/patches/` were not listed in `patches.txt` | Removed. Nothing imported them. `patches.txt` is unchanged. See [MIGRATION_PLAN.md](MIGRATION_PLAN.md) | Done for those four files |
| Permissions | System Manager on Vehicle Unit and most masters. Service User has no Role document in the app | Matrix in [ROLE_PERMISSION_MATRIX.md](ROLE_PERMISSION_MATRIX.md), applied only after approval | ENHANCE |
| Privacy export | `user_data_fields` commented in `hooks.py` | Declared fields for plate, chassis, engine, and contact data | CREATE the hook content after approval |
| Version pin | CI `bench init` has no ref | Named Frappe and ERPNext branches | ENHANCE |
| Workflows and print formats | No JSON of those types | ERPNext print formats and Workflow only where a process needs a controlled state | CREATE when a process is specified |
| Multi-branch | No branch field found on Vehicle Sales Quote, Order, Receiving, or Delivery | ERPNext Branch on operational documents | CREATE the field when administration specifies it |
| Multi-company and multi-warehouse | `company` on transactions. Warehouse on the unit, receiving, and charge rows. Company settings child table | Keep that shape | RETAIN |

## Explicitly not a gap to fill with a new engine

General ledger, stock ledger, and customer receivable stay in ERPNext. The gap is wiring and one posting per economic event, not a replacement ledger.

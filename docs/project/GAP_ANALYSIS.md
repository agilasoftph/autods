# Gap analysis

Comparison of this repository with the twelve product areas. "Present" means a DocType or controller exists and is on a real path. It does not mean the area is operationally complete.

| Product area | Present now | Missing for the target | Class |
|---|---|---|---|
| Automotive CRM | ERPNext Lead, Opportunity, Customer, Prospect, plus quote shortcuts and a contact fix | Test drive, assignment, campaigns, follow-up rules, funnel measures | ENHANCE ERPNext CRM |
| Vehicle Sales | Quote, order, reservation-on-submit, delivery, invoice link, checklist | Quote without a unit, discount approval, commission, PDI as its own record, release authorization, LTO and OR/CR, fleet pricing rules | ENHANCE |
| Vehicle Inventory | Vehicle Unit status, warehouse, make/model/variant/edition, cost ledger | Separate inventory, ownership, reservation, and condition; VIN distinct from chassis; stock aging; reconciliation to a physical count; demo and test-drive flags | ENHANCE |
| Vehicle Procurement | Purchase Order flag, Vehicle Receiving, freight and other landed cost fields, optional Journal Entry | Demand plan, manufacturer allocation, shipment, discrepancy, supplier invoice match, ERPNext Landed Cost Voucher | ENHANCE |
| Service and Workshop | Appointment, estimate, repair order, job card, bay schedule, gate pass, inspections, payer invoices | Approval workflow, repair-order lifecycle statuses that match reports, submitted parts issue, quality and road-test records, advisor and technician desks | ENHANCE |
| Parts and Accessories | Compatibility, supersession master, ERPNext stock and selling links, repair-order demand report | Kits, alternate numbers as a maintained chain, reservation, backorder, min/max, count, profitability | ENHANCE |
| Warranty and Recall | Charge line and Customer flagged warranty; inspection type "Warranty Claim" | Coverage rules, claim, submission, rejection, parts return, reimbursement, recall, bulletin | CREATE |
| Finance and Insurance | Financing Institution and Insurance masters; repair-order insurance Customer; Sales and Pricing Insurance Company | Application, approval, proceeds, chattel mortgage, insurance policy, renewal, claim, commissions, distinct receivables | CREATE the transactions; REFACTOR the masters |
| Used Vehicles and Trade-In | Nothing | Appraisal, approval, acquisition, reconditioning, consignment, certified program, ownership history | CREATE |
| Principal Management | Make as a code | Agreement, targets, allocation, retail delivery report, incentives, scorecard, audit, integration settings | CREATE |
| Customer Experience | Nothing beyond ERPNext communication | Survey, CSI, NPS, complaint, loyalty, reminders, portal, booking | CREATE |
| Automotive Administration | Three settings singles, company settings, numbering series, custom fields, accounting dimensions | One settings home, branch, approval thresholds, notification templates, import utilities, role bundles | ENHANCE |

## Cross-cutting gaps

| Concern | Current | Target |
|---|---|---|
| Companies | Company on sales and service documents; GL accounts per company | Keep |
| Branches | No branch field on the vehicle sale | Branch on operational documents, using ERPNext Branch |
| Brands | Vehicle Make | Brand as a dealership commercial concept only if Make is not enough. Do not add a second make master |
| Warehouses | Link on the unit and stock documents | Stockyard and showroom as Warehouses or a location type, not a new inventory balance |
| Multi-currency and tax | ERPNext currency and tax templates | Keep. No hardcoded VAT |
| Audit | `track_changes` on some documents. No application audit of permission bypasses | Standard Version plus a reviewed list of `ignore_permissions` |
| Privacy | `user_data_fields` commented out | Customer, lead, and vehicle plate fields declared for export and deletion |
| Analytics | Script reports, several of which used the legacy delivery link | KPI definitions in `MODULE_SPECIFICATIONS.md`, each with a source document |

## Duplication to stop

| Duplicate | Keep | Stop extending |
|---|---|---|
| Vehicle Unit | Vehicle Sales | AutoDS stub |
| Vehicle catalog | Item with `custom_vehicle_item` | Vehicle Item DocType |
| Insurance party | One master, decided in Phase 2 | Insurance, Insurance Company, and Customer flag together |
| Repair billing lines | Repair Order Charges | RO Customer Bill, RO Insurance Bill, legacy service and parts tables |
| Vehicle delivery | Vehicle Delivery Note | Standard Delivery Note for vehicle items |
| Vehicle receipt | Vehicle Receiving | Purchase Receipt for vehicle items |

## What not to rebuild

Customer, Supplier, Contact, Address, Item, Item Group, Warehouse, Company, Branch, Cost Center, Quotation (parts and service retail), Sales Order, Delivery Note, Sales Invoice, Purchase Order, Purchase Receipt, Purchase Invoice, Stock Entry, Payment Entry, Journal Entry, Landed Cost Voucher, and the general ledger stay in ERPNext. AutoDS links to them.

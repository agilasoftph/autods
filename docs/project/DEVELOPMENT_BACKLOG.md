# Development backlog

Ordered for the next cycles. Priority is the Chairperson's. "Approval" means a human yes before the work, because it drops data or changes who can post.

## Now, and already in this cycle

| ID | Item | Acceptance |
|---|---|---|
| P0-1 | Record the assessment and decisions | The files in `docs/project/` match the code paths they name |
| P0-2 | Sales reports include Vehicle Delivery Note | Query joins `tabVehicle Delivery Note` and still selects legacy `delivery_note` |
| P0-3 | Billing status uses `Sales Invoice.vehicle_sales_order` | SQL does not reference `tabSales Invoice Item` |
| P0-4 | Vehicle Sales navigation opens AutoDS transactions | Sidebar and workspace shortcuts do not link Quotation, Sales Order, Delivery Note, or Purchase Receipt |
| P0-5 | Register Sales and Pricing | `modules.txt` contains the module |
| P0-6 | Service Appointment includes System Manager | Permission row present |
| P0-7 | Council notes describe the real sale | `design.md` and the panel skill do not say a standard Delivery Note marks the unit Sold |
| P0-8 | Settings DocTypes use `issingle` | Vehicle Sales Settings, Spareparts Settings, and Sales and Pricing Settings import as Single |

## Next, without a destructive migrate

| ID | Item | Owner | Acceptance |
|---|---|---|---|
| N-1 | Quote allowed without a Vehicle Unit, with a clear "unallocated" state | Sales | A quote saves with no unit. An order still requires one before reserve |
| N-2 | Delivery cancel restores Available when no submitted order remains | Sales | Unit status after cancel matches the remaining submitted order |
| N-3 | Done. Repair Order status is Draft, Submitted, Completed, or Cancelled. Open Repair Orders offers blank, Draft, and Submitted | Service | Open Repair Orders no longer filters statuses the Select does not contain |
| N-4 | Estimate Approved is set only by an explicit server method | Service | A user without the role cannot set Approved by editing the Select |
| N-5 | Done. Job Card submits the Material Request when the user may submit it, and tells them to submit the draft when they may not | Parts | A submitted job card can issue parts without the hidden `job_card_item` manufacturing check |
| N-6 | Stop using header totals from RO Customer Bill when the invoice uses charges | Finance | Customer, insurance, and warranty header totals equal the charge lines |
| N-7 | Permission checks on the vehicle sales mappers | Security | A user who cannot read the quote cannot call `make_sales_order` |
| N-8 | Declare `user_data_fields` for customer and vehicle identifiers | Security | Hooks list the DocTypes and the personal fields |
| N-9 | Pin Frappe and ERPNext in CI | DevOps | The workflow names the branches the site actually runs |
| N-10 | Vehicle profit report: invoice minus COGS cost-ledger rows | Finance | One row per delivered unit, company and date filters, ties to the invoice and the ledger |
| N-11 | Receiving does not post inventory if a Purchase Invoice will also post it | Finance | One debit to vehicle inventory per received unit, documented |
| N-12 | Lead form calls `make_from_lead` | CRM | The same quote dialog Opportunity already has |

## Needs approval before code

| ID | Item | Why approval |
|---|---|---|
| A-1 | Delete `autods/autods/doctype/vehicle_unit` | Migrate can change the Vehicle Unit schema |
| A-2 | Drop legacy repair child tables | Tables may hold amounts |
| A-3 | Split VIN from chassis and from `code` | Existing names are the chassis on received units |
| A-4 | Apply the target role matrix | Users can lose submit rights |
| A-5 | Change Repair Order series off `GR` | Existing numbers stay. Only the policy changes, but sites may depend on the prefix |

## Later phases

Warranty claim, financing application, insurance policy, trade-in appraisal, principal target, customer survey, and portal pages. Each starts as a process update in `BUSINESS_PROCESS_FLOWS.md` before a DocType.

# Project status

**Cycle:** Phase 0 assessment  
**Date:** 9 December 2026 (Asia/Manila)  
**Branch:** `cursor/phase-0-assessment-c123`  
**Base:** `develop` at `86bf3d4`

## Executive summary

AutoDS is a Frappe app with a real vehicle sale and a real workshop, not an empty shell. The sale runs through Vehicle Sales Quote, Vehicle Sales Order, Vehicle Receiving, Vehicle Delivery Note, and Sales Invoice. The workshop runs through Service Appointment, Repair Estimate, Repair Order, Job Card, and Gate Pass. Parts quantity stays in ERPNext. The general ledger stays in ERPNext.

The app is not yet the twelve-area dealership platform. Warranty claims, financing applications, trade-in, principal targets, and the customer portal are absent. Two files define Vehicle Unit. Several reports and the council's own notes still described a standard Delivery Note and serial number, which the validators reject. Permissions put almost every master on System Manager.

This cycle records that assessment, locks the architecture for later sessions, and applies corrections that do not drop data: report queries, billing-status SQL, sales navigation, the Sales and Pricing module, the Service Appointment permission, the Single flag on three settings, and the council's description of the sale.

Phase 0 is accepted as an assessment. It is not UAT ready and not production ready. Critical and high financial and permission defects remain open in `QUALITY_CONTROL_REGISTER.md`.

## Agent findings

| Agent | Findings | Actions taken | Status |
|---|---|---|---|
| Chairperson | One architecture: extend ERPNext, one Vehicle Unit, no second ledger | Decisions ADR-001 through ADR-012 | Accepted for Phase 0 |
| Business process | Sale and workshop lifecycles exist. Registration, test drive, trade-in, warranty claim, and F&I application do not | Written into `BUSINESS_PROCESS_FLOWS.md` and the gap table | Assessment complete |
| Experience | Vehicle Sales links opened documents the sale is blocked from using. Seventeen role desks are not built | Shortcuts and sidebar retargeted. Desk list left as a standard, not empty workspaces | Navigation corrected. Desks not built |
| Architect | 95 DocTypes, duplicate Vehicle Unit, Sales and Pricing not installed, `is_single` on three settings | Dictionary, data model, module registration, `issingle` key | Stub deletion not approved |
| Backend | Billing SQL used ERPNext `sales_order`. Reports joined the legacy delivery | Query helpers and unit tests | Site suite not run |
| Frontend | Workspace content shortcut names lagged the documents | Labels and content updated together | Not checked in a browser |
| Finance | Cost ledger plus optional Journal Entry. Purchase Invoice and Payment Entry are not tied in. Repair totals can diverge from the invoice | Documented. No posting change | Open, high |
| Quality | Four pure tests passed. Integration suite not executed. High defects remain | Register updated with counts | Phase 0 only |
| Security | System Manager dominates. Mappers skip `has_permission`. Privacy hook is commented out | System Manager added on Service Appointment only | Matrix not applied |
| DevOps | CI does not pin Frappe or ERPNext. `pyproject` comments 15.x. Patches comment links v14 | Recorded as R-06 | Unpinned |
| Documentation | Old flow document and the panel skill contradicted the code | Banner, skill, `AGENTS.md`, this folder | Living set started |

## Module progress

| Module | Current state | Target state | Completed work | Remaining work |
|---|---|---|---|---|
| CRM | ERPNext plus quote shortcuts | Assignment, test drive, measures | Lead mapper kept | N-12 and the CRM gaps |
| Vehicle Sales | Quote through delivery and invoice | Allocated sale with registration and profit | Reports, billing query, navigation | N-1, N-2, N-10, permissions |
| Vehicle Inventory | Unit status and cost | Separate ownership, condition, VIN | Identity documented | A-3 when approved |
| Vehicle Procurement | Receiving and a journal | One inventory posting and supplier invoice | Documented the double-debit risk | R-02 |
| Service | Appointment through gate pass | Statuses, approval, parts issue | System Manager on appointments. Material Request submit from the Job Card when permitted | N-3, N-4, QC-02 |
| Parts | Compatibility and ERPNext stock | Kits, backorder, min/max | None this cycle | Phase 1 reports only |
| Warranty | A bill type | A claim tied to the repair and the invoice | None | Phase 2 |
| Finance and insurance | Unused masters and Customer flags | Applications and distinct receivables | Module can now install | Do not add DocTypes yet |
| Used vehicles | Absent | Same Vehicle Unit, extra acquisition facts | None | Phase 2 |
| Principal | Vehicle Make only | Targets and incentives as ERPNext postings | None | Phase 2 |
| Customer experience | Absent | Notifications, then a portal | None | Phase 2 and 3 |
| Administration | Settings and series | Branch, thresholds, privacy fields | `issingle` corrected | N-8, N-9 |

## Architecture decisions

Recorded in `DECISION_LOG.md`. The ones that constrain the next cycle: ERPNext posts the money, Vehicle Sales Vehicle Unit is the only identity, the stub stays until a copied-site migration is approved, and the twelve areas do not become twelve Frappe modules.

## Quality control results

See `QUALITY_CONTROL_REGISTER.md`. Four unit tests passed. Zero failed. The Frappe suite did not run. High defects QC-01, QC-02, and QC-03 are pre-existing and unresolved.

## Risk and blocker register

See `RISK_REGISTER.md`. The blocker for a production claim is the combination of the duplicate Vehicle Unit, the unsettled inventory posting, repair totals that do not match the invoice, and permissions that do not match the desks.

## Repository changes

Created: `docs/project/*`, `AGENTS.md`, `.cursor/rules/autods-architecture.mdc`, `autods/vehicle_sales/sales_reporting.py`, `autods/vehicle_sales/test_sales_reporting.py`.

Modified: the three sales reports, Vehicle Sales Order billing, both vehicle sales navigation files, `modules.txt`, Service Appointment permissions, three settings JSON files, the legacy Vehicle Unit controller comment, the superseded flow banner, the council rule, the design agent, the panel instructions, and the panel domain skill. README links to the status page.

Not deleted: the stub Vehicle Unit, legacy repair child tables, or `docs/vehicle-sales-quotation-to-delivery-flow.md`.

## Next development cycle

1. N-9 pin the Frappe and ERPNext versions the site uses. DevOps. Acceptance: CI names those branches.
2. N-6 make repair header totals equal the charge lines the invoice uses. Finance and backend. Acceptance: customer, insurance, and warranty totals match a fixture invoice.
3. N-2 fix delivery cancel status. Backend. Acceptance: a unit with no remaining submitted order returns to Available.
4. N-7 permission checks on the sales mappers. Security. Acceptance: a user without read on the quote gets a permission error.
5. Do not start A-1, A-2, or A-3 without approval.

Dependencies: N-6 before any warranty billing work. N-9 before trusting CI for Phase 1. The role matrix stays unapplied until security review on a site.

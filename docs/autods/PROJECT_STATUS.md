# Project status

**Cycle:** Phase 0 assessment and architectural redesign.  
**Date:** 9 December 2026 (Asia/Manila).  
**Branch:** `cursor/phase-0-architecture-assessment-c160`.  
**Base:** `origin/develop` at `b1dda31`.  
**Code changes:** none.

## Executive summary

AutoDS on `develop` is a Frappe app with a working vehicle-sale chain and a working workshop chain, both posted through ERPNext. The sale uses Vehicle Sales Quote, Vehicle Sales Order, Vehicle Receiving, Vehicle Delivery Note, Vehicle Cost Ledger, and Sales Invoice. The workshop uses Service Appointment, Repair Estimate, Repair Order, Job Card, Gate Pass, and ShopFloor Schedule. Parts quantity stays on ERPNext Item and stock. There are 95 DocTypes in five modules.

The twelve product areas are not all present. Warranty claim, trade-in, financing application, principal targets, registration, and a routed customer channel were not found. Two folders define Vehicle Unit. Four patch files are not registered. Service roles are named and not created. CI pins Frappe and ERPNext to `version-16`, the branches for the Frappe Cloud v16 site the owner named. No site URL and no patch build were given.

This cycle writes that assessment to `docs/autods/` and leaves behavior unchanged. `AGENTS.md` and the always-apply rule cite this folder. ADR-001 through ADR-012 remain in `docs/project/DECISION_LOG.md`.

Phase 0 here is documentation. It is not UAT and not production readiness.

## Agent findings

| Agent | Findings | Actions this cycle | Status |
|---|---|---|---|
| Chairperson | One architecture: extend ERPNext, one Vehicle Unit, assessment-only PR. | Wrote this folder. Did not retarget the rule in that pull request. | Accepted. Cited set is `docs/autods/` (ADR-P0R-010). |
| Business process | Sale and workshop flows exist in controllers. Registration, test drive, trade-in, claim, and F&I application do not. | [BUSINESS_PROCESS_FLOWS.md](BUSINESS_PROCESS_FLOWS.md) | Assessment complete |
| Experience | Vehicle Sales links open the AutoDS documents. Repair status lists disagree. Portal HTML is unwired. | [UX_DESIGN_STANDARDS.md](UX_DESIGN_STANDARDS.md) | Not checked in a browser |
| Architect | 95 DocTypes. Stub Vehicle Unit. Chassis stored as `code`. No branch field. | Dictionary and data model | Stub deletion not approved |
| Backend | Hooks, whitelists, and four unregistered patches inventoried. Delivery cancel sets Reserved. | No code edit | Open under B-03 and B-12 |
| Frontend | `doctype_js` and three workspaces read from files. | No UI edit | Not browser-verified |
| Finance | Journal on receive and delivery. Invoice uses `charges`. Stock-ledger helper still present. Purchase Invoice and Payment Entry are not hooked. | [FINANCIAL_INTEGRATION.md](FINANCIAL_INTEGRATION.md) | Open under B-06 |
| Quality | Assertion-bearing files exist. Empty scaffolds exist. | Register states tests were not run | No result to certify |
| Security | System Manager dominates. Service roles undefined in-repo. Privacy hook commented. Cost whitelist has no permission call. | Matrix recorded, not applied | Open under B-04, B-09, B-10 |
| DevOps | CI pins Frappe `version-16` and ERPNext `version-16`. The server job uses Python 3.14. The patch comment still cites Frappe v14 docs. | `.github/workflows/ci.yml` | Recorded under B-02 |
| Documentation | `docs/autods/` is the rule-cited set. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`. | Decision log records the choice | B-01 accepted in ADR-P0R-010 |

## Module progress

“Completed” means a document or controller exists and was read. It does not mean tested or accepted for go-live. Remaining work is the backlog or a later phase, not a percentage.

| Module | Current state | Target state | Completed work (in the repo, not this PR) | Remaining work |
|---|---|---|---|---|
| CRM | Lead, Opportunity, Customer, Prospect hooks and quote mappers | Activities such as test drive | Hooks and mappers present | Phase 2 processes. Not started. |
| VSL Vehicle Sales | Quote through delivery, Sales Invoice, and Registration (ADR-034, ADR-037, ADR-044, ADR-155). filing_date, filed_by (User), receipt_number, and certificate_number are already optional. | Unallocated quote, profit | Sales Invoice link. No fee column. LTO, OR, and CR are not labels, links, or statuses. | Phase 2 slice started. Paper release is paper_release_date on Registration. financing and vehicle_delivery_note are links on Registration. temporary_authority, security_interest, and compulsory_cover are optional. B-12 stays for the unallocated quote. |
| VIN Vehicle Inventory | Vehicle Sales Vehicle Unit plus a stub | One identity | Sales DocType and cost rollup | Stub stays until a rehearsed migrate |
| VPR Procurement | Receiving, PO flag, optional journal | One inventory debit matched to the supplier invoice | Receiving controller | B-06 |
| SVC Service | Appointment through gate pass and payer invoice | Shared status list, explicit parts issue | Workshop DocTypes and `repair_order_invoice.py` | B-07, B-11, QC-06 |
| PRT Parts | Compatibility engine, supersession master, ERPNext stock | Kits and reorder only if ERPNext is insufficient | Compatibility module and reports | No new DocType on this backlog |
| WTY Warranty | Bill type and Customer flag. VINCheck shell. Warranty Claim slice (ADR-031) | Recall on that claim | Payer invoice path. Claim links the sold unit, the repair order, and the Sales Invoice | Phase 2 slice started. Failure date, coverage, campaign, failed-part return, and principal decision live on Repair Order. Recall stays open. |
| FNI Finance and insurance | Financing (ADR-033, ADR-036, ADR-043, ADR-155) links the order and a Financing Institution. decision is an optional Select: blank, Approval, Condition, or Decline. It is not document status. policy is an optional link to Insurance. security_interest is optional text. | | One Sales Invoice link. Down payment, proceeds, amortization, premium, and an ERPNext loan tool stay off the document. Document status stays Draft, then Submitted. | Phase 2 slice started. |
| UVC Used / trade-in | Trade In (ADR-032, ADR-035, ADR-154, ADR-157) links the sale and a second unit, with odometer, condition, and encumbrance, an optional Customer, and an optional Journal Entry | Used-unit inventory intake | Sales Invoice link and Journal Entry link. No allowance amount on the trade-in | Phase 2 slice started. Customer is the person selling the used vehicle. The desk types the allowance Journal Entry. Incoming registration is incoming_registration on Trade In. The transfer document is transfer_document on Trade In. |
| OEM Principal | Principal Target (ADR-041, ADR-042) links Vehicle Make and an optional Sales Invoice. quantity is an optional Int, zero or more when set, blank allowed. ADR-060 adds the Principal Management module, icon, and 12-column workspace that link those two records. ADR-110 adds Principal Settings. Brand is the desk icon name. ADR-114 adds the dealer connection, Principal Order, advisories, coverage, catalog staging, and sync log. ADR-117 adds the principal export API and webhook. ADR-118 posts that webhook on claim submit and hourly Auto Sync. | | There is a quantity column. Incentive and holdback stay on the Sales Invoice. No amount on the module. No dock button. | Phase 3 slice started. Bench tests were not run. |
| CEX Customer experience | Customer Notice (ADR-038, ADR-039, ADR-040) queues one email and lists it at `/customer-notice` for a Portal User. Static `customer_portal.html` stays unwired. | | No amount. The address is not stored. | Phase 3 slice started. |
| ADM Administration | Settings, series, company rows, dimensions | Branch, roles, privacy fields | Settings JSON and `setup.py`. Framework branch recorded as Frappe Cloud v16 | B-04, B-09 |

## Architecture decisions

Recorded in [DECISION_LOG.md](DECISION_LOG.md). Constraints for the next cycle: ERPNext posts the money, Vehicle Sales Vehicle Unit is the identity to extend, the stub stays, the twelve areas are not twelve Frappe modules, and agents cite this folder. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`.

## Quality control

No features were tested, because this cycle is assessment-only. See [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md). QC-01 through QC-11 are open observations from reading code.

## Risk and blockers

See [RISK_REGISTER.md](RISK_REGISTER.md). Production is blocked by the duplicate Vehicle Unit (R-01), unsettled inventory posting (R-02), the stock-ledger helper (R-03), and repair status disagreement (R-05). B-02 records the framework branches as Frappe Cloud v16 / `version-16`.

## Repository changes

Created: `docs/autods/*.md` listed in [RELEASE_NOTES.md](RELEASE_NOTES.md).

Updated: `AGENTS.md` (additive pointer only), `README.md` (one pointer), `.cursor/rules/autods-docs-location.mdc` (not always applied, does not override the architecture rule).

Not modified: DocTypes, controllers, `hooks.py`, `patches.txt`, `docs/project/`, `.cursor/rules/autods-architecture.mdc`, `.cursor/rules/autods-council.mdc`.

Not deleted: stub Vehicle Unit, legacy repair children, portal HTML, or the older flow document.

## Next development cycle

Prioritized tasks, all waiting on a human before any breaking edit:

1. **B-01** Accepted in ADR-P0R-010. Agents cite `docs/autods/`. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`.
2. **B-02** DevOps. The site owner named Frappe Cloud v16. CI pins Frappe `version-16` and ERPNext `version-16`. No site URL and no patch build. Acceptance met in ADR-P0R-008: the branches are in the decision log and the workflow names them.
3. **B-04** Security. Confirm Service User and Service Manager exist on the site. Depends on the site. Acceptance: recorded role names. Do not apply the full matrix in that change.
4. **B-03** Backend. Keep or drop the four unregistered patches. Depends on B-02 if the decision is validated by a migrate. Acceptance: a line per patch in the migration plan.
5. **B-06** Finance. Write the single inventory-debit case and the fate of `add_cost_to_vehicle_serial`. Depends on B-02 for a scratch site if they want a posting experiment. Acceptance: the case is ADR-019 and ADR-020.
6. **B-11** and **B-12** Service, QA, and backend. Approve the repair status list and the delivery-cancel rule. Depend on B-01 only for where the rule is written. Acceptance: the list and the rule, then a later PR.

Do not start Phase 2 DocTypes from this status page.

# Project charter

**Product:** AutoDS  
**Publisher in the repository:** Agilasoft Technologies Inc. (`autods/hooks.py`)  
**Mandate owner:** Agilasoft Cloud Technologies Inc.  
**Date:** 9 December 2026 (Asia/Manila)  
**Phase:** 0 — assessment and architectural baseline

## Purpose

AutoDS is the dealership operating layer on Frappe and ERPNext. It covers the vehicle the dealership buys, stocks, sells, finances, services, warranties, and eventually trades in. ERPNext remains the system of record for customers, suppliers, items, stock, and the general ledger.

## Outcome

A dealership can run new-vehicle sales and aftersales on one vehicle record, with branch and company separation, without a second accounting engine. Philippine registration, tax, and data-privacy practice are configuration, not hardcoded rules. The same configuration can serve another jurisdiction.

## Scope of this charter

In scope:

- The Frappe app in this repository
- Integration with the installed ERPNext documents through hooks, custom fields, and supported controllers
- Role-based desks for sales, inventory, service, parts, warranty, finance and insurance, and administration

Out of scope until a later approved phase:

- A replacement general ledger
- Direct edits to Frappe or ERPNext core
- Unapproved manufacturer, bank, insurer, or government API connections
- Deleting the legacy Vehicle Unit folder or rewriting submitted financial documents

## Principles

1. One vehicle identity. Ownership, location, and transactions change around it.
2. Extend ERPNext. Create an AutoDS DocType only when an ERPNext document cannot represent the requirement.
3. Money moves through ERPNext documents. Vehicle Cost Ledger explains vehicle cost. It does not replace the general ledger.
4. Manufacturer differences are settings, not branches of code.
5. Server-side validation and permissions are mandatory. Client scripts are not the control.
6. No feature is complete because a controller runs. Quality, security, and finance acceptance are separate.

## Governance

The twelve specialist roles in `AGENT_ROLES.md` review each cycle. The Chairperson accepts or rejects the cycle. Conflicts are resolved in `DECISION_LOG.md` using business value, maintainability, user experience, security, and implementation risk.

Destructive schema changes, production data changes, and irreversible migrations require explicit human approval. This charter does not grant that approval.

## Success for Phase 0

Phase 0 is accepted when the repository contains this documentation set, the architecture decisions are recorded, and only reversible corrections that match those decisions are in the working branch. Phase 0 is not production readiness for the twelve product areas.

## Document index

| Document | Role |
|---|---|
| `AGENT_ROLES.md` | Who reviews what |
| `CURRENT_STATE_ASSESSMENT.md` | What the repository contains |
| `GAP_ANALYSIS.md` | Current product against the twelve areas |
| `TARGET_ARCHITECTURE.md` | Decisions that bind later phases |
| `MODULE_SPECIFICATIONS.md` | Intended behavior of each area |
| `BUSINESS_PROCESS_FLOWS.md` | Lifecycles as implemented and as targeted |
| `DATA_MODEL.md` | Entities and ownership |
| `DOCTYPE_DICTIONARY.md` | Every DocType JSON |
| `UX_DESIGN_STANDARDS.md` | Desk standards |
| `ROLE_PERMISSION_MATRIX.md` | Current permissions and the target matrix |
| `FINANCIAL_INTEGRATION.md` | How money is posted today |
| `API_SPECIFICATIONS.md` | Whitelisted methods that exist |
| `MIGRATION_PLAN.md` | How later schema changes will move |
| `DEVELOPMENT_ROADMAP.md` | Phases 0 through 4 |
| `DEVELOPMENT_BACKLOG.md` | Ordered work |
| `TEST_PLAN.md` | How a feature is accepted |
| `QUALITY_CONTROL_REGISTER.md` | Evidence from this cycle |
| `RISK_REGISTER.md` | Open risks |
| `RELEASE_NOTES.md` | What this cycle changed |
| `PROJECT_STATUS.md` | Chairperson status |
| `DECISION_LOG.md` | Accepted decisions |

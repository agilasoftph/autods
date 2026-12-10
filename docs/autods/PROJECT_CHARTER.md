# Project charter

**Product:** AutoDS, the Frappe application for Agilasoft dealership operations.  
**Publisher:** Agilasoft Technologies Inc. (`app_publisher` in `autods/hooks.py`). License: MIT.  
**Cycle:** Phase 0 reassessment. 9 December 2026 (Asia/Manila).  
**Tree:** `origin/develop` at `b1dda31`.

## Purpose

Give a Philippine dealership one operational system for the vehicle and the customer, on top of ERPNext. Company, brand, branch, and warehouse stay separable. Another country uses the same app by changing Company, currency, tax templates, and print headings.

## APEX

| Principle | Meaning for AutoDS |
|---|---|
| Altitude | Decisions sit above a single screen. A change names the product area, the ERPNext document it extends, and the vehicle it touches. |
| Precision | Vehicle identity, money, and stock each have one writer. Names in the desk match the DocType that accepts the transaction. |
| Endurance | Migrate stays repeatable. Patches are listed in `autods/patches.txt`. A DocType is removed only after a copied-site rehearsal is approved. |
| eXcellence | A feature is complete when its acceptance notes are met and the result is written in [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md). An empty test class is not a pass. |

## Outcome this program is aimed at

A dealership runs the new-vehicle sale and the workshop against one Vehicle Unit, with sales, parts, and warranty amounts posted through ERPNext Sales Invoice, Payment Entry, Journal Entry, Stock Entry, and the buying documents. Registration, tax, and privacy practice are configuration and declared personal-data fields.

That outcome is the target. This charter does not mark it achieved.

## Scope of Phase 0

Phase 0 records the assessment, the target architecture, and the gated backlog. It adds no DocType, changes no controller, and runs no migrate.

In scope for this pull request: the files in `docs/autods/`, an additive note in `AGENTS.md`, and a non-applied rule proposal.

Out of scope: feature code, data repair, deleting the stub Vehicle Unit, retargeting `.cursor/rules/autods-architecture.mdc`.

## Product boundaries

Frappe modules in `autods/modules.txt`:

- AutoDS
- Vehicle Sales
- Service
- Spareparts
- Sales and Pricing

The twelve product areas (CRM, VSL, VIN, VPR, SVC, PRT, WTY, FNI, UVC, OEM, CEX, ADM) are specifications inside those modules. A folder split is a later decision. See [TARGET_ARCHITECTURE.md](TARGET_ARCHITECTURE.md).

ERPNext keeps Customer, Supplier, Item, Warehouse, Company, Serial No for parts, stock, buying, selling, and accounts. AutoDS adds the vehicle record and the dealership transactions those documents do not express.

## Governance

Feature work follows the 16 stages in [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). Defects use Critical, High, Medium, Low, and Enhancement, defined in [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md).

Phases:

| Phase | Intent | This repository |
|---|---|---|
| 0 | Assessment and architecture | This folder. Prior notes also exist in `docs/project/` from commit `b1dda31`. |
| 1 | Core operations: sale, unit, receiving, workshop invoice, parts issue | Specified. Not started by this pull request. |
| 2 | Complete operations: warranty claim, finance application, trade-in, principal, registration | Warranty Claim is ADR-031. Trade In is ADR-032 and ADR-035. Financing is ADR-033 and ADR-036. Registration is ADR-034 and ADR-037. Principal still has no DocType. |
| 3 | Digital: notifications and a customer channel | Customer Notice is ADR-038. ADR-039 queues the email. ADR-040 is the route `/customer-notice` for a Portal User. The static HTML file stays unwired. Principal still has no DocType. |
| 4 | Intelligent: decode, suggest, forecast | VINCheck is a field shell. No model or job was found. |

## Acceptance of Phase 0

Phase 0 is accepted for this pull request when a reviewer can open every file named in the assignment, trace a cited DocType to a path in [DOCTYPE_DICTIONARY.md](DOCTYPE_DICTIONARY.md), and see that no application controller changed.

Phase 0 is not user-acceptance of the sale or the workshop, and it is not production readiness.

## Owners

The Chairperson holds the decision log. Specialist findings are in [AGENT_ROLES.md](AGENT_ROLES.md). Implementation waits for [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md) items that a human has approved.

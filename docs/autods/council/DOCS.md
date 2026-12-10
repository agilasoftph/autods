# Documentation location

**Date:** 9 December 2026 (Asia/Manila).

Council notes start here. This file records where the living documents are and which set the cursor rules cite.

## Living documents

The living Phase 0 documents are in `docs/autods/`. `docs/project/` remains because ADR-001 through ADR-012 were not moved.

| Folder | What it holds |
|---|---|
| `docs/project/` | The earlier Phase 0 set on `develop` (`b1dda31`, “Record the AutoDS Phase 0 assessment and align the vehicle sale path”). Decisions ADR-001 through ADR-012 are in `docs/project/DECISION_LOG.md`. That file stays here. |
| `docs/autods/` | The cited set. It started as the later file-by-file reassessment (`4478ede`, “Record an independent Phase 0 reassessment under docs/autods”). It records the patch files missing from `patches.txt`, the service-role gap, and the charge totals. Decisions ADR-P0R-001 through ADR-P0R-010 are in `docs/autods/DECISION_LOG.md`. |

`docs/autods/` is the set agents read. ADR-P0R-001 proposed that choice. ADR-P0R-010 applies it. Where a later note disagrees with ADR-001 through ADR-012, follow the code and `docs/project/DECISION_LOG.md`.

Pages in `docs/` outside those folders are older notes: `docs/vehicle-sales-quotation-to-delivery-flow.md` (an earlier standard-document flow; the current flow is `docs/autods/BUSINESS_PROCESS_FLOWS.md`), `docs/version-naming.md`, `docs/ro_dashboard_css_style_guide.md`, `docs/release-web-page-blaze-v2.md`, and `docs/general_repair_repair_removal_analysis.md`.

## Which set the cursor rules cite

| Rule | When it applies | Set it cites |
|---|---|---|
| `.cursor/rules/autods-architecture.mdc` | Every change (`alwaysApply: true`) | `docs/autods/MODULE_SPECIFICATIONS.md`, `docs/autods/PROJECT_STATUS.md`, `docs/autods/TEST_PLAN.md`, and `docs/autods/QUALITY_CONTROL_REGISTER.md`. A module split is approved in `docs/autods/DECISION_LOG.md`. ADR-001 through ADR-012 stay linked at `docs/project/DECISION_LOG.md`. |
| `.cursor/rules/autods-council.mdc` | A council request | No documentation folder. It runs the design, experience, quality, and develop sequence. |
| `.cursor/rules/autods-docs-location.mdc` | When a reader asks where the documents live | `docs/autods/` as the set `AGENTS.md` and the architecture rule cite, with `docs/project/DECISION_LOG.md` linked for ADR-001 through ADR-012. It does not override `autods-architecture.mdc` or `autods-council.mdc`. |

`AGENTS.md` is the agent entry file, not a cursor rule. Its “Read this first” list cites `docs/autods/PROJECT_STATUS.md`, `docs/autods/TARGET_ARCHITECTURE.md`, and `docs/autods/DECISION_LOG.md`, and it links `docs/project/DECISION_LOG.md` for ADR-001 through ADR-012.

## B-01 is accepted

**B-01** in `docs/autods/DEVELOPMENT_BACKLOG.md` is “Choose the cited documentation set.” Jeff accepted `docs/autods/` on 9 December 2026 (Asia/Manila). The acceptance is ADR-P0R-010 in `docs/autods/DECISION_LOG.md`. The always-apply rule and `AGENTS.md` name that folder. `docs/project/DECISION_LOG.md` stays in place and is linked. QC-10 and R-12 record that both folders remain.

# Documentation location

**Date:** 9 December 2026 (Asia/Manila).

Council notes start here. This file records where the living documents are, which set the cursor rules cite, and that retargeting those rules is still open. It does not choose a set.

## Living documents

Two folders hold the living Phase 0 documents. Each folder has the same twenty-two file names. They are separate sets.

| Folder | What it holds |
|---|---|
| `docs/project/` | The set accepted with the Phase 0 assessment on `develop` (`b1dda31`, “Record the AutoDS Phase 0 assessment and align the vehicle sale path”). Decisions ADR-001 through ADR-012 are in `docs/project/DECISION_LOG.md`. |
| `docs/autods/` | The later file-by-file reassessment of the same tree (`4478ede`, “Record an independent Phase 0 reassessment under docs/autods”). It records the patch files missing from `patches.txt`, the service-role gap, and the charge totals. Decisions ADR-P0R-001 through ADR-P0R-008 are in `docs/autods/DECISION_LOG.md`. |

`docs/autods/` sits beside `docs/project/`. ADR-P0R-001 says the reassessment does not replace the earlier set. Where the two disagree, follow the code and `docs/project/DECISION_LOG.md`.

Pages in `docs/` outside those folders are older notes: `docs/vehicle-sales-quotation-to-delivery-flow.md` (an earlier standard-document flow; the current flow is `docs/project/BUSINESS_PROCESS_FLOWS.md`), `docs/version-naming.md`, `docs/ro_dashboard_css_style_guide.md`, `docs/release-web-page-blaze-v2.md`, and `docs/general_repair_repair_removal_analysis.md`.

## Which set the cursor rules cite

| Rule | When it applies | Set it cites |
|---|---|---|
| `.cursor/rules/autods-architecture.mdc` | Every change (`alwaysApply: true`) | `docs/project/` only. The paths are `docs/project/MODULE_SPECIFICATIONS.md`, `docs/project/DECISION_LOG.md`, `docs/project/PROJECT_STATUS.md`, `docs/project/TEST_PLAN.md`, and `docs/project/QUALITY_CONTROL_REGISTER.md`. |
| `.cursor/rules/autods-council.mdc` | A council request | No documentation folder. It runs the design, experience, quality, and develop sequence. |
| `.cursor/rules/autods-docs-location.mdc` | When a reader asks where the reassessment lives | Both folders, with `docs/project/` as the set `AGENTS.md` and the architecture rule cite. The rule says to follow the architecture rule when they disagree, and it does not override `autods-architecture.mdc` or `autods-council.mdc`. |

`AGENTS.md` is the agent entry file, not a cursor rule. Its “Read this first” list cites the same `docs/project/` files the architecture rule cites, and it names `docs/autods/` as the later reassessment.

## B-01 is waiting on Jeff

**B-01** in `docs/autods/DEVELOPMENT_BACKLOG.md` is “Choose the cited documentation set.” The backlog names the owner role as Chairperson. Acceptance is a row in `docs/autods/DECISION_LOG.md` that names one folder as the set agents read. The rule file changes only in a follow-up that the row allows.

Retargeting the rules means changing the “read this first” links in `AGENTS.md` and the `docs/project/` paths in `.cursor/rules/autods-architecture.mdc` so they name that one folder. ADR-P0R-001 records the proposal and leaves it unapplied. `docs/autods/PROJECT_STATUS.md` still lists B-01 first in the next cycle. QC-10 and R-12 record the two folders.

That retarget is still waiting on Jeff. While it is open, the architecture rule and `AGENTS.md` stay pointed at `docs/project/`.

# Release notes

## Phase 0 reassessment — 9 December 2026 (Asia/Manila)

**Branch:** `cursor/phase-0-architecture-assessment-c160`  
**Base:** `origin/develop` at `b1dda31`  
**Kind:** Documentation. No DocType, controller, patch, or test change.

### Added

Living assessment under `docs/autods/`:

- `PROJECT_CHARTER.md`
- `AGENT_ROLES.md`
- `CURRENT_STATE_ASSESSMENT.md`
- `GAP_ANALYSIS.md`
- `TARGET_ARCHITECTURE.md`
- `MODULE_SPECIFICATIONS.md`
- `BUSINESS_PROCESS_FLOWS.md`
- `DATA_MODEL.md`
- `DOCTYPE_DICTIONARY.md`
- `UX_DESIGN_STANDARDS.md`
- `ROLE_PERMISSION_MATRIX.md`
- `FINANCIAL_INTEGRATION.md`
- `API_SPECIFICATIONS.md`
- `MIGRATION_PLAN.md`
- `DEVELOPMENT_ROADMAP.md`
- `DEVELOPMENT_BACKLOG.md`
- `TEST_PLAN.md`
- `QUALITY_CONTROL_REGISTER.md`
- `RISK_REGISTER.md`
- `RELEASE_NOTES.md`
- `PROJECT_STATUS.md`
- `DECISION_LOG.md`

`AGENTS.md` gains a short pointer so readers can find this folder. The canonical pointers to `docs/project/` stay. `.cursor/rules/autods-architecture.mdc` and `.cursor/rules/autods-council.mdc` are not overwritten. A proposal to retarget them is in `DECISION_LOG.md`. A non-applied, non-always rule file records the same boundary.

### Unchanged

Application Python, JSON DocTypes, hooks, patches, workspaces, public assets, and `docs/project/`.

### Not in this release

No feature is delivered. No migrate. No test run. Open observations QC-01 through QC-11 remain open.

### Relationship to the previous release on `develop`

Commit `b1dda31` (pull request #128) already published `docs/project/` and adjusted sales reporting, billing status, vehicle-sales navigation, module registration, one permission row, and the `issingle` flag. Those changes are the baseline this assessment read. They are not repeated here.

### Codename

`docs/version-naming.md` is untouched. This notes file does not assign Asphalt, Blaze, or another train to the assessment.

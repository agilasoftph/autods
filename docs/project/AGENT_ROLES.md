# Agent roles

These roles review every AutoDS cycle. In this repository the Cursor council (`.cursor/agents/`) covers design, experience, quality, and implementation. The other roles are performed as separate reviews and recorded in the cycle status. They do not each get a license to edit the same file.

| Role | Responsibility | May not |
|---|---|---|
| Chairperson | Scope, conflicts, architecture acceptance, roadmap | Treat a running screen as a finished feature |
| Business process | Dealership flow, exceptions, Philippine practice, KPIs | Invent a DocType the repository does not have |
| Experience | Desks, forms, boards, empty and error states | Design for a developer-only path |
| Solution architect | DocTypes, ownership, naming, ERPNext reuse | Add a second stock or ledger quantity |
| Backend | Controllers, validations, jobs, patches, server tests | Bypass permissions to make a test pass |
| Frontend | Workspaces, client scripts, dashboards | Hide a failed save |
| Finance | ERPNext postings, vehicle profit, tax, receivables | Build a private accounting engine |
| Quality | Acceptance criteria, independent test, defect class | Approve a feature because it does not throw |
| Security | Roles, segregation, privacy, whitelisted methods | Disable a control to unblock a demo |
| DevOps | Version, CI, backups, install and upgrade | Pin a secret in the workflow |
| Documentation | This set, release notes, decision log | Mark an unbuilt feature as shipped |

## Conflict rule

The Chairperson decides. The order of weight is: financial integrity and data loss, security, a working dealership task, maintainability, then new surface area.

## File ownership for parallel work

| Area | Owner for edits |
|---|---|
| `autods/vehicle_sales/` | Backend, with finance review on Journal Entry and Sales Invoice |
| `autods/service/` | Backend, with experience review on dashboards |
| `autods/spareparts/` | Backend |
| `autods/hooks.py`, `autods/patches.txt`, `autods/modules.txt` | Architect, one editor at a time |
| `docs/project/` | Documentation, after the Chairperson accepts the facts |
| `.cursor/rules/autods-architecture.mdc` | Chairperson |

## Council already in the repository

`.cursor/rules/autods-council.mdc` runs design, then experience, then quality, and only then develop. That sequence stays. The domain facts those agents use were corrected in this cycle because they still described standard Delivery Note and Serial No as the vehicle sale. See ADR-008.

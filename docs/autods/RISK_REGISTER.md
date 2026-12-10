# Risk register

9 December 2026 (Asia/Manila). Tree `b1dda31`. Scores are qualitative. They are not from a test run.

| ID | Risk | Severity | Evidence | Response while unapproved | Owner |
|---|---|---|---|---|---|
| R-01 | Migrate can overwrite Vehicle Unit with the stub definition | Critical | Two DocType folders, one name. AutoDS is listed before Vehicle Sales in `modules.txt`. Stub controller is `pass`. | Do not delete or extend the stub. Rehearsal is in [MIGRATION_PLAN.md](MIGRATION_PLAN.md). | Architect |
| R-02 | Vehicle inventory can be debited twice if Purchase Invoice also posts it | High | Receiving journal debits `vehicle_inventory_account`. No Purchase Invoice hook. | Leave `auto_post_je` as a site setting. Do not change the journal in this phase. B-06. | Finance |
| R-03 | Stock reconciliation on a non-stock vehicle | High | `add_cost_to_vehicle_serial.py` reads the stock ledger. Validators reject Maintain Stock. | Do not add a button that calls it. B-06 and B-10. | Finance and security |
| R-04 | Whitelisted cost method without a permission call in the app | High | Same file has `@frappe.whitelist` and no `has_permission`. | Treat as an internal method until a role is required. | Security |
| R-05 | Repair reports and the form describe different lifecycles | High | QC-02 | Do not add another status. B-11. | Service |
| R-06 | Delivery cancel status is Reserved even when no order remains | High | `_unlink_from_vehicle_unit` | Do not hotfix inside the assessment PR. B-12. | Backend |
| R-07 | Service roles named on permissions may be missing on a new site | Medium | No Role JSON, no `add_role` | Do not tell a workshop to log in as Service User until B-04 is checked on the site. | Security |
| R-08 | Personal data has no export map | Medium | `user_data_fields` is commented | Do not load a production customer list under the assumption the privacy tool is configured. B-09. | Security |
| R-09 | Unregistered patches | Medium | Four modules on disk, absent from `patches.txt` | Do not append them during assessment. B-03. | Backend |
| R-10 | CI does not pin Frappe or ERPNext | High | `ci.yml` `bench init` with no version ref. `pyproject.toml` comments 15.x. `patches.txt` comments v14. | Do not claim compatibility with a major version. B-02. | DevOps |
| R-11 | Pricing Strategy table may not migrate | Medium | Table options `Pricing Rule` | Do not build a screen on it. B-08. | Finance |
| R-12 | Two Phase 0 doc folders | Low | `docs/autods/` is the set the always-apply rule cites. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`. | Follow `docs/autods/` for living documents. Link the decision log. Do not move it. Where a row disagrees with the code, the code wins. | Documentation |
| R-13 | `ignore_permissions` on journals and auto-created units | Medium | Receiving, delivery, cost ledger | Posting rights are wider than the DocType permission row. Reviewed under B-06. | Security |
| R-14 | Parallel repair amount tables | Medium | QC-05 | Invoice code stays on `charges`. Tables stay until B-07. | Finance |

## Blockers for a production claim

R-01, R-02, R-03, R-05, and R-10 together block any statement that the app is ready for a dealership go-live. Phase 0 does not remove that block. It records it.

## Accepted for now

ERPNext remains the ledger (ADR-001 in `docs/project/DECISION_LOG.md`). The standard selling documents stay blocked for vehicle items while the settings flag is on. Those are controls, not open risks, as long as the flag stays at its default.

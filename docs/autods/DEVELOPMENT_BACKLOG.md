# Development backlog

Prioritized work that is foundational and low-risk. Every item needs a human yes before a breaking change: schema, migrate, permissions, money, or the rule files agents follow.

This list is not permission to implement. Phase 0 does not pick the items up. Warranty, portal, trade-in, and financing DocTypes are roadmap phases, not items here.

Owner is the role in [AGENT_ROLES.md](AGENT_ROLES.md). Acceptance is the evidence that would close the item. None of these acceptances were met by this pull request, except that the documents now exist for people to approve against.

## 1. Decisions that unblock everything else

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-01 | Choose the cited documentation set | Chairperson | `AGENTS.md` and `.cursor/rules/autods-architecture.mdc` cite `docs/project/`. This assessment lives in `docs/autods/`. Pointing the always-apply rule at the new folder conflicts with the merged rule, so it was not edited. | A decision-log row names one folder as the set agents read. The rule file changes only in a follow-up that the row allows. |
| B-02 | Record the Frappe and ERPNext branches the dealership site runs | DevOps | CI calls `bench init` with no ref. Guessing a branch in the workflow can make CI green on a version the site does not run. | The branches are written in the decision log by someone who can see the site. CI is edited only after that. |
| B-03 | Decide the fate of the four unregistered patch modules | Backend | Adding them to `patches.txt` runs them on the next migrate. Leaving them undocumented leaves Stock Entry.`repair_order` optional. | A keep, drop, or “already applied on the site” note for each file in [MIGRATION_PLAN.md](MIGRATION_PLAN.md). `patches.txt` changes only with that note. |
| B-04 | Confirm Service User and Service Manager | Security | Permission rows name roles this app never creates. | Either the site already has both roles, recorded by name, or a future change adds Role records. The wider matrix is not applied in that same change. |

## 2. Identity and money, still approval-gated

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-05 | Keep Vehicle Sales Vehicle Unit as the only identity to extend | Architect | The stub shares the DocType name. Extending the stub or deleting it both break migrate. | The next implementation PR states it will not edit `autods/autods/doctype/vehicle_unit`. Deletion stays unapproved until the rehearsal in the migration plan. |
| B-06 | Leave submitted journals and the cost ledger formula unchanged until finance signs a posting case | Finance | Receiving can debit inventory while a Purchase Invoice might debit it again. `add_cost_to_vehicle_serial` targets the stock ledger for a non-stock item. | A one-page posting case: one inventory debit, COGS at delivery, accessories through the cost ledger. Code changes follow the case. The whitelist stays as it is until then. |
| B-07 | Choose the repair amount source before hiding or dropping tables | Finance and service | `grand_total` uses `charges`. `table_wlxj` and `insurance_bills` are still calculated. Dropping child tables is destructive. | A decision names `charges` as the only amount the invoice and the form will show. Table removal is a separate approved migrate. |
| B-08 | Observe Pricing Strategy on a scratch site | Finance | The Table field options are `Pricing Rule`, which in ERPNext is a parent DocType. | A migrate log from a disposable site. The JSON is not “fixed” before that log exists. |

## 3. Permissions and privacy, non-destructive until approved

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-09 | List personal fields for `user_data_fields` | Security | The hook is the commented Frappe template. Declaring fields changes export and deletion. | The list (Vehicle Unit plate, engine, chassis; quote and repair contact email and mobile; Customer links) is in the decision log. `hooks.py` is edited only after that. |
| B-10 | Review `add_cost_to_vehicle_serial` callers before any UI exposes it | Security | The method is whitelisted and does not call `has_permission`. | A note of who may run it, or a decision to require a permission check in a later PR. No change in this assessment. |

## 4. Status and cancel behavior, specify before coding

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-11 | One Repair Order status list | Service and QA | The Select and `open_repair_orders.py` disagree (Completed, Cancelled, In Progress, Paint versus Draft, Submitted, Approved, Rejected, Converted to RO). Changing either changes operations. | The approved list is written down. The form and the report are updated together in a later PR. |
| B-12 | Delivery cancel status rule | Backend | `_unlink_from_vehicle_unit` sets Reserved whenever the cancelled delivery is the one stored on the unit. | The rule is written: status follows the remaining submitted Vehicle Sales Order, or Reserved, or Available. The controller changes only after the rule is accepted. |

## Explicitly not on this backlog

New DocTypes for test drive, registration, warranty claim, financing application, trade-in, principal targets, and a portal. They belong to Phases 2 and 3 after stage 1 of the lifecycle. Deleting the stub, rewriting submitted documents, and applying a full role cutover are breaking changes and wait on B-04, B-05, and B-06.

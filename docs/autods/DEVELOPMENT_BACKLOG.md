# Development backlog

Prioritized work that is foundational and low-risk. Every item needs a human yes before a breaking change: schema, migrate, permissions, money, or the rule files agents follow.

This list is not permission to implement. Phase 0 does not pick the items up. Warranty, portal, trade-in, and financing DocTypes are roadmap phases, not items here.

Owner is the role in [AGENT_ROLES.md](AGENT_ROLES.md). Acceptance is the evidence that would close the item. None of these acceptances were met by this pull request, except that the documents now exist for people to approve against.

## 1. Decisions that unblock everything else

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-01 | Choose the cited documentation set | Chairperson | Jeff accepted `docs/autods/` as the cited folder. ADR-001 through ADR-012 stay in `docs/project/DECISION_LOG.md`. | Recorded in [DECISION_LOG.md](DECISION_LOG.md) (ADR-P0R-010). `AGENTS.md` and `.cursor/rules/autods-architecture.mdc` cite `docs/autods/`. |
| B-02 | Record the Frappe and ERPNext branches the dealership site runs | DevOps | The site owner named Frappe Cloud v16. That is Frappe `version-16` and ERPNext `version-16`. No site URL and no patch build were given. | Recorded in [DECISION_LOG.md](DECISION_LOG.md) (ADR-P0R-008). CI names those branches. |
| B-03 | Decide the fate of the four unregistered patch modules | Backend | Adding them to `patches.txt` would have run them on the next migrate. | Recorded in [MIGRATION_PLAN.md](MIGRATION_PLAN.md). All four were removed. Nothing imported them, and none is a migration the current tree still needs. `patches.txt` was not changed. |
| B-04 | Confirm Service User and Service Manager | Security | Permission rows name roles this app never creates. | Closed in ADR-025. Service User and Service Manager stay as ADR-017 left them. The target role matrix is not applied. Service Advisor, Technician, Parts User, Warranty Officer, and General Repair Manager are not created. No permission row is added or removed. |

## 2. Identity and money, still approval-gated

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-05 | Keep Vehicle Sales Vehicle Unit as the only identity to extend | Architect | The stub shares the DocType name. Extending the stub or deleting it both break migrate. | Closed in ADR-022. The stub Vehicle Unit at `autods/autods/doctype/vehicle_unit` stays. Removal still waits on the copied-site rehearsal in the migration plan. This cycle does not run it. No field is added there. |
| B-06 | Leave submitted journals and the cost ledger formula unchanged until finance signs a posting case | Finance | Receiving can debit inventory while a Purchase Invoice might debit it again. `add_cost_to_vehicle_serial` targets the stock ledger for a non-stock item. | Closed in ADR-019 and ADR-020. The delivery journal uses the COGS ledger amount. A Purchase Invoice debits stock received but not billed only when that receiving journal is submitted. `add_cost_to_vehicle_serial`, the receiving journal, and the cost-ledger formula stay. |
| B-07 | Choose the repair amount source before hiding or dropping tables | Finance and service | `grand_total` uses `charges`. `table_wlxj` and `insurance_bills` are still calculated. Dropping child tables is destructive. | Closed in ADR-023. `charges` stays the repair amount source. `table_wlxj`, `insurance_bills`, and the other legacy children stay. No column is dropped. |
| B-08 | Observe Pricing Strategy on a scratch site | Finance | The Table field options are `Pricing Rule`, which in ERPNext is a parent DocType. | Closed in ADR-027. Pricing Strategy child table options stay the string `Pricing Rule`. The JSON is not edited. There is no migrate log. |

## 3. Permissions and privacy, non-destructive until approved

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-09 | List personal fields for `user_data_fields` | Security | The hook is the commented Frappe template. Declaring fields changes export and deletion. | Closed in ADR-021. `user_data_fields` stays the commented template. Frappe matches `filter_by` to the User id and the request email only. No field is added. No saved row is rewritten. This is not a finding that the Data Privacy Act is met. |
| B-10 | Review `add_cost_to_vehicle_serial` callers before any UI exposes it | Security | The method is whitelisted and does not call `has_permission`. | A note of who may run it, or a decision to require a permission check in a later PR. No change in this assessment. |

## 4. Status and cancel behavior, specify before coding

| ID | Task | Owner | Why it is gated | Acceptance |
|---|---|---|---|---|
| B-11 | One Repair Order status list | Service and QA | ADR-016 names the list. The form and the repair-order status filters now use it. | Closed in ADR-028. The form options are Draft, Submitted, Completed, Cancelled. Open Repair Orders excludes Completed and Cancelled and offers blank, Draft, and Submitted. Repair Order status is not `allow_on_submit`. A submitted order keeps the status it had at submit. The controller still does not write Submitted, Completed, or Cancelled. ADR-016 stays in force. |
| B-12 | Delivery cancel status rule | Backend | Cancel follows the Vehicle Sales Order named on that delivery. | Closed in ADR-029. On cancel the unit is Reserved only while the Vehicle Sales Order named on that delivery is still submitted. Otherwise Available. Another submitted order for the same unit does not reserve it. The controller already does this. This decision does not change the controller. |

## Explicitly not on this backlog

New DocTypes for test drive, registration, warranty claim, financing application, trade-in, principal targets, and a portal. They belong to Phases 2 and 3 after stage 1 of the lifecycle. Deleting the stub, rewriting submitted documents, and applying a full role cutover are breaking changes and wait on B-04, B-05, and B-06.

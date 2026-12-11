# Development roadmap

Phases 0 through 4. Nothing past Phase 0 is marked complete. Percentages are not used.

Date: 9 December 2026 (Asia/Manila).

## Feature lifecycle (16 stages)

Every later feature passes these stages in order. A stage is complete only when its evidence exists. Phase 0 of AutoDS stops at stage 8 for the architecture itself (this documentation set). Individual product features are not in stage 9.

| Stage | Name | Evidence |
|---|---|---|
| 1 | Demand | The dealership job to be done, in a sentence |
| 2 | Process | A flow in [BUSINESS_PROCESS_FLOWS.md](BUSINESS_PROCESS_FLOWS.md) that names the current step and the target step |
| 3 | Experience | Workspace, status list, and the role who clicks, checked against [UX_DESIGN_STANDARDS.md](UX_DESIGN_STANDARDS.md) |
| 4 | Data | DocTypes and ERPNext documents in [DATA_MODEL.md](DATA_MODEL.md) |
| 5 | Architecture | Module home and the posting rule in [TARGET_ARCHITECTURE.md](TARGET_ARCHITECTURE.md) |
| 6 | Finance | The ERPNext document that posts, in [FINANCIAL_INTEGRATION.md](FINANCIAL_INTEGRATION.md) |
| 7 | Security | Roles and personal fields, in [ROLE_PERMISSION_MATRIX.md](ROLE_PERMISSION_MATRIX.md) |
| 8 | Specification acceptance | A decision-log row. Human approval if the change deletes data, changes who can post, or edits migrate |
| 9 | Implementation | A pull request that touches only the accepted surface |
| 10 | Developer verification | Tests named in [TEST_PLAN.md](TEST_PLAN.md), with a command and a result |
| 11 | Integration | A site run of the flow, with document names |
| 12 | QA record | A row in [QUALITY_CONTROL_REGISTER.md](QUALITY_CONTROL_REGISTER.md) |
| 13 | UAT | A dealership user on a copy, recorded |
| 14 | Release note | An entry in [RELEASE_NOTES.md](RELEASE_NOTES.md) |
| 15 | Production release | The merge and the site migrate, owned by the dealership |
| 16 | Hypercare | Defects from the first use, and a decision-log update if the design changed |

Skipping from stage 2 to stage 9 is how the stub Vehicle Unit and the legacy charge tables accumulated. New work does not skip.

## Phase 0 — assessment

**This pull request.** Inventory, classifications, target boundaries, gated backlog. No controller edits.

The repository also contains `docs/project/` from commit `b1dda31`, which mixed an assessment with small corrections. Those corrections are already on `develop`. This phase does not extend them.

## Phase 1 — core operations

Aim: the sale, the unit, receiving, the workshop invoice, and the parts issue agree with each other and with ERPNext.

Candidates, each still subject to the lifecycle and to [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md):

- One status list for Repair Order and its reports
- Delivery cancel status that matches the remaining submitted order
- Material Request submit behavior made explicit
- Permission checks reviewed on whitelisted sales and cost methods
- Version branches named in CI after the site owner supplies them
- Service User and Service Manager created before their permission rows are relied on

Phase 1 does not add warranty claims, portals, or trade-in.

## Phase 2 — complete operations

Aim: the rest of the dealer’s operational day, still on ERPNext postings.

Warranty Claim fields are ADR-031. Trade In fields are ADR-032 and ADR-035: a Vehicle Sales document linked to a Vehicle Sales Order and a different acquired Vehicle Unit, with optional odometer, condition, and encumbrance, the allowance on a Sales Invoice, and status Draft then Submitted. Financing fields are ADR-033, ADR-036, and ADR-043: a Vehicle Sales document linked to a Vehicle Sales Order, a Financing Institution, and a Sales Invoice, with status Draft then Submitted. decision is an optional Select: blank, Approval, Condition, or Decline. It is not document status. policy is an optional link to Insurance. Down payment, proceeds, amortization, premium, chattel mortgage, and an ERPNext loan tool stay off that document. Document status stays Draft, then Submitted. Registration fields are ADR-034, ADR-037, and ADR-044, a Vehicle Sales document linked to a Sold Vehicle Unit, with optional filing_date, filed_by (User), receipt_number, and certificate_number, any fee on a Sales Invoice, and status Draft then Submitted. Paper release is paper_release_date on Registration. financing and vehicle_delivery_note are links on Registration. LTO, OR, and CR are not labels, links, or statuses. Principal Target fields are ADR-041 and ADR-042: a Vehicle Sales document linked to a Vehicle Make and an optional Sales Invoice, with status Draft then Submitted. quantity is an optional Int, zero or more when set, blank allowed. There is a quantity column. Incentive and holdback stay on the Sales Invoice.

## Phase 3 — digital

Aim: the customer and the staff see events without a new ledger. Notifications on Service Appointment and Sales Invoice. A portal only after roles and `user_data_fields` exist. The static HTML file is not Phase 3 delivered.

Customer Notice fields are ADR-038: a Service document that names one Service Appointment or one Sales Invoice, with the customer left on that document, status Draft then Submitted, and no amount. ADR-039 queues one email on submit to `Customer.email_id` and does not store that address. ADR-040 routes `/customer-notice` for a logged-in Portal User and does not uncomment `user_data_fields`. Principal Target quantity is an optional Int, zero or more when set, blank allowed (ADR-042). Incentive and holdback stay on the Sales Invoice.

## Phase 4 — intelligent

Aim: suggestions on top of recorded documents. VIN decode into the existing unit, parts demand from compatibility, workshop load from ShopFloor Schedule. VINCheck is a shell. No model artifact is in the repository. Phase 4 does not start by adding a new identity.

## Release names

`docs/version-naming.md` defines alphabetical codenames (Asphalt, Blaze, and later letters) on a June and December cadence. That policy is not a version number in `pyproject.toml` (`dynamic = ["version"]`). A release train is chosen when Phase 1 is ready to ship, not in this assessment.

## Dependency order

1. Human decisions in the backlog (version, patch list, roles, stub).
2. Posting and status corrections that do not drop tables.
3. New DocTypes for Phase 2, each with its own decision.
4. Digital and intelligent work after the operational documents are stable.

Warranty billing work waits until charge lines and the invoice are the only amounts the form shows, so a claim does not copy the legacy bill tables.

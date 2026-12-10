# Risk register

| ID | Risk | Severity | Impact | Recommended action | Owner |
|---|---|---|---|---|---|
| R-01 | Two folders define Vehicle Unit. A migrate that imports the AutoDS stub last overwrites the sales fields | Critical | Units lose status, cost, and delivery links in the DocType definition | Do not extend the stub. Remove it only with the procedure in `MIGRATION_PLAN.md` | Architect |
| R-02 | Vehicle Receiving Journal Entry and a Purchase Invoice can both debit inventory | High | Overstated inventory and a vehicle profit that does not tie | Agree one posting path before the next financial change | Finance |
| R-03 | Repair invoice and repair header totals use different tables | High | Advisor quotes a total the invoice does not bill | N-6 in the backlog | Finance |
| R-04 | Operational DocTypes are System Manager only | High | Staff either share Administrator or cannot open the record the shortcut creates | Approve the role matrix, then apply it | Security |
| R-05 | Whitelisted mappers and `ignore_permissions` on journal insert | High | A user who can call the method posts a journal the role cannot create | Add permission checks on the mappers. Stop ignoring permissions on the journal once the role can submit it | Security |
| R-06 | Frappe and ERPNext versions are not pinned | High | CI can pass on a different major version than the dealership site | Pin both branches in CI to the site's version | DevOps |
| R-07 | `user_data_fields` is empty | Medium | No supported personal-data export or deletion list for the Data Privacy Act | Declare the fields before customer data is loaded | Security |
| R-08 | Delivery cancel forces Reserved | Medium | A cancelled delivery looks reserved with no order | N-2 | Sales |
| R-09 | Reports filter Repair Order statuses that are not options | Medium | Open-order counts are wrong | N-3 | Service |
| R-10 | Parts issue still needs a submitted Material Request before the Stock Entry | Medium | A user who cannot submit Material Request leaves the part in stock until someone submits that draft | Submit from the Job Card when permitted. The draft message names the manual submit | Parts |
| R-11 | `code` is copied from chassis at receiving | Medium | VIN and chassis cannot differ without a migration | Leave until A-3 is approved | Architect |
| R-12 | Council and the old flow document described a serialised Delivery Note | Medium | The next change rebuilds the path the code blocked | Corrected this cycle. Keep `AGENTS.md` as the entry point | Documentation |
| R-13 | Sales and Pricing series refer to claim, promotion, and agreement documents that do not exist | Low | An administrator expects those documents | Do not add the DocTypes until the process is specified | Product |
| R-14 | No automated backup in the app | Medium | A bad migrate has only the site backup the operator took | Document the backup in the site runbook. The app will not take one | DevOps |

Blockers for calling the product operational: R-01 stays controlled by not deleting the stub, and R-02, R-03, and R-04 stay open. None of them are fixed by this cycle.

# AutoDS

AutoDS is the Frappe application for Agilasoft dealership operations. It extends ERPNext. It does not replace ERPNext accounts, stock, or CRM.

## Read this first

- `docs/project/PROJECT_STATUS.md` — current cycle, what is done, what is not
- `docs/project/DECISION_LOG.md` — decisions already made
- `docs/project/TARGET_ARCHITECTURE.md` — module boundaries and vehicle identity
- `.cursor/rules/autods-architecture.mdc` — rules that apply to every change
- `.cursor/rules/autods-council.mdc` — how a council design round runs

`docs/autods/` is a later file-by-file reassessment of the same tree (patch files missing from `patches.txt`, service roles, charge totals). It does not replace `docs/project/` or the architecture rule. Where the two sets disagree, follow the code and `docs/project/DECISION_LOG.md` until a human accepts backlog item B-01 in `docs/autods/DECISION_LOG.md`.

## Working agreements

- The canonical vehicle is Vehicle Sales **Vehicle Unit**. The copy under `autods/autods/doctype/vehicle_unit` is a legacy stub.
- Vehicle sales transactions are Vehicle Sales Quote, Vehicle Sales Order, Vehicle Receiving, Vehicle Delivery Note, and Sales Invoice.
- Workshop transactions are Service Appointment, Repair Estimate, Repair Order, Job Card, Gate Pass, and ShopFloor Schedule. Invoice lines come from Repair Order Charges.
- Parts inventory stays on ERPNext Item and Stock. Parts Compatibility and Parts Supersession are the automotive extensions.
- Do not post money by writing ledger tables. Do not remove a DocType or run a destructive patch without an approved decision.
- `docs/vehicle-sales-quotation-to-delivery-flow.md` describes an earlier design. The current flow is `docs/project/BUSINESS_PROCESS_FLOWS.md`.

## Council

Design, experience, and quality notes come from `.cursor/agents/`. The develop agent implements only an accepted design. The panel project in `autods-panel/` is a separate Agent SDK bot. Its domain skill must stay consistent with this file.

## Tests

`python3 -m unittest autods.vehicle_sales.test_sales_reporting` runs without a site. Frappe integration tests run with `bench --site <site> run-tests --app autods`.

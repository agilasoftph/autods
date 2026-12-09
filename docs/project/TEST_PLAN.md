# Test plan

## Bar already in the repository

- `pre-commit` runs ruff, eslint, prettier, and pyupgrade.
- GitHub Actions on `develop` runs `bench run-tests --app autods`. The workflow does not name a Frappe or ERPNext branch.
- Pull requests run Semgrep with the Frappe rules and `pip-audit`.

New tests use `unittest` or Frappe's `UnitTestCase`. Do not add a second test framework. A test that needs a site stays in `test_*.py` under the DocType or the module. A rule with no site dependency can live next to it and must not import Frappe at module import time.

## Acceptance for a feature

1. The business step in `BUSINESS_PROCESS_FLOWS.md` is the step the code performs.
2. The server rejects the bad case. A client script is not the only check.
3. The user who should be blocked cannot call the whitelisted method.
4. Where money moves, the Sales Invoice or Journal Entry is the posting, and a second submit does not post twice.
5. The automated test for that behavior is run, and the result is written in `QUALITY_CONTROL_REGISTER.md` with the command and the counts.
6. Critical and high defects from the quality review are fixed or explicitly deferred by the Chairperson.

## Cases for the vehicle sale

| Case | Expect |
|---|---|
| Vehicle item with `is_stock_item` | Item validate throws |
| Vehicle item on Quotation, Sales Order, Delivery Note, Purchase Receipt while the block is on | Validate throws |
| Two units with the same plate, engine, or chassis, differing only by case or spaces | Second save throws |
| Blank plate on two units | Both save |
| Submitted order for an Available unit | Unit becomes Reserved |
| Submitted Sales Invoice with `vehicle_sales_order` | Billing status follows the summed `grand_total` |
| Sales Invoice Item linked only by ERPNext `sales_order` | Billing status does not treat that as this vehicle order |
| Submitted Vehicle Delivery Note | Unit becomes Sold |
| Cancelled delivery while a submitted order remains | Target: Reserved. Current code always sets Reserved. The test must record which rule is implemented |
| Sold unit with only `vehicle_delivery_note` | Vehicle Sales Summary returns the row |
| Sold unit with only legacy `delivery_note` | The same report still returns the row |

## Cases for the workshop

| Case | Expect |
|---|---|
| Estimate submit with no charges | Throw |
| Repair order submit with no entry gate pass | Throw |
| Two job cards for one service charge | Throw |
| Exit gate pass while a job card is open | Throw |
| Invoice per payer | One draft Sales Invoice per bill-to party, lines only from `charges` |
| Stock Entry for a service job card | Purpose Material Issue, and the part row becomes Issued on submit |
| Material Request from a Job Card | One request. Submitted when the user may submit Material Request. Draft, with a submit instruction, when they may not. No Stock Entry and no Journal Entry from this step |

## What this cycle ran

`python3 -m unittest autods.vehicle_sales.test_sales_reporting` from the repository root. Four tests, all passed. They cover billing thresholds and the SQL text of the invoice and delivery joins. They do not open a site, so they do not prove a document save.

`bench run-tests` was not run here. No Frappe site is installed in this environment. The result is not a passing integration suite.

## Regression before a release

Run the app test suite on a site whose Frappe and ERPNext branches are the ones the dealership runs. Include at least one vehicle receive, one quote-to-invoice, one delivery, one repair estimate converted to an order, and one parts issue. Record the document names in the quality register. Do not use a production database.

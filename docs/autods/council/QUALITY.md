# Quality

**Role:** QA/QC.  
**Date:** 9 December 2026 (Asia/Manila).  
**Tree when written:** `origin/develop` at `e8565de` (pull request #144).  
**Verdict:** Not approved. A Server job that starts, and a check mark in a log, are not acceptance of a feature.

Counts below are lines the runner or the hook printed. This note does not add them into a new total.

## Latest develop Actions log

The log was not read.

`develop` had already moved to `e8565de` while this note was written. The newest Server run whose job record was opened is [48290261001](https://github.com/agilasoftph/autods/actions/runs/48290261001) on `d78dbcc` (pull request #143), created 19:19 Asia/Manila, still in progress, with Run Tests skipped because the job was already stopping. That run’s log file was not opened. The #144 push was not opened.

## What develop showed after pull requests #130–#136

Develop’s Server workflow cancels the in-progress push when the next push arrives. From the #136 merge through #142, each develop Server run was cancelled before Run Tests. Those cancelled runs do not contain discovery output, ERPNext master setup, or job card results.

The develop run for the #136 merge was read. Run [48288811386](https://github.com/agilasoftph/autods/actions/runs/48288811386), commit `3abda7f`, created 19:11 Asia/Manila, cancelled 19:16 Asia/Manila during Install. Run Tests is skipped. No test count is taken from it.

The last develop Server run in this series that reached Run Tests is pull request #135, which is before the master-setup commit. Run [48287422802](https://github.com/agilasoftph/autods/actions/runs/48287422802), commit `d960d35`, 19:03–19:08 Asia/Manila. Conclusion: failure. The log was read.

**Discovery.** The Find tests step printed `Finding tests` and discarded the grep. It published no count. The runner then printed three groups:

- `Running 18 unit tests for autods` — `Ran 18 tests in 0.836s` — `FAILED (errors=5)`
- `Running 9 integration tests for autods` — `Ran 0 tests in 0.178s` — `FAILED (errors=1)`
- `Running 114 unspecified-category tests for autods` — `Ran 114 tests in 0.044s` — `FAILED (failures=2, skipped=34)`

**ERPNext master setup.** This run does not call a master-setup command. Customer insert fails with `LinkValidationError: Could not find Customer Group: All Customer Groups, Territory: All Territories`. The integration `setUpClass` fails with `LinkValidationError: Could not find Item Group: All Item Groups, Default Unit of Measure: Nos`. The five unit errors are the same missing Customer Group and Territory on Repair Estimate and Repair Order customer setup.

**Job Card tests.** In the unspecified group, `TestJobCardClose` fails both tests:

- `test_before_submit_marks_job_card_completed` — `Expected 'mark_completed_for_close' to be called once. Called 0 times.`
- `test_mark_completed_for_close_updates_status_work_rows_and_timestamps` — `AssertionError: None != '2026-07-04 16:00:00'`

Both failures are on `MagicMock` specs. They are not a workshop result. They do not approve Job Card close.

Develop runs for #130, #132, and #133 were cancelled. Develop runs for #131 and #134 finished as failure. Those four logs were not read, so this note records no counts from them.

## Pull request #136 Server job

Develop did not re-run tests on `3abda7f`. The completed Server job for that change is the pull request run [48288632248](https://github.com/agilasoftph/autods/actions/runs/48288632248), commit `a5d266f`, 19:10–19:15 Asia/Manila. Conclusion: failure. The log was read. It is a pull request run.

**Discovery.** Find tests printed `Finding tests` only. The runner printed `Running 18 unit tests`, `Running 9 integration tests`, and `Running 114 unspecified-category tests`.

**ERPNext master setup.** The Run Tests step runs `bench --site test_site execute autods.install.ensure_erpnext_test_masters`. The step comment says `install-app` does not run the ERPNext setup wizard, and that Customer Group, Territory, Item Group, and UOM come from ERPNext fixtures. The execute line printed no success line. The shell continued into the test run. The five unit errors are `ValidationError: Cannot select a Group type Customer Group. Please select a non-group Customer Group.` The integration group printed `Ran 9 tests in 1.160s` and `OK`.

**Job Card tests.** In the unspecified group, `TestJobCardClose` shows a check for `test_before_submit_marks_job_card_completed` and for `test_mark_completed_for_close_updates_status_work_rows_and_timestamps`. The runner line for that group is `Ran 114 tests in 0.035s` and `OK (skipped=34)`.

Those two checks do not approve completed-job behavior, spare-parts issue, or gate pass. The job still exited 1. The five unit errors remain. This pull request log is not evidence that `develop` passed.

## Frappe Linter

The Frappe Linter failure is the pre-existing whole-tree pre-commit.

On pull request #136, Linters run [48288632289](https://github.com/agilasoftph/autods/actions/runs/48288632289) failed in the Frappe Linter job at `pre-commit/action@v3.0.0`. The command was `pre-commit run --show-diff-on-failure --color=always --all-files`. Semgrep was skipped. Vulnerable Dependency Check (`pip-audit`) passed on the same workflow.

The log printed:

- trim trailing whitespace: Failed. Files were modified. `Fixing autods/service/doctype/service_inspection/service_inspection.py`
- check for merge conflicts, check python ast, check json, check toml, check yaml, debug statements: Passed
- Run ruff import sorter: Failed. `Found 23 errors (23 fixed, 0 remaining).`
- Run ruff linter: Failed. `Found 27 errors.`
- Run ruff formatter: Failed. `89 files reformatted, 290 files left unchanged`
- prettier: Failed. Files were modified.
- eslint: Failed. Exit code 1.

The log says pre-commit hooks made changes, and to reproduce with `pre-commit run --all-files`. The diff rewrites files this pull request did not own, including `autods/crm/lead.py` and files under vehicle sales, service, and spareparts.

The same step failed before #130. Pull request #129, run [48276527276](https://github.com/agilasoftph/autods/actions/runs/48276527276), Frappe Linter job `148207667510`, failed at `pre-commit/action` and skipped Semgrep. The tail of that log is a whole-tree format diff (`vehicle_units_summary`, `si_integration.py`, `validators.py`). #130–#136 did not introduce this failure.

## Open defects

1. `develop` has no finished Server test log for the #136 merge. The tip Actions log was not read.
2. The last finished develop test log in the series (#135) fails on missing Customer Group, Territory, Item Group, and UOM, and on two Job Card close mocks.
3. The #136 pull request Server job still fails. Five unit tests reject `All Customer Groups` because it is a group node.
4. Job Card close checks on that pull request log are not acceptance of the workshop flow.
5. Frappe Linter fails on `pre-commit run --all-files` across the existing tree. Semgrep does not run. The failure predates #130.

No feature is marked complete.

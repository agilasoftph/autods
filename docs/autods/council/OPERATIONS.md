# Operations

**Role:** DevOps and performance (Agent 10).  
**Date:** 9 December 2026 (Asia/Manila).  
**Read:** `origin/develop` at `304f8d1`. Workflows stay as they are on that commit.

## What `.github/workflows/ci.yml` pins

The Server job pins the framework the dealership site runs. The lines landed in [#130](https://github.com/agilasoftph/autods/pull/130) (`141f470`) and are unchanged through `304f8d1`. The site name in [ADR-P0R-008](../DECISION_LOG.md) is Frappe Cloud v16, which is the branch `version-16` on Frappe and on ERPNext.

| Pin | Where in the Server job | Value |
|---|---|---|
| Frappe | `bench init --frappe-branch` | `version-16` |
| ERPNext | `bench get-app --branch version-16 erpnext` | `version-16` |
| Python | `actions/setup-python` `python-version` | `3.14` |
| MariaDB client | `~/.my.cnf` written before bench runs | `[client]` / `skip-ssl` |

Python is `3.14` because Frappe `version-16` declares `requires-python = ">=3.14,<3.15"`. The previous server job, on Python 3.10, stopped with `SyntaxError` on `type ConfType = ...` in that branch (PEP 695). The workflow comment records the bound `>=3.14,<3.15`.

The database service is `mariadb:10.6`. The runner installs `mariadb-client` from Ubuntu apt, which is the 11.8 client, and that client requires TLS. The 10.6 service has none. Bench opens MariaDB on its own, so a flag on the two `mariadb` commands in the workflow is not enough. The job writes `skip-ssl` under `[client]` in `~/.my.cnf`, and bench reads that file.

The same job sets Node `24` because Frappe `version-16` `package.json` sets `engines.node` to `>=24`, with `check-latest: true`. ADR-P0R-008 records that no site URL and no patch build were named, so the workflow names the branch `version-16` and does not name a commit or a `16.x.y` release. `pip install frappe-bench` names no version. The Redis services are `redis:alpine`.

On [run 48287422802](https://github.com/agilasoftph/autods/actions/runs/48287422802) (`develop`, `d960d35`, 19:03 Asia/Manila) the MariaDB client step, Setup, and Install completed with these pins. Later pushes cancelled the in-progress server runs that followed.

## The whole-tree pre-commit linter is still failing

`.github/workflows/linter.yml` was left as it was. The Frappe Linter job runs on `pull_request`, sets Python `3.10`, and calls `pre-commit/action@v3.0.0` with no `extra_args`. That action’s default is `--all-files`. It runs `pre-commit run --show-diff-on-failure --color=always --all-files`, so every hook in `.pre-commit-config.yaml` sees the whole tree. `ci.skip` in that file is `[]`, so the CI run skips nothing. The top-level `exclude` is `node_modules|.git|autods-panel`. The app tree is in scope.

Hook revisions in `.pre-commit-config.yaml` are pinned: `pre-commit-hooks` `v5.0.0`, `ruff-pre-commit` `v0.8.1`, `mirrors-prettier` `v2.7.1`, `mirrors-eslint` `v8.44.0`. The action tag is `v3.0.0`. The action then runs `pip install pre-commit` with no version. The failure is the tree.

[Run 48288632289](https://github.com/agilasoftph/autods/actions/runs/48288632289) (19:10 Asia/Manila) failed in the Frappe Linter step `pre-commit/action` with exit code 1. Vulnerable Dependency Check on that run succeeded. Semgrep did not start, because it is the next step in the same job.

`pre-commit run --all-files` on `3abda7f` exits 1 with the same hooks. `18e1b97` and `304f8d1` add markdown under `docs/autods/council/` only. Trailing-whitespace excludes markdown. Ruff, Prettier, and ESLint do not run on it.

| Hook | Result on `3abda7f` |
|---|---|
| trailing-whitespace | Failed. Rewrote `autods/service/doctype/service_inspection/service_inspection.py`. |
| check-merge-conflict, check-ast, check-json, check-toml, check-yaml, debug-statements | Passed. |
| ruff import sorter (`--select=I --fix`) | Failed. 23 import errors, all rewritten by the hook. |
| ruff | Failed. 27 errors, 10 of them fixable with `--fix`. Codes in the output include F541, UP032, UP038, UP030, B007, and RUF010. |
| ruff-format | Failed. 89 files reformatted, 290 left unchanged. |
| prettier `v2.7.1` | Failed. 58 JavaScript files rewritten. |
| eslint `v8.44.0` (`--quiet`) | Failed. `no-undef` on the `autods` name (and `autods_*` helpers) in `repair_order.js`, `repair_estimate.js`, `job_card.js`, `charges_overview.js`, `job_card_dashboard.js`, `service_datetime.js`, and `repair_service_dashboard.js`. `no-redeclare` in `charges_overview.js` and `job_card_plan_from_repair_order.js`. |

[#130](https://github.com/agilasoftph/autods/pull/130) already recorded this whole-tree failure and left the check on. A pull request that only adds a file under `docs/autods/council/` still fails Frappe Linter for these hooks.

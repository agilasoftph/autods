# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer insurance records for ADR-057.

This module does not import Frappe. The website page loads the rows and
passes the values in. The record is the claim number and the insurer already
stored on the customer's Repair Order. Currency fields are not read.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
COMPLETED = "Completed"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_INSURANCE_RECORDS = "There are no insurance records."

_VISIBLE_STATUSES = (DRAFT, SUBMITTED, COMPLETED)
_GAP = " \u00b7 "


def portal_customers(user, portal_rows) -> list[str]:
	"""Return the distinct Customer parents for this login, sorted ascending."""
	login = _login(user)
	if login in ("", "Guest"):
		return []
	found = set()
	for row in _rows(portal_rows):
		if not isinstance(row, dict):
			continue
		if _clean(row.get("user")) != login:
			continue
		if _clean(row.get("parenttype")) != "Customer":
			continue
		parent = _clean(row.get("parent"))
		if parent:
			found.add(parent)
	return sorted(found)


def visible_insurance_records(user, portal_rows, orders) -> dict:
	"""Return the portal message and one line per repair order name.

	Guest, a blank user, and a whitespace user get an empty message and no
	lines. A signed-in user with no Customer portal parent gets
	``NOT_A_PORTAL_USER``. A portal user whose orders are not loaded yet
	(``orders is None``) gets an empty message. A loaded list that produces
	no lines gets ``NO_INSURANCE_RECORDS``.
	"""
	if _login(user) in ("", "Guest"):
		return {"message": "", "orders": []}
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "orders": []}
	if orders is None:
		return {"message": "", "orders": []}
	shown = _shown_orders(customers, orders)
	if not shown:
		return {"message": NO_INSURANCE_RECORDS, "orders": []}
	return {
		"message": "",
		"orders": [{"name": row["name"], "line": _line(row)} for row in shown],
	}


def _login(user):
	if not isinstance(user, str):
		return ""
	return user.strip()


def _clean(value):
	if not isinstance(value, str):
		return ""
	return value.strip()


def _rows(value):
	if isinstance(value, list | tuple):
		return value
	return []


def _submitted(docstatus):
	return isinstance(docstatus, int) and not isinstance(docstatus, bool) and docstatus == 1


def _insurer(order):
	company = _clean(order.get("insurance_company"))
	if company:
		return company
	return _clean(order.get("insurance"))


def _accepted_orders(customers, orders):
	allowed = set(customers)
	accepted = []
	for order in _rows(orders):
		if not isinstance(order, dict):
			continue
		if not _submitted(order.get("docstatus")):
			continue
		status = _clean(order.get("status"))
		if status not in _VISIBLE_STATUSES:
			continue
		customer = _clean(order.get("customer"))
		if customer not in allowed:
			continue
		name = _clean(order.get("name"))
		claim = _clean(order.get("insurance_claim_no"))
		insurer = _insurer(order)
		if not name or (not claim and not insurer):
			continue
		accepted.append(
			{
				"name": name,
				"claim": claim,
				"insurer": insurer,
				"status": status,
			}
		)
	return accepted


def _shown_orders(customers, orders):
	accepted = _accepted_orders(customers, orders)
	accepted.sort(key=lambda row: row["name"])
	shown = []
	seen = set()
	for row in accepted:
		if row["name"] in seen:
			continue
		seen.add(row["name"])
		shown.append(row)
	return shown


def _line(row):
	return f"{row['name']}{_GAP}{row['claim']}{_GAP}{row['insurer']}{_GAP}{row['status']}"

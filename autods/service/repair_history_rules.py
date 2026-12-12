# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer repair history for ADR-055.

This module does not import Frappe. The website page loads the rows and
passes the values in. A submitted order keeps the status it had at submit,
including Draft, because that status is not rewritten on submit.
"""

import datetime

DRAFT = "Draft"
SUBMITTED = "Submitted"
COMPLETED = "Completed"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_REPAIR_HISTORY = "There is no repair history."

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


def qualifying_repair_type_codes(user, portal_rows, orders) -> list[str]:
	"""Return the repair type codes on the lines this login would see, sorted."""
	if _login(user) in ("", "Guest") or orders is None:
		return []
	customers = portal_customers(user, portal_rows)
	if not customers:
		return []
	codes = {row["repair_type"] for row in _shown_rows(customers, orders) if row["repair_type"]}
	return sorted(codes)


def visible_repair_history(user, portal_rows, orders, type_descriptions) -> dict:
	"""Return the portal message and one line per repair order name.

	Guest, a blank user, and a whitespace user get an empty message and no
	lines. A signed-in user with no Customer portal parent gets
	``NOT_A_PORTAL_USER``. A portal user whose orders are not loaded yet
	(``orders is None``) gets an empty message. A loaded list that produces
	no lines gets ``NO_REPAIR_HISTORY``.
	"""
	if _login(user) in ("", "Guest"):
		return {"message": "", "orders": []}
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "orders": []}
	if orders is None:
		return {"message": "", "orders": []}
	shown = _shown_rows(customers, orders)
	if not shown:
		return {"message": NO_REPAIR_HISTORY, "orders": []}
	descriptions = type_descriptions if isinstance(type_descriptions, dict) else {}
	return {
		"message": "",
		"orders": [{"name": row["name"], "line": _line(row, descriptions)} for row in shown],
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


def _repair_day(value):
	if isinstance(value, datetime.datetime):
		return value.date()
	if isinstance(value, datetime.date):
		return value
	if not isinstance(value, str):
		return None
	text = value.strip()
	if not text:
		return None
	try:
		return datetime.datetime.fromisoformat(text).date()
	except ValueError:
		return None


def _accepted_orders(customers, orders):
	customer_ids = set(customers)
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
		if customer not in customer_ids:
			continue
		name = _clean(order.get("name"))
		if not name:
			continue
		accepted.append(
			{
				"name": name,
				"day": _repair_day(order.get("repair_date")),
				"repair_type": _clean(order.get("repair_type")),
				"status": status,
			}
		)
	return accepted


def _history_key(row):
	day = row["day"]
	if day is None:
		return (1, 0, row["name"])
	return (0, -day.toordinal(), row["name"])


def _shown_rows(customers, orders):
	accepted = _accepted_orders(customers, orders)
	accepted.sort(key=_history_key)
	shown = []
	seen = set()
	for row in accepted:
		if row["name"] in seen:
			continue
		seen.add(row["name"])
		shown.append(row)
	return shown


def _label(code, type_descriptions):
	if not code:
		return ""
	if code not in type_descriptions:
		return code
	raw = type_descriptions[code]
	if not isinstance(raw, str):
		return code
	text = raw.strip()
	if not text:
		return code
	return text


def _line(row, type_descriptions):
	shown_date = "" if row["day"] is None else row["day"].isoformat()
	label = _label(row["repair_type"], type_descriptions)
	return f"{row['name']}{_GAP}{shown_date}{_GAP}{label}{_GAP}{row['status']}"

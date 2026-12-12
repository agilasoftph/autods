# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer next PMS for ADR-059.

This module does not import Frappe. The website page loads the rows and
passes the values in, including the site date. A submitted order keeps the
typed date, because submit leaves the field alone.
"""

import datetime

DRAFT = "Draft"
SUBMITTED = "Submitted"
COMPLETED = "Completed"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_NEXT_PMS = "There is no next PMS."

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


def visible_next_pms(user, portal_rows, orders, today) -> dict:
	"""Return the portal message and one next PMS line.

	Guest, a blank user, a whitespace user, and a non-string user get an
	empty message and an empty line. A signed-in user with no Customer
	portal parent gets ``NOT_A_PORTAL_USER``. A portal user whose orders
	are not loaded yet (``orders is None``) gets an empty message. A loaded
	list that produces no date on or after ``today`` gets ``NO_NEXT_PMS``.
	An unreadable ``today`` on a loaded list gets ``NO_NEXT_PMS``.
	"""
	if _login(user) in ("", "Guest"):
		return _blank()
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "line": ""}
	if orders is None:
		return _blank()
	today_day = _calendar_day(today)
	if today_day is None:
		return {"message": NO_NEXT_PMS, "line": ""}
	winner = _winner(customers, orders, today_day)
	if winner is None:
		return {"message": NO_NEXT_PMS, "line": ""}
	name, day = winner
	return {"message": "", "line": _line(name, day)}


def _blank():
	return {"message": "", "line": ""}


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


def _calendar_day(value):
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


def _qualifying(order, customer_ids):
	if not isinstance(order, dict):
		return None
	if not _submitted(order.get("docstatus")):
		return None
	if order.get("status") not in _VISIBLE_STATUSES:
		return None
	customer = _clean(order.get("customer"))
	if customer not in customer_ids:
		return None
	name = _clean(order.get("name"))
	if not name:
		return None
	day = _calendar_day(order.get("next_pms_date"))
	if day is None:
		return None
	return name, day


def _winner(customers, orders, today_day):
	"""Return ``(name, day)`` for the earliest competing date, or None.

	Every readable date on a name is considered. The minimum date for that
	name is what competes, and only when it is on or after ``today_day``.
	The same date on two names keeps the name that sorts first.
	"""
	customer_ids = set(customers)
	earliest = {}
	for order in _rows(orders):
		parsed = _qualifying(order, customer_ids)
		if parsed is None:
			continue
		name, day = parsed
		held = earliest.get(name)
		if held is None or day < held:
			earliest[name] = day
	ready = [(name, day) for name, day in earliest.items() if day >= today_day]
	if not ready:
		return None
	return min(ready, key=lambda item: (item[1], item[0]))


def _line(name, day):
	return f"{name}{_GAP}{day.isoformat()}"

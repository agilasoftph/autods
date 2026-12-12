# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer warranty details for ADR-056.

This module does not import Frappe. The website page loads the rows and
passes the values in. A Warranty Claim has no customer field. The Repair
Order named on the claim is the owner check. The unit's document name is
not shown. The linked invoice is the money document, so it is not shown.
"""

import datetime

SUBMITTED = "Submitted"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_WARRANTY_DETAILS = "There are no warranty details."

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


def portal_repair_order_names(user, portal_rows, repair_orders) -> list[str]:
	"""Return the repair order names this login owns, sorted ascending."""
	if _login(user) in ("", "Guest") or repair_orders is None:
		return []
	return sorted(_order_map(portal_customers(user, portal_rows), repair_orders))


def visible_warranty_details(user, portal_rows, claims, repair_orders) -> dict:
	"""Return the portal message and one line per warranty claim name.

	Guest, a blank user, and a whitespace user get an empty message and no
	lines. A signed-in user with no Customer portal parent gets
	``NOT_A_PORTAL_USER``. A portal user whose claims are not loaded yet
	(``claims is None``) gets an empty message. A loaded list that produces
	no lines gets ``NO_WARRANTY_DETAILS``.
	"""
	if _login(user) in ("", "Guest"):
		return {"message": "", "claims": []}
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "claims": []}
	if claims is None:
		return {"message": "", "claims": []}
	shown = _shown_claims(customers, claims, repair_orders)
	if not shown:
		return {"message": NO_WARRANTY_DETAILS, "claims": []}
	return {
		"message": "",
		"claims": [{"name": row["name"], "line": _line(row)} for row in shown],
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


def _failure_day(value):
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


def _coverage(value):
	if not isinstance(value, str):
		return ""
	return value.strip()


def _order_map(customers, repair_orders):
	allowed = set(customers)
	found = {}
	for order in _rows(repair_orders):
		if not isinstance(order, dict):
			continue
		name = _clean(order.get("name"))
		customer = _clean(order.get("customer"))
		if not name or customer not in allowed:
			continue
		if name in found:
			continue
		found[name] = {
			"day": _failure_day(order.get("failure_date")),
			"coverage": _coverage(order.get("coverage")),
		}
	return found


def _accepted_claims(customers, claims, repair_orders):
	orders = _order_map(customers, repair_orders)
	accepted = []
	for claim in _rows(claims):
		if not isinstance(claim, dict):
			continue
		if not _submitted(claim.get("docstatus")):
			continue
		if _clean(claim.get("status")) != SUBMITTED:
			continue
		name = _clean(claim.get("name"))
		repair_order = _clean(claim.get("repair_order"))
		if not name or repair_order not in orders:
			continue
		order = orders[repair_order]
		accepted.append(
			{
				"name": name,
				"repair_order": repair_order,
				"day": order["day"],
				"coverage": order["coverage"],
				"status": SUBMITTED,
			}
		)
	return accepted


def _history_key(row):
	day = row["day"]
	if day is None:
		return (1, 0, row["name"])
	return (0, -day.toordinal(), row["name"])


def _shown_claims(customers, claims, repair_orders):
	accepted = _accepted_claims(customers, claims, repair_orders)
	accepted.sort(key=_history_key)
	shown = []
	seen = set()
	for row in accepted:
		if row["name"] in seen:
			continue
		seen.add(row["name"])
		shown.append(row)
	return shown


def _line(row):
	shown_date = "" if row["day"] is None else row["day"].isoformat()
	return f"{row['name']}{_GAP}{row['repair_order']}{_GAP}{shown_date}{_GAP}{row['coverage']}{_GAP}{row['status']}"

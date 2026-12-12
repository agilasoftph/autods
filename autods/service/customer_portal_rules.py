# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer portal home for ADR-061.

This module does not import Frappe. The website page loads the rows and
passes the values in, including the site date. The unit document name is
not part of a line. Cards are routes. Counts are integers.
"""

import datetime

DRAFT = "Draft"
SUBMITTED = "Submitted"
COMPLETED = "Completed"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_VEHICLES = "There are no vehicles."
VEHICLE = "Vehicle"

_VISIBLE_STATUSES = (DRAFT, SUBMITTED, COMPLETED)
_UNIT_STATUSES = ("Available", "Reserved", "Sold", "In Service")
_APPOINTMENT_STATUSES = (
	"Scheduled",
	"Confirmed",
	"In Progress",
	"Completed",
	"No-show",
	"Cancelled",
)
_GAP = " \u00b7 "
COUNT_LABELS = (
	"Vehicles",
	"Repair orders",
	"Warranty claims",
	"Insurance records",
	"Appointments",
	"Next PMS",
	"Notices",
)
CARDS = (
	("Repair History", "/repair-history"),
	("Warranty Details", "/warranty-details"),
	("Insurance Records", "/insurance-records"),
	("Appointment Request", "/appointment-request"),
	("Next PMS", "/next-pms"),
	("Customer Notices", "/customer-notice"),
)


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


def referenced_unit_names(user, portal_rows, units, orders, appointments) -> list[str]:
	"""Return unit names on this login's orders or appointments that are not loaded yet."""
	if _login(user) in ("", "Guest") or orders is None or appointments is None:
		return []
	customers = portal_customers(user, portal_rows)
	if not customers:
		return []
	owned = set(_unit_map(units))
	wanted = set()
	for order in _rows(orders):
		if not _repair_name(order, customers):
			continue
		unit_name = _clean(order.get("vehicle_unit"))
		if unit_name and unit_name not in owned:
			wanted.add(unit_name)
	for appointment in _appointments(customers, appointments):
		unit_name = appointment["vehicle_unit"]
		if unit_name and unit_name not in owned:
			wanted.add(unit_name)
	return sorted(wanted)


def portal_repair_order_names(user, portal_rows, orders) -> list[str]:
	"""Return the repair order names this login's warranty count may use."""
	if _login(user) in ("", "Guest") or orders is None:
		return []
	customers = portal_customers(user, portal_rows)
	if not customers:
		return []
	return sorted(_repair_names(customers, orders))


def visible_customer_portal(
	user,
	portal_rows,
	units,
	orders,
	appointments,
	claims,
	notices,
	appointment_customers,
	invoice_customers,
	today,
) -> dict:
	"""Return the home message, vehicle lines, counts, one date, and the cards.

	Guest, a blank user, and a whitespace user get an empty message and no
	cards. A signed-in user with no Customer portal parent gets
	``NOT_A_PORTAL_USER`` and no cards. A portal user whose records are not
	loaded yet (any of the five lists is ``None``) gets an empty message.
	A loaded list with no vehicle gets ``NO_VEHICLES`` and still gets the
	cards.
	"""
	if _login(user) in ("", "Guest"):
		return _empty()
	customers = portal_customers(user, portal_rows)
	if not customers:
		result = _empty()
		result["message"] = NOT_A_PORTAL_USER
		return result
	if any(item is None for item in (units, orders, appointments, claims, notices)):
		return _empty()
	vehicles = _vehicles(customers, units, orders, appointments)
	repair_names = _repair_names(customers, orders)
	next_names, next_day = _next_pms(customers, orders, today)
	counts = (
		len(vehicles),
		len(repair_names),
		_warranty_count(repair_names, claims),
		len(_insurance_names(customers, orders)),
		len(_appointments(customers, appointments)),
		len(next_names),
		_notice_count(customers, notices, appointment_customers, invoice_customers),
	)
	details = []
	if next_day is not None:
		details.append({"line": f"Next PMS{_GAP}{next_day.isoformat()}"})
	return {
		"message": "",
		"vehicles_message": "" if vehicles else NO_VEHICLES,
		"vehicles": [{"line": row["line"]} for row in vehicles],
		"counts": [
			{"label": label, "count": count} for label, count in zip(COUNT_LABELS, counts, strict=True)
		],
		"details": details,
		"cards": [{"title": title, "route": route} for title, route in CARDS],
	}


def _empty():
	return {
		"message": "",
		"vehicles_message": "",
		"vehicles": [],
		"counts": [],
		"details": [],
		"cards": [],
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


def _year(value):
	if isinstance(value, bool):
		return ""
	if isinstance(value, int):
		return str(value) if value > 0 else ""
	text = _clean(value)
	if text.isdigit():
		number = int(text)
		return str(number) if number > 0 else ""
	return ""


def _repair_name(order, customers):
	if not isinstance(order, dict):
		return ""
	if not _submitted(order.get("docstatus")):
		return ""
	if _clean(order.get("status")) not in _VISIBLE_STATUSES:
		return ""
	if _clean(order.get("customer")) not in set(customers):
		return ""
	return _clean(order.get("name"))


def _repair_names(customers, orders):
	found = set()
	for order in _rows(orders):
		name = _repair_name(order, customers)
		if name:
			found.add(name)
	return found


def _has_insurance(order):
	if _clean(order.get("insurance_claim_no")):
		return True
	if _clean(order.get("insurance_company")):
		return True
	return bool(_clean(order.get("insurance")))


def _insurance_names(customers, orders):
	found = set()
	for order in _rows(orders):
		name = _repair_name(order, customers)
		if name and _has_insurance(order):
			found.add(name)
	return found


def _pms_pair(order, customers):
	if not isinstance(order, dict) or not _submitted(order.get("docstatus")):
		return None
	if order.get("status") not in _VISIBLE_STATUSES:
		return None
	if _clean(order.get("customer")) not in set(customers):
		return None
	name = _clean(order.get("name"))
	day = _calendar_day(order.get("next_pms_date"))
	if not name or day is None:
		return None
	return name, day


def _next_pms(customers, orders, today):
	today_day = _calendar_day(today)
	if today_day is None:
		return set(), None
	earliest = {}
	for order in _rows(orders):
		parsed = _pms_pair(order, customers)
		if parsed is None:
			continue
		name, day = parsed
		held = earliest.get(name)
		if held is None or day < held:
			earliest[name] = day
	ready = {name: day for name, day in earliest.items() if day >= today_day}
	if not ready:
		return set(), None
	return set(ready), min(ready.values())


def _appointments(customers, appointments):
	allowed = set(customers)
	chosen = []
	seen = set()
	for row in _rows(appointments):
		if not isinstance(row, dict):
			continue
		docstatus = row.get("docstatus")
		if not isinstance(docstatus, int) or isinstance(docstatus, bool) or docstatus not in (0, 1, 2):
			continue
		if _clean(row.get("status")) not in _APPOINTMENT_STATUSES:
			continue
		if _clean(row.get("customer")) not in allowed:
			continue
		name = _clean(row.get("name"))
		if not name or name in seen:
			continue
		seen.add(name)
		chosen.append({"name": name, "vehicle_unit": _clean(row.get("vehicle_unit"))})
	return chosen


def _warranty_count(repair_names, claims):
	allowed = set(repair_names)
	seen = set()
	for claim in _rows(claims):
		if not isinstance(claim, dict) or not _submitted(claim.get("docstatus")):
			continue
		if _clean(claim.get("status")) != SUBMITTED:
			continue
		name = _clean(claim.get("name"))
		repair_order = _clean(claim.get("repair_order"))
		if not name or repair_order not in allowed or name in seen:
			continue
		seen.add(name)
	return len(seen)


def _notice_count(customers, notices, appointment_customers, invoice_customers):
	allowed = set(customers)
	appointments = appointment_customers if isinstance(appointment_customers, dict) else {}
	invoices = invoice_customers if isinstance(invoice_customers, dict) else {}
	seen = set()
	for notice in _rows(notices):
		if not isinstance(notice, dict) or notice.get("docstatus") != 1:
			continue
		name = _clean(notice.get("name"))
		if not name or name in seen:
			continue
		appointment = _clean(notice.get("service_appointment"))
		invoice = _clean(notice.get("sales_invoice"))
		if bool(appointment) == bool(invoice):
			continue
		if appointment:
			customer = _clean(appointments.get(appointment))
		else:
			customer = _clean(invoices.get(invoice))
		if not customer or customer not in allowed:
			continue
		seen.add(name)
	return len(seen)


def _unit_map(units):
	found = {}
	for unit in _rows(units):
		if not isinstance(unit, dict):
			continue
		name = _clean(unit.get("name"))
		if not name or name in found:
			continue
		found[name] = unit
	return found


def _vehicle_line(unit):
	parts = [_clean(unit.get(key)) for key in ("make", "model", "variant")]
	parts = [part for part in parts if part]
	year = _year(unit.get("year_model"))
	if year:
		parts.append(year)
	color = _clean(unit.get("color"))
	if color:
		parts.append(color)
	status = _clean(unit.get("status"))
	if status in _UNIT_STATUSES:
		parts.append(status)
	if not parts:
		return VEHICLE
	return _GAP.join(parts)


def _vehicles(customers, units, orders, appointments):
	mapped = _unit_map(units)
	chosen = set()
	allowed = set(customers)
	for name, unit in mapped.items():
		if _clean(unit.get("customer")) in allowed:
			chosen.add(name)
	for order in _rows(orders):
		if not _repair_name(order, customers):
			continue
		unit_name = _clean(order.get("vehicle_unit"))
		if unit_name in mapped:
			chosen.add(unit_name)
	for appointment in _appointments(customers, appointments):
		unit_name = appointment["vehicle_unit"]
		if unit_name in mapped:
			chosen.add(unit_name)
	rows = [{"line": _vehicle_line(mapped[name]), "name": name} for name in chosen]
	rows.sort(key=lambda row: (row["line"], row["name"]))
	return rows

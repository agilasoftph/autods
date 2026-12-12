# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer appointment request for ADR-058.

This module does not import Frappe. The website page loads the portal rows
and passes the posted values in. A request stays a draft Service Appointment
with status Scheduled. The desk confirms it by submitting. Next PMS is not
stored, so this module does not invent a date for it.
"""

import datetime

SCHEDULED = "Scheduled"
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."
NO_APPOINTMENT_REQUESTS = "There are no appointment requests."
CHOOSE_CUSTOMER = "Choose one of your customers."
NEED_DATE = "Enter an appointment date."
NEED_TIMES = "Enter a start time and an end time."
END_AFTER_START = "End Time must be after Start Time."
SUBJECT_TOO_LONG = "Subject is too long."
SERIES = "SA-.#########"
SUBJECT_LIMIT = 140

_STATUSES = (
	"Scheduled",
	"Confirmed",
	"In Progress",
	"Completed",
	"No-show",
	"Cancelled",
)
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


def appointment_request(user, portal_rows, posted) -> dict:
	"""Return whether the page shows a form and the draft fields to insert.

	``posted is None`` is a visit with no submit. A returned ``appointment``
	is the only document the page may insert. It is a draft. This function
	does not insert it.
	"""
	if _login(user) in ("", "Guest"):
		return {"message": "", "show_form": False, "appointment": None}
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "show_form": False, "appointment": None}
	if posted is None:
		return {"message": "", "show_form": True, "appointment": None}
	if not isinstance(posted, dict):
		return {"message": CHOOSE_CUSTOMER, "show_form": True, "appointment": None}
	customer = _chosen_customer(customers, posted.get("customer"))
	if not customer:
		return {"message": CHOOSE_CUSTOMER, "show_form": True, "appointment": None}
	day = _calendar_day(posted.get("appointment_date"))
	if day is None:
		return {"message": NEED_DATE, "show_form": True, "appointment": None}
	start = _clock(posted.get("appointment_start_time"))
	end = _clock(posted.get("appointment_end_time"))
	if start is None or end is None:
		return {"message": NEED_TIMES, "show_form": True, "appointment": None}
	if end <= start:
		return {"message": END_AFTER_START, "show_form": True, "appointment": None}
	subject = posted.get("subject")
	if subject is None or (isinstance(subject, str) and not subject.strip()):
		subject_text = ""
	elif not isinstance(subject, str):
		return {"message": SUBJECT_TOO_LONG, "show_form": True, "appointment": None}
	else:
		subject_text = subject.strip()
		if len(subject_text) > SUBJECT_LIMIT:
			return {"message": SUBJECT_TOO_LONG, "show_form": True, "appointment": None}
	appointment = {
		"doctype": "Service Appointment",
		"naming_series": SERIES,
		"customer": customer,
		"appointment_date": day.isoformat(),
		"appointment_start_time": _clock_text(start),
		"appointment_end_time": _clock_text(end),
		"expected_completion_date": day.isoformat(),
		"status": SCHEDULED,
	}
	if subject_text:
		appointment["subject"] = subject_text
	return {"message": "", "show_form": True, "appointment": appointment}


def visible_appointment_requests(user, portal_rows, appointments) -> dict:
	"""Return the lines this login may see. ``appointments is None`` is not loaded."""
	if _login(user) in ("", "Guest"):
		return {"message": "", "appointments": []}
	customers = portal_customers(user, portal_rows)
	if not customers:
		return {"message": NOT_A_PORTAL_USER, "appointments": []}
	if appointments is None:
		return {"message": "", "appointments": []}
	shown = _shown(customers, appointments)
	if not shown:
		return {"message": NO_APPOINTMENT_REQUESTS, "appointments": []}
	return {
		"message": "",
		"appointments": [{"name": row["name"], "line": _line(row)} for row in shown],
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


def _chosen_customer(customers, posted):
	chosen = _clean(posted)
	if chosen in customers:
		return chosen
	if not chosen and len(customers) == 1:
		return customers[0]
	return ""


def _calendar_day(value):
	if isinstance(value, datetime.datetime):
		return value.date()
	if isinstance(value, datetime.date):
		return value
	text = _clean(value)
	if not text:
		return None
	try:
		return datetime.date.fromisoformat(text[:10])
	except ValueError:
		return None


def _clock(value):
	if isinstance(value, datetime.time):
		return (value.hour, value.minute, value.second)
	text = _clean(value)
	if not text:
		return None
	parts = text.split(":")
	if len(parts) not in (2, 3):
		return None
	try:
		numbers = [int(part) for part in parts]
	except ValueError:
		return None
	if len(numbers) == 2:
		numbers.append(0)
	hour, minute, second = numbers
	if hour > 23 or minute > 59 or second > 59 or min(numbers) < 0:
		return None
	return (hour, minute, second)


def _clock_text(parts):
	hour, minute, second = parts
	return f"{hour:02d}:{minute:02d}:{second:02d}"


def _stored_day(value):
	return _calendar_day(value)


def _accepted(customers, appointments):
	allowed = set(customers)
	accepted = []
	for row in _rows(appointments):
		if not isinstance(row, dict):
			continue
		docstatus = row.get("docstatus")
		if not isinstance(docstatus, int) or isinstance(docstatus, bool) or docstatus not in (0, 1, 2):
			continue
		status = _clean(row.get("status"))
		if status not in _STATUSES:
			continue
		customer = _clean(row.get("customer"))
		if customer not in allowed:
			continue
		name = _clean(row.get("name"))
		if not name:
			continue
		accepted.append({"name": name, "day": _stored_day(row.get("appointment_date")), "status": status})
	return accepted


def _sort_key(row):
	if row["day"] is None:
		return (1, 0, row["name"])
	return (0, -row["day"].toordinal(), row["name"])


def _shown(customers, appointments):
	accepted = _accepted(customers, appointments)
	accepted.sort(key=_sort_key)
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
	return f"{row['name']}{_GAP}{shown_date}{_GAP}{row['status']}"

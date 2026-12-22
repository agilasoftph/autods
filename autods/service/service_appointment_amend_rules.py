# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Amended Service Appointment starts as a new Scheduled booking.

This module does not import Frappe. Amend copies the cancelled appointment.
Status and Cancellation Reason are not copied. A draft that still names the
cancelled appointment and is blank or Cancelled becomes Scheduled.
"""


def amended_draft_status(docstatus, amended_from, status):
	"""Return Scheduled for a blank or Cancelled amended draft. Otherwise keep status."""
	if _docstatus(docstatus) != 0:
		return status
	if not _text(amended_from):
		return status
	current = _text(status)
	if current in ("", "Cancelled"):
		return "Scheduled"
	return status


def amended_draft_cancellation_reason(is_new, amended_from, reason):
	"""Clear Cancellation Reason on a new amended draft. Otherwise keep the reason."""
	if is_new and _text(amended_from):
		return ""
	return reason


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()


def _docstatus(value):
	if isinstance(value, bool) or not isinstance(value, int):
		return None
	return value

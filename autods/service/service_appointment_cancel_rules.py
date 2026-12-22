# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Cancellation reason for a submitted Service Appointment.

This module does not import Frappe. The desk asks for the reason when the
advisor cancels. The controller stores that text, then cancel proceeds.
The reason is shown after the appointment is cancelled.
"""


class ServiceAppointmentCancelError(Exception):
	"""The Service Appointment cannot be cancelled with this reason."""


def cleaned_cancellation_reason(reason):
	"""Return the cancellation reason, or raise when it is blank."""
	text = _text(reason)
	if not text:
		raise ServiceAppointmentCancelError("Enter a cancellation reason.")
	return text


def show_cancellation_reason(docstatus):
	"""Show the stored reason only after the appointment is cancelled."""
	return _docstatus(docstatus) == 2


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()


def _docstatus(value):
	if isinstance(value, bool) or not isinstance(value, int):
		return None
	return value

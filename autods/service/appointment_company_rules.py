# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Keep a Service Appointment company on the estimate and the repair order."""


def appointment_company(company, user_default, is_new):
	"""Keep a company already stored on the appointment.

	The user default applies only when a new appointment has no company yet.
	An existing appointment with a blank company stays blank.
	"""
	stored = _text(company)
	if stored:
		return stored
	if is_new:
		return _text(user_default) or None
	return None


def child_company(appointment_company_value):
	"""Use the appointment company on a Repair Estimate or Repair Order.

	This does not read a user default and does not look at who owns the vehicle.
	"""
	return _text(appointment_company_value) or None


def _text(value):
	if not isinstance(value, str):
		return ""
	return value.strip()

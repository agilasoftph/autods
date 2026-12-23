# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One Repair Order per Service Appointment for ADR-162.

This module does not import Frappe. It returns the Repair Order name an
appointment already has. It does not write a link, a charge, or an amount.
A blank name is ignored. The first stored name wins: the appointment link,
then the linked estimate, then a Repair Order that already names the
appointment.
"""


def _text(value):
	if value is None:
		return ""
	return str(value).strip()


def existing_appointment_repair_order(appointment_order, estimate_order, order_names):
	"""Return the Repair Order this appointment already has, or None.

	``order_names`` is the list of Repair Order names that already store this
	appointment, earliest first. A blank name is ignored.
	"""
	for value in (appointment_order, estimate_order):
		name = _text(value)
		if name:
			return name
	for value in order_names or []:
		name = _text(value)
		if name:
			return name
	return None

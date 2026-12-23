# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment Vehicle Unit company check for ADR-141.

This module does not import Frappe. It does not return a company to write on
the appointment or the Vehicle Unit. An appointment with no Vehicle Unit is
left alone. A blank company is not filled from the other document.
"""


class AppointmentUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Service Appointment."""


def check_appointment_unit_company(
	unit_name, unit_company, appointment_company, unit_found
):
	"""Raise AppointmentUnitCompanyError when the named Vehicle Unit must not be used.

	Return None when the appointment may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise AppointmentUnitCompanyError(f"Vehicle Unit {name} was not found.")
	unit_company = (unit_company or "").strip()
	appointment_company = (appointment_company or "").strip()
	if unit_company and appointment_company and unit_company != appointment_company:
		raise AppointmentUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Service Appointment for {appointment_company}."
		)
	return None

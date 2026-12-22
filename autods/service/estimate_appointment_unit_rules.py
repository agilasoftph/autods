# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate Service Appointment unit check for ADR-120.

This module does not import Frappe. It does not return a unit to write on
the estimate or the appointment. An estimate with no Service Appointment is
left alone. A blank unit is not filled from the other document.
"""


class EstimateAppointmentUnitError(Exception):
	"""This Service Appointment cannot be used on this Repair Estimate."""


def check_estimate_appointment_unit(
	appointment_name, appointment_unit, estimate_unit, appointment_found
):
	"""Raise EstimateAppointmentUnitError when the named appointment must not be used.

	Return None when the estimate may continue. A blank appointment name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (appointment_name or "").strip()
	if not name:
		return None
	if not appointment_found:
		raise EstimateAppointmentUnitError(f"Service Appointment {name} was not found.")
	appointment_unit = (appointment_unit or "").strip()
	estimate_unit = (estimate_unit or "").strip()
	if appointment_unit and estimate_unit and appointment_unit != estimate_unit:
		raise EstimateAppointmentUnitError(
			f"Service Appointment {name} names Vehicle Unit {appointment_unit} and cannot be used on a Repair Estimate for Vehicle Unit {estimate_unit}."
		)
	return None

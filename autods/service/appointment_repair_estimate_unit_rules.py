# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment Repair Estimate unit check for ADR-152.

This module does not import Frappe. It does not return a unit to write on
the appointment or the Repair Estimate. An appointment with no Repair Estimate
is left alone. A blank unit is not filled from the other document.
"""


class AppointmentRepairEstimateUnitError(Exception):
	"""This Repair Estimate cannot be used on this Service Appointment."""


def check_appointment_repair_estimate_unit(
	estimate_name, estimate_unit, appointment_unit, estimate_found
):
	"""Raise AppointmentRepairEstimateUnitError when the named estimate must not be used.

	Return None when the appointment may continue. A blank estimate name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (estimate_name or "").strip()
	if not name:
		return None
	if not estimate_found:
		raise AppointmentRepairEstimateUnitError(f"Repair Estimate {name} was not found.")
	estimate_unit = (estimate_unit or "").strip()
	appointment_unit = (appointment_unit or "").strip()
	if estimate_unit and appointment_unit and estimate_unit != appointment_unit:
		raise AppointmentRepairEstimateUnitError(
			f"Repair Estimate {name} names Vehicle Unit {estimate_unit} and cannot be used on a Service Appointment for Vehicle Unit {appointment_unit}."
		)
	return None

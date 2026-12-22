# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment Repair Estimate company check for ADR-153.

This module does not import Frappe. It does not return a company to write on
the appointment or the Repair Estimate. An appointment with no Repair Estimate
is left alone. A blank company is not filled from the other document.
"""


class AppointmentRepairEstimateCompanyError(Exception):
	"""This Repair Estimate cannot be used on this Service Appointment."""


def check_appointment_repair_estimate_company(
	estimate_name, estimate_company, appointment_company, estimate_found
):
	"""Raise AppointmentRepairEstimateCompanyError when the named estimate must not be used.

	Return None when the appointment may continue. A blank estimate name returns None.
	A blank company is not filled from the other document.
	"""
	name = (estimate_name or "").strip()
	if not name:
		return None
	if not estimate_found:
		raise AppointmentRepairEstimateCompanyError(f"Repair Estimate {name} was not found.")
	estimate_company = (estimate_company or "").strip()
	appointment_company = (appointment_company or "").strip()
	if estimate_company and appointment_company and estimate_company != appointment_company:
		raise AppointmentRepairEstimateCompanyError(
			f"Repair Estimate {name} belongs to {estimate_company} and cannot be used on a Service Appointment for {appointment_company}."
		)
	return None

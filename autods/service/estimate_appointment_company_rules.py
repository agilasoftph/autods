# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate Service Appointment company check for ADR-119.

This module does not import Frappe. It does not return a company to write on
the estimate or the appointment. An estimate with no Service Appointment is
left alone. A blank company is not filled from the other document.
"""


class EstimateAppointmentCompanyError(Exception):
	"""This Service Appointment cannot be used on this Repair Estimate."""


def check_estimate_appointment_company(
	appointment_name, appointment_company, estimate_company, appointment_found
):
	"""Raise EstimateAppointmentCompanyError when the named appointment must not be used.

	Return None when the estimate may continue. A blank appointment name returns None.
	A blank company is not filled from the other document.
	"""
	name = (appointment_name or "").strip()
	if not name:
		return None
	if not appointment_found:
		raise EstimateAppointmentCompanyError(f"Service Appointment {name} was not found.")
	appointment_company = (appointment_company or "").strip()
	estimate_company = (estimate_company or "").strip()
	if appointment_company and estimate_company and appointment_company != estimate_company:
		raise EstimateAppointmentCompanyError(
			f"Service Appointment {name} belongs to {appointment_company} and cannot be used on a Repair Estimate for {estimate_company}."
		)
	return None

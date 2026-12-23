# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment Repair Order company check for ADR-136.

This module does not import Frappe. It does not return a company to write on
the appointment or the Repair Order. An appointment with no Repair Order is
left alone. A blank company is not filled from the other document.
"""


class AppointmentRepairOrderCompanyError(Exception):
	"""This Repair Order cannot be used on this Service Appointment."""


def check_appointment_repair_order_company(
	order_name, order_company, appointment_company, order_found
):
	"""Raise AppointmentRepairOrderCompanyError when the named order must not be used.

	Return None when the appointment may continue. A blank Repair Order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise AppointmentRepairOrderCompanyError(f"Repair Order {name} was not found.")
	order_company = (order_company or "").strip()
	appointment_company = (appointment_company or "").strip()
	if order_company and appointment_company and order_company != appointment_company:
		raise AppointmentRepairOrderCompanyError(
			f"Repair Order {name} belongs to {order_company} and cannot be used on a Service Appointment for {appointment_company}."
		)
	return None

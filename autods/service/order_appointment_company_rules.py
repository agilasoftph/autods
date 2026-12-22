# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order Service Appointment company check for ADR-121.

This module does not import Frappe. It does not return a company to write on
the order or the appointment. An order with no Service Appointment is left
alone. A blank company is not filled from the other document.
"""


class OrderAppointmentCompanyError(Exception):
	"""This Service Appointment cannot be used on this Repair Order."""


def check_order_appointment_company(
	appointment_name, appointment_company, order_company, appointment_found
):
	"""Raise OrderAppointmentCompanyError when the named appointment must not be used.

	Return None when the order may continue. A blank appointment name returns None.
	A blank company is not filled from the other document.
	"""
	name = (appointment_name or "").strip()
	if not name:
		return None
	if not appointment_found:
		raise OrderAppointmentCompanyError(f"Service Appointment {name} was not found.")
	appointment_company = (appointment_company or "").strip()
	order_company = (order_company or "").strip()
	if appointment_company and order_company and appointment_company != order_company:
		raise OrderAppointmentCompanyError(
			f"Service Appointment {name} belongs to {appointment_company} and cannot be used on a Repair Order for {order_company}."
		)
	return None

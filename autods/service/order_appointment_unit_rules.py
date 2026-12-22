# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order Service Appointment unit check for ADR-122.

This module does not import Frappe. It does not return a unit to write on
the order or the appointment. An order with no Service Appointment is
left alone. A blank unit is not filled from the other document.
"""


class OrderAppointmentUnitError(Exception):
	"""This Service Appointment cannot be used on this Repair Order."""


def check_order_appointment_unit(
	appointment_name, appointment_unit, order_unit, appointment_found
):
	"""Raise OrderAppointmentUnitError when the named appointment must not be used.

	Return None when the order may continue. A blank appointment name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (appointment_name or "").strip()
	if not name:
		return None
	if not appointment_found:
		raise OrderAppointmentUnitError(f"Service Appointment {name} was not found.")
	appointment_unit = (appointment_unit or "").strip()
	order_unit = (order_unit or "").strip()
	if appointment_unit and order_unit and appointment_unit != order_unit:
		raise OrderAppointmentUnitError(
			f"Service Appointment {name} names Vehicle Unit {appointment_unit} and cannot be used on a Repair Order for Vehicle Unit {order_unit}."
		)
	return None

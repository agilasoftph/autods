# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Service Appointment Repair Order unit check for ADR-150.

This module does not import Frappe. It does not return a unit to write on
the appointment or the Repair Order. An appointment with no Repair Order is
left alone. A blank unit is not filled from the other document.
"""


class AppointmentRepairOrderUnitError(Exception):
	"""This Repair Order cannot be used on this Service Appointment."""


def check_appointment_repair_order_unit(
	order_name, order_unit, appointment_unit, order_found
):
	"""Raise AppointmentRepairOrderUnitError when the named order must not be used.

	Return None when the appointment may continue. A blank order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise AppointmentRepairOrderUnitError(f"Repair Order {name} was not found.")
	order_unit = (order_unit or "").strip()
	appointment_unit = (appointment_unit or "").strip()
	if order_unit and appointment_unit and order_unit != appointment_unit:
		raise AppointmentRepairOrderUnitError(
			f"Repair Order {name} names Vehicle Unit {order_unit} and cannot be used on a Service Appointment for Vehicle Unit {appointment_unit}."
		)
	return None

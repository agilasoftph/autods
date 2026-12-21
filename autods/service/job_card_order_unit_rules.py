# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card Repair Order unit check for ADR-113.

This module does not import Frappe. It does not return a unit to write on
the Job Card or the Repair Order. A Job Card with no Repair Order is left
alone. A blank unit is not filled from the other document.
"""


class JobCardOrderUnitError(Exception):
	"""This Repair Order cannot be used on this Job Card."""


def check_job_card_order_unit(order_name, order_unit, job_card_unit, order_found):
	"""Raise JobCardOrderUnitError when the named order must not be used.

	Return None when the Job Card may continue. A blank order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise JobCardOrderUnitError(f"Repair Order {name} was not found.")
	order_unit = (order_unit or "").strip()
	job_card_unit = (job_card_unit or "").strip()
	if order_unit and job_card_unit and order_unit != job_card_unit:
		raise JobCardOrderUnitError(
			f"Repair Order {name} names Vehicle Unit {order_unit} and cannot be used on a Job Card for Vehicle Unit {job_card_unit}."
		)
	return None

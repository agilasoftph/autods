# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate Repair Order unit check for ADR-149.

This module does not import Frappe. It does not return a unit to write on
the estimate or the Repair Order. An estimate with no Repair Order is left
alone. A blank unit is not filled from the other document.
"""


class EstimateRepairOrderUnitError(Exception):
	"""This Repair Order cannot be used on this Repair Estimate."""


def check_estimate_repair_order_unit(order_name, order_unit, estimate_unit, order_found):
	"""Raise EstimateRepairOrderUnitError when the named order must not be used.

	Return None when the estimate may continue. A blank order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise EstimateRepairOrderUnitError(f"Repair Order {name} was not found.")
	order_unit = (order_unit or "").strip()
	estimate_unit = (estimate_unit or "").strip()
	if order_unit and estimate_unit and order_unit != estimate_unit:
		raise EstimateRepairOrderUnitError(
			f"Repair Order {name} names Vehicle Unit {order_unit} and cannot be used on a Repair Estimate for Vehicle Unit {estimate_unit}."
		)
	return None

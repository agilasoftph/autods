# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order Repair Estimate unit check for ADR-125.

This module does not import Frappe. It does not return a unit to write on
the order or the estimate. An order with no Repair Estimate is left alone.
A blank unit is not filled from the other document.
"""


class OrderEstimateUnitError(Exception):
	"""This Repair Estimate cannot be used on this Repair Order."""


def check_order_estimate_unit(
	estimate_name, estimate_unit, order_unit, estimate_found
):
	"""Raise OrderEstimateUnitError when the named estimate must not be used.

	Return None when the order may continue. A blank estimate name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (estimate_name or "").strip()
	if not name:
		return None
	if not estimate_found:
		raise OrderEstimateUnitError(f"Repair Estimate {name} was not found.")
	estimate_unit = (estimate_unit or "").strip()
	order_unit = (order_unit or "").strip()
	if estimate_unit and order_unit and estimate_unit != order_unit:
		raise OrderEstimateUnitError(
			f"Repair Estimate {name} names Vehicle Unit {estimate_unit} and cannot be used on a Repair Order for Vehicle Unit {order_unit}."
		)
	return None

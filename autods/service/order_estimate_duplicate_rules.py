# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""One non-cancelled Repair Order per Repair Estimate for ADR-171.

This module does not import Frappe. It does not write a Repair Order, a
Repair Estimate, or an amount. An order with no Repair Estimate is left
alone. The current Repair Order name is ignored so that order can be saved
again. ``order_names`` is the list of non-cancelled Repair Orders that
already name the estimate.
"""


class OrderEstimateDuplicateError(Exception):
	"""This Repair Estimate is already used on another Repair Order."""


def _text(value):
	if value is None:
		return ""
	return str(value).strip()


def existing_estimate_repair_order(current_name, order_names):
	"""Return another Repair Order that already names this estimate, or None.

	A blank name is ignored. The current Repair Order is ignored.
	"""
	current = _text(current_name)
	for value in order_names or []:
		name = _text(value)
		if name and name != current:
			return name
	return None


def check_order_estimate_duplicate(estimate_name, current_name, order_names):
	"""Raise OrderEstimateDuplicateError when another Repair Order names the estimate.

	Return None when the order may continue. A blank estimate name returns None.
	"""
	name = _text(estimate_name)
	if not name:
		return None
	existing = existing_estimate_repair_order(current_name, order_names)
	if existing:
		raise OrderEstimateDuplicateError(
			f"Repair Estimate {name} is already used on Repair Order {existing}."
		)
	return None

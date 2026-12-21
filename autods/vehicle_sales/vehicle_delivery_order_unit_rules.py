# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery Note order unit check for ADR-106.

This module does not import Frappe. It does not return a unit to write on
the delivery or the order. A delivery with no Vehicle Sales Order is left
alone. A blank unit is not filled from the other document.
"""


class DeliveryOrderUnitError(Exception):
	"""This Vehicle Sales Order cannot be delivered for this Vehicle Unit."""


def check_delivery_order_unit(order_name, order_unit, delivery_unit, order_found):
	"""Raise DeliveryOrderUnitError when the named order must not be delivered.

	Return None when the delivery may continue. A blank order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise DeliveryOrderUnitError(f"Vehicle Sales Order {name} was not found.")
	order_unit = (order_unit or "").strip()
	delivery_unit = (delivery_unit or "").strip()
	if order_unit and delivery_unit and order_unit != delivery_unit:
		raise DeliveryOrderUnitError(
			f"Vehicle Sales Order {name} names Vehicle Unit {order_unit} and cannot be delivered as Vehicle Unit {delivery_unit}."
		)
	return None

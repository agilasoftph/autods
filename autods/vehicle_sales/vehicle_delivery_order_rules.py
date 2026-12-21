# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Delivery Note order company check for ADR-101.

This module does not import Frappe. It does not return a company to write on
the delivery or the order. A delivery with no Vehicle Sales Order is left
alone. A blank company is not filled from the other document.
"""


class DeliveryOrderError(Exception):
	"""This Vehicle Sales Order cannot be delivered."""


def check_delivery_order(order_name, order_company, delivery_company, order_found):
	"""Raise DeliveryOrderError when the named order must not be delivered.

	Return None when the delivery may continue. A blank order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise DeliveryOrderError(f"Vehicle Sales Order {name} was not found.")
	order_company = (order_company or "").strip()
	delivery_company = (delivery_company or "").strip()
	if order_company and delivery_company and order_company != delivery_company:
		raise DeliveryOrderError(
			f"Vehicle Sales Order {name} belongs to {order_company} and cannot be delivered for {delivery_company}."
		)
	return None

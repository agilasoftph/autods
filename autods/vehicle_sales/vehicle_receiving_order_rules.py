# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving purchase order company check for ADR-102.

This module does not import Frappe. It does not return a company to write on
the receiving or the purchase order. A receiving with no Purchase Order is
left alone. A blank company is not filled from the other document.
"""


class ReceivingOrderError(Exception):
	"""This Purchase Order cannot be received."""


def check_receiving_order(order_name, order_company, receiving_company, order_found):
	"""Raise ReceivingOrderError when the named purchase order must not be received.

	Return None when the receiving may continue. A blank order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise ReceivingOrderError(f"Purchase Order {name} was not found.")
	order_company = (order_company or "").strip()
	receiving_company = (receiving_company or "").strip()
	if order_company and receiving_company and order_company != receiving_company:
		raise ReceivingOrderError(
			f"Purchase Order {name} belongs to {order_company} and cannot be received for {receiving_company}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice order unit check for ADR-108.

This module does not import Frappe. It does not return a unit to write on
the invoice or the order. An invoice with no Vehicle Sales Order is left
alone. A blank unit is not filled from the other document.
"""


class InvoiceOrderUnitError(Exception):
	"""This Vehicle Sales Order cannot be invoiced for this Vehicle Unit."""


def check_invoice_order_unit(order_name, order_unit, invoice_unit, order_found):
	"""Raise InvoiceOrderUnitError when the named order must not be invoiced.

	Return None when the invoice may continue. A blank order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise InvoiceOrderUnitError(f"Vehicle Sales Order {name} was not found.")
	order_unit = (order_unit or "").strip()
	invoice_unit = (invoice_unit or "").strip()
	if order_unit and invoice_unit and order_unit != invoice_unit:
		raise InvoiceOrderUnitError(
			f"Vehicle Sales Order {name} names Vehicle Unit {order_unit} and cannot be invoiced as Vehicle Unit {invoice_unit}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice delivery order check for ADR-111.

This module does not import Frappe. It does not return an order to write on
the invoice or the delivery. An invoice with no Vehicle Delivery Note is left
alone. A blank order is not filled from the other document.
"""


class InvoiceDeliveryOrderError(Exception):
	"""This Vehicle Delivery Note cannot be invoiced for this Vehicle Sales Order."""


def check_invoice_delivery_order(delivery_name, delivery_order, invoice_order, delivery_found):
	"""Raise InvoiceDeliveryOrderError when the named delivery must not be invoiced.

	Return None when the invoice may continue. A blank delivery name returns None.
	A blank order is not filled from the other document.
	"""
	name = (delivery_name or "").strip()
	if not name:
		return None
	if not delivery_found:
		raise InvoiceDeliveryOrderError(f"Vehicle Delivery Note {name} was not found.")
	delivery_order = (delivery_order or "").strip()
	invoice_order = (invoice_order or "").strip()
	if delivery_order and invoice_order and delivery_order != invoice_order:
		raise InvoiceDeliveryOrderError(
			f"Vehicle Delivery Note {name} names Vehicle Sales Order {delivery_order} and cannot be invoiced as Vehicle Sales Order {invoice_order}."
		)
	return None

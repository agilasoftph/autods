# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice delivery unit check for ADR-109.

This module does not import Frappe. It does not return a unit to write on
the invoice or the delivery. An invoice with no Vehicle Delivery Note is left
alone. A blank unit is not filled from the other document.
"""


class InvoiceDeliveryUnitError(Exception):
	"""This Vehicle Delivery Note cannot be invoiced for this Vehicle Unit."""


def check_invoice_delivery_unit(delivery_name, delivery_unit, invoice_unit, delivery_found):
	"""Raise InvoiceDeliveryUnitError when the named delivery must not be invoiced.

	Return None when the invoice may continue. A blank delivery name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (delivery_name or "").strip()
	if not name:
		return None
	if not delivery_found:
		raise InvoiceDeliveryUnitError(f"Vehicle Delivery Note {name} was not found.")
	delivery_unit = (delivery_unit or "").strip()
	invoice_unit = (invoice_unit or "").strip()
	if delivery_unit and invoice_unit and delivery_unit != invoice_unit:
		raise InvoiceDeliveryUnitError(
			f"Vehicle Delivery Note {name} names Vehicle Unit {delivery_unit} and cannot be invoiced as Vehicle Unit {invoice_unit}."
		)
	return None

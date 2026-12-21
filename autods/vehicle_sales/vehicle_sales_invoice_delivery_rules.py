# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice vehicle delivery note company check for ADR-104.

This module does not import Frappe. It does not return a company to write on
the invoice or the delivery. An invoice with no Vehicle Delivery Note is left
alone. A blank company is not filled from the other document.
"""


class InvoiceDeliveryError(Exception):
	"""This Vehicle Delivery Note cannot be invoiced."""


def check_invoice_delivery(delivery_name, delivery_company, invoice_company, delivery_found):
	"""Raise InvoiceDeliveryError when the named delivery must not be invoiced.

	Return None when the invoice may continue. A blank delivery name returns None.
	A blank company is not filled from the other document.
	"""
	name = (delivery_name or "").strip()
	if not name:
		return None
	if not delivery_found:
		raise InvoiceDeliveryError(f"Vehicle Delivery Note {name} was not found.")
	delivery_company = (delivery_company or "").strip()
	invoice_company = (invoice_company or "").strip()
	if delivery_company and invoice_company and delivery_company != invoice_company:
		raise InvoiceDeliveryError(
			f"Vehicle Delivery Note {name} belongs to {delivery_company} and cannot be invoiced for {invoice_company}."
		)
	return None

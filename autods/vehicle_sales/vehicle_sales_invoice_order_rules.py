# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice vehicle sales order company check for ADR-103.

This module does not import Frappe. It does not return a company to write on
the invoice or the order. An invoice with no Vehicle Sales Order is left
alone. A blank company is not filled from the other document.
"""


class InvoiceOrderError(Exception):
	"""This Vehicle Sales Order cannot be invoiced."""


def check_invoice_order(order_name, order_company, invoice_company, order_found):
	"""Raise InvoiceOrderError when the named order must not be invoiced.

	Return None when the invoice may continue. A blank order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise InvoiceOrderError(f"Vehicle Sales Order {name} was not found.")
	order_company = (order_company or "").strip()
	invoice_company = (invoice_company or "").strip()
	if order_company and invoice_company and order_company != invoice_company:
		raise InvoiceOrderError(
			f"Vehicle Sales Order {name} belongs to {order_company} and cannot be invoiced for {invoice_company}."
		)
	return None

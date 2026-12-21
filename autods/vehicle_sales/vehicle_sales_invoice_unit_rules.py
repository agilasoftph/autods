# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Sales Invoice vehicle unit company check for ADR-105.

This module does not import Frappe. It does not return a company to write on
the invoice or the unit. An invoice with no Vehicle Unit is left alone. A blank
company is not filled from the other document. Blank ownership is not treated
as Dealership or Customer.
"""

DEALERSHIP = "Dealership"
CUSTOMER = "Customer"


class InvoiceUnitError(Exception):
	"""This Vehicle Unit cannot be invoiced."""


def check_invoice_unit(unit_name, ownership, unit_company, invoice_company, unit_found):
	"""Raise InvoiceUnitError when the named unit must not be invoiced.

	Return None when the invoice may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise InvoiceUnitError(f"Vehicle Unit {name} was not found.")
	ownership = (ownership or "").strip()
	unit_company = (unit_company or "").strip()
	invoice_company = (invoice_company or "").strip()
	if ownership == CUSTOMER:
		raise InvoiceUnitError(f"Vehicle Unit {name} is customer-owned and cannot be invoiced.")
	if ownership == DEALERSHIP:
		if unit_company and invoice_company and unit_company != invoice_company:
			raise InvoiceUnitError(
				f"Vehicle Unit {name} belongs to {unit_company} and cannot be invoiced for {invoice_company}."
			)
		return None
	if ownership == "":
		return None
	raise InvoiceUnitError("Ownership must be Dealership or Customer.")

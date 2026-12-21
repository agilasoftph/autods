# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Sales Quote unit check for ADR-098.

This module does not import Frappe. It does not return a company to write on
the quote or the unit. A quote with no Vehicle Unit is left alone. Blank
ownership is not treated as Dealership or Customer.
"""

DEALERSHIP = "Dealership"
CUSTOMER = "Customer"


class QuoteUnitError(Exception):
	"""This Vehicle Unit cannot be quoted."""


def check_quoted_unit(unit_name, ownership, unit_company, quote_company, unit_found):
	"""Raise QuoteUnitError when the named unit must not be quoted.

	Return None when the quote may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise QuoteUnitError(f"Vehicle Unit {name} was not found.")
	ownership = (ownership or "").strip()
	unit_company = (unit_company or "").strip()
	quote_company = (quote_company or "").strip()
	if ownership == CUSTOMER:
		raise QuoteUnitError(f"Vehicle Unit {name} is customer-owned and cannot be quoted.")
	if ownership == DEALERSHIP:
		if unit_company and quote_company and unit_company != quote_company:
			raise QuoteUnitError(
				f"Vehicle Unit {name} belongs to {unit_company} and cannot be quoted for {quote_company}."
			)
		return None
	if ownership == "":
		return None
	raise QuoteUnitError("Ownership must be Dealership or Customer.")

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order Vehicle Unit company check for ADR-137.

This module does not import Frappe. It does not return a company to write on
the order or the unit. An order with no Vehicle Unit is left alone. A blank
company is not filled from the other document.
"""


class OrderUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Repair Order."""


def check_order_unit_company(unit_name, unit_company, order_company, unit_found):
	"""Raise OrderUnitCompanyError when the named unit must not be used.

	Return None when the order may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise OrderUnitCompanyError(f"Vehicle Unit {name} was not found.")
	unit_company = (unit_company or "").strip()
	order_company = (order_company or "").strip()
	if unit_company and order_company and unit_company != order_company:
		raise OrderUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Repair Order for {order_company}."
		)
	return None

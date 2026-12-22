# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule Vehicle Unit company check for ADR-140.

This module does not import Frappe. It does not return a company to write on
the ShopFloor Schedule, the Vehicle Unit, or the Repair Order. A schedule with
no Vehicle Unit is left alone. A schedule with no Repair Order is left alone.
A blank company is not filled from the other document.
"""


class ShopFloorUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this ShopFloor Schedule."""


def check_shopfloor_unit_company(
	unit_name,
	unit_company,
	repair_order_name,
	repair_order_company,
	unit_found,
	repair_order_found,
):
	"""Raise ShopFloorUnitCompanyError when the named unit must not be used.

	Return None when the ShopFloor Schedule may continue. A blank unit name
	returns None. A blank Repair Order name returns None. A blank company is
	not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	order_name = (repair_order_name or "").strip()
	if not order_name:
		return None
	if not unit_found:
		raise ShopFloorUnitCompanyError(f"Vehicle Unit {name} was not found.")
	if not repair_order_found:
		raise ShopFloorUnitCompanyError(f"Repair Order {order_name} was not found.")
	unit_company = (unit_company or "").strip()
	repair_order_company = (repair_order_company or "").strip()
	if unit_company and repair_order_company and unit_company != repair_order_company:
		raise ShopFloorUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a ShopFloor Schedule for {repair_order_company}."
		)
	return None

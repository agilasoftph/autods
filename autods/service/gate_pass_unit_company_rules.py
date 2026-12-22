# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass Vehicle Unit company check for ADR-143.

This module does not import Frappe. It does not return a company to write on
the Gate Pass, the Vehicle Unit, or the Repair Order. A Gate Pass with no
Vehicle Unit is left alone. A Gate Pass with no Repair Order is left alone.
A blank company is not filled from the other document. Gate Pass has no
company field, so the Repair Order company is the company already stored on
that linked document.
"""


class GatePassUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Gate Pass."""


def check_gate_pass_unit_company(
	unit_name,
	unit_company,
	repair_order_name,
	repair_order_company,
	unit_found,
	repair_order_found,
):
	"""Raise GatePassUnitCompanyError when the named unit must not be used.

	Return None when the Gate Pass may continue. A blank unit name returns
	None. A blank Repair Order name returns None. A blank company is not
	filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	order_name = (repair_order_name or "").strip()
	if not order_name:
		return None
	if not unit_found:
		raise GatePassUnitCompanyError(f"Vehicle Unit {name} was not found.")
	if not repair_order_found:
		raise GatePassUnitCompanyError(f"Repair Order {order_name} was not found.")
	unit_company = (unit_company or "").strip()
	repair_order_company = (repair_order_company or "").strip()
	if unit_company and repair_order_company and unit_company != repair_order_company:
		raise GatePassUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Gate Pass for {repair_order_company}."
		)
	return None

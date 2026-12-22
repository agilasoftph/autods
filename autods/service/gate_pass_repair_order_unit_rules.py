# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass Repair Order unit check for ADR-132.

This module does not import Frappe. It does not return a unit to write on
the Gate Pass or the Repair Order. A Gate Pass with no Repair Order is left
alone. A blank unit is not filled from the other document.
"""


class GatePassRepairOrderUnitError(Exception):
	"""This Repair Order cannot be used on this Gate Pass."""


def check_gate_pass_repair_order_unit(
	repair_order_name, repair_order_unit, gate_pass_unit, repair_order_found
):
	"""Raise GatePassRepairOrderUnitError when the named Repair Order must not be used.

	Return None when the Gate Pass may continue. A blank Repair Order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (repair_order_name or "").strip()
	if not name:
		return None
	if not repair_order_found:
		raise GatePassRepairOrderUnitError(f"Repair Order {name} was not found.")
	repair_order_unit = (repair_order_unit or "").strip()
	gate_pass_unit = (gate_pass_unit or "").strip()
	if repair_order_unit and gate_pass_unit and repair_order_unit != gate_pass_unit:
		raise GatePassRepairOrderUnitError(
			f"Repair Order {name} names Vehicle Unit {repair_order_unit} and cannot be used on a Gate Pass for Vehicle Unit {gate_pass_unit}."
		)
	return None

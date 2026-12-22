# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule Repair Order unit check for ADR-127.

This module does not import Frappe. It does not return a unit to write on
the schedule or the Repair Order. A schedule with no Repair Order is left alone.
A blank unit is not filled from the other document.
"""


class ShopFloorRepairOrderUnitError(Exception):
	"""This Repair Order cannot be used on this ShopFloor Schedule."""


def check_shopfloor_repair_order_unit(
	repair_order_name, repair_order_unit, schedule_unit, repair_order_found
):
	"""Raise ShopFloorRepairOrderUnitError when the named Repair Order must not be used.

	Return None when the schedule may continue. A blank Repair Order name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (repair_order_name or "").strip()
	if not name:
		return None
	if not repair_order_found:
		raise ShopFloorRepairOrderUnitError(f"Repair Order {name} was not found.")
	repair_order_unit = (repair_order_unit or "").strip()
	schedule_unit = (schedule_unit or "").strip()
	if repair_order_unit and schedule_unit and repair_order_unit != schedule_unit:
		raise ShopFloorRepairOrderUnitError(
			f"Repair Order {name} names Vehicle Unit {repair_order_unit} and cannot be used on a ShopFloor Schedule for Vehicle Unit {schedule_unit}."
		)
	return None

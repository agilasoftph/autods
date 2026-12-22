# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule Job Card Repair Order check for ADR-130.

This module does not import Frappe. It does not return a Repair Order to write
on the schedule or the Job Card. A schedule with no Job Card is left alone.
A schedule with no Repair Order is left alone. A blank Repair Order is not
filled from the other document.
"""


class ShopFloorJobCardOrderError(Exception):
	"""This Job Card cannot be used on this ShopFloor Schedule."""


def check_shopfloor_job_card_order(
	job_card_name, job_card_repair_order, schedule_repair_order, job_card_found
):
	"""Raise ShopFloorJobCardOrderError when the named Job Card must not be used.

	Return None when the schedule may continue. A blank Job Card name returns None.
	A blank Repair Order name returns None. A blank Repair Order is not filled
	from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	schedule_repair_order = (schedule_repair_order or "").strip()
	if not schedule_repair_order:
		return None
	if not job_card_found:
		raise ShopFloorJobCardOrderError(f"Job Card {name} was not found.")
	job_card_repair_order = (job_card_repair_order or "").strip()
	if job_card_repair_order and schedule_repair_order and job_card_repair_order != schedule_repair_order:
		raise ShopFloorJobCardOrderError(
			f"Job Card {name} names Repair Order {job_card_repair_order} and cannot be used on a ShopFloor Schedule for Repair Order {schedule_repair_order}."
		)
	return None

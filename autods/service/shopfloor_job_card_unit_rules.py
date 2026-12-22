# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule Job Card unit check for ADR-126.

This module does not import Frappe. It does not return a unit to write on
the schedule or the Job Card. A schedule with no Job Card is left alone.
A blank unit is not filled from the other document.
"""


class ShopFloorJobCardUnitError(Exception):
	"""This Job Card cannot be used on this ShopFloor Schedule."""


def check_shopfloor_job_card_unit(job_card_name, job_card_unit, schedule_unit, job_card_found):
	"""Raise ShopFloorJobCardUnitError when the named Job Card must not be used.

	Return None when the schedule may continue. A blank Job Card name returns None.
	A blank unit is not filled from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	if not job_card_found:
		raise ShopFloorJobCardUnitError(f"Job Card {name} was not found.")
	job_card_unit = (job_card_unit or "").strip()
	schedule_unit = (schedule_unit or "").strip()
	if job_card_unit and schedule_unit and job_card_unit != schedule_unit:
		raise ShopFloorJobCardUnitError(
			f"Job Card {name} names Vehicle Unit {job_card_unit} and cannot be used on a ShopFloor Schedule for Vehicle Unit {schedule_unit}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card Repair Order required check for ADR-170.

This module does not import Frappe. It does not write a Repair Order onto
the Job Card. A blank Repair Order is rejected. A named Repair Order that
does not exist is rejected.
"""


class JobCardRepairOrderError(Exception):
	"""This Job Card cannot be saved or submitted without a valid Repair Order."""


def check_job_card_repair_order(order_name, order_found):
	"""Raise JobCardRepairOrderError when the Job Card has no valid Repair Order.

	Return None when the Job Card may continue.
	"""
	name = (order_name or "").strip()
	if not name:
		raise JobCardRepairOrderError("Repair Order is required.")
	if not order_found:
		raise JobCardRepairOrderError(f"Repair Order {name} was not found.")
	return None

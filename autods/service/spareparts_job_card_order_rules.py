# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts Request Job Card Repair Order check for ADR-134.

This module does not import Frappe. It does not return a Repair Order to write
on the request or the Job Card. A request with no Job Card is left alone.
A request with no Repair Order is left alone. A blank Repair Order is not
filled from the other document.
"""


class SparepartsJobCardOrderError(Exception):
	"""This Job Card cannot be used on this Spareparts Request."""


def check_spareparts_job_card_order(
	job_card_name, job_card_repair_order, request_repair_order, job_card_found
):
	"""Raise SparepartsJobCardOrderError when the named Job Card must not be used.

	Return None when the request may continue. A blank Job Card name returns None.
	A blank Repair Order name returns None. A blank Repair Order is not filled
	from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	request_repair_order = (request_repair_order or "").strip()
	if not request_repair_order:
		return None
	if not job_card_found:
		raise SparepartsJobCardOrderError(f"Job Card {name} was not found.")
	job_card_repair_order = (job_card_repair_order or "").strip()
	if job_card_repair_order and request_repair_order and job_card_repair_order != request_repair_order:
		raise SparepartsJobCardOrderError(
			f"Job Card {name} names Repair Order {job_card_repair_order} and cannot be used on a Spareparts Request for Repair Order {request_repair_order}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""ShopFloor Schedule Job Card company check for ADR-145.

This module does not import Frappe. It does not return a company to write on
the ShopFloor Schedule, the Job Card, or the Repair Order. A schedule with
no Job Card is left alone. A schedule with no Repair Order is left alone. A
blank company is not filled from the other document. ShopFloor Schedule has
no company field, so the companies this check reads are the companies
already stored on the Job Card and the Repair Order.
"""


class ShopFloorJobCardCompanyError(Exception):
	"""This Job Card cannot be used on this ShopFloor Schedule."""


def check_shopfloor_job_card_company(
	job_card_name,
	job_card_company,
	repair_order_name,
	repair_order_company,
	job_card_found,
	repair_order_found,
):
	"""Raise ShopFloorJobCardCompanyError when the named Job Card must not be used.

	Return None when the ShopFloor Schedule may continue. A blank Job Card
	name returns None. A blank Repair Order name returns None. A blank
	company is not filled from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	order_name = (repair_order_name or "").strip()
	if not order_name:
		return None
	if not job_card_found:
		raise ShopFloorJobCardCompanyError(f"Job Card {name} was not found.")
	if not repair_order_found:
		raise ShopFloorJobCardCompanyError(f"Repair Order {order_name} was not found.")
	job_card_company = (job_card_company or "").strip()
	repair_order_company = (repair_order_company or "").strip()
	if job_card_company and repair_order_company and job_card_company != repair_order_company:
		raise ShopFloorJobCardCompanyError(
			f"Job Card {name} belongs to {job_card_company} and cannot be used on a ShopFloor Schedule for {repair_order_company}."
		)
	return None

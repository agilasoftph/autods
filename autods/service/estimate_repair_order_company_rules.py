# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate Repair Order company check for ADR-135.

This module does not import Frappe. It does not return a company to write on
the estimate or the order. An estimate with no Repair Order is left alone.
A blank company is not filled from the other document.
"""


class EstimateRepairOrderCompanyError(Exception):
	"""This Repair Order cannot be used on this Repair Estimate."""


def check_estimate_repair_order_company(
	order_name, order_company, estimate_company, order_found
):
	"""Raise EstimateRepairOrderCompanyError when the named order must not be used.

	Return None when the estimate may continue. A blank order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise EstimateRepairOrderCompanyError(f"Repair Order {name} was not found.")
	order_company = (order_company or "").strip()
	estimate_company = (estimate_company or "").strip()
	if order_company and estimate_company and order_company != estimate_company:
		raise EstimateRepairOrderCompanyError(
			f"Repair Order {name} belongs to {order_company} and cannot be used on a Repair Estimate for {estimate_company}."
		)
	return None

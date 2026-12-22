# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Order Repair Estimate company check for ADR-124.

This module does not import Frappe. It does not return a company to write on
the order or the estimate. An order with no Repair Estimate is left alone.
A blank company is not filled from the other document.
"""


class OrderEstimateCompanyError(Exception):
	"""This Repair Estimate cannot be used on this Repair Order."""


def check_order_estimate_company(
	estimate_name, estimate_company, order_company, estimate_found
):
	"""Raise OrderEstimateCompanyError when the named estimate must not be used.

	Return None when the order may continue. A blank estimate name returns None.
	A blank company is not filled from the other document.
	"""
	name = (estimate_name or "").strip()
	if not name:
		return None
	if not estimate_found:
		raise OrderEstimateCompanyError(f"Repair Estimate {name} was not found.")
	estimate_company = (estimate_company or "").strip()
	order_company = (order_company or "").strip()
	if estimate_company and order_company and estimate_company != order_company:
		raise OrderEstimateCompanyError(
			f"Repair Estimate {name} belongs to {estimate_company} and cannot be used on a Repair Order for {order_company}."
		)
	return None

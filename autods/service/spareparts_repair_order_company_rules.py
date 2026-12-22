# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts Request Repair Order company check for ADR-147.

This module does not import Frappe. It does not return a company to write on
the request or the Repair Order. A request with no Repair Order is left alone.
A blank company is not filled from the other document.
"""


class SparepartsRepairOrderCompanyError(Exception):
	"""This Repair Order cannot be used on this Spareparts Request."""


def check_spareparts_repair_order_company(
	repair_order_name, repair_order_company, request_company, repair_order_found
):
	"""Raise SparepartsRepairOrderCompanyError when the named Repair Order must not be used.

	Return None when the request may continue. A blank Repair Order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (repair_order_name or "").strip()
	if not name:
		return None
	if not repair_order_found:
		raise SparepartsRepairOrderCompanyError(f"Repair Order {name} was not found.")
	repair_order_company = (repair_order_company or "").strip()
	request_company = (request_company or "").strip()
	if repair_order_company and request_company and repair_order_company != request_company:
		raise SparepartsRepairOrderCompanyError(
			f"Repair Order {name} belongs to {repair_order_company} and cannot be used on a Spareparts Request for {request_company}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim Repair Order company check for ADR-148.

This module does not import Frappe. It does not return a company to write on
the Warranty Claim or the Repair Order. A Warranty Claim with no Repair Order
is left alone. A blank company is not filled from the other document.
"""


class WarrantyClaimRepairOrderCompanyError(Exception):
	"""This Repair Order cannot be used on this Warranty Claim."""


def check_warranty_claim_repair_order_company(
	repair_order_name, repair_order_company, claim_company, repair_order_found
):
	"""Raise WarrantyClaimRepairOrderCompanyError when the named Repair Order must not be used.

	Return None when the Warranty Claim may continue. A blank Repair Order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (repair_order_name or "").strip()
	if not name:
		return None
	if not repair_order_found:
		raise WarrantyClaimRepairOrderCompanyError(f"Repair Order {name} was not found.")
	repair_order_company = (repair_order_company or "").strip()
	claim_company = (claim_company or "").strip()
	if repair_order_company and claim_company and repair_order_company != claim_company:
		raise WarrantyClaimRepairOrderCompanyError(
			f"Repair Order {name} belongs to {repair_order_company} and cannot be used on a Warranty Claim for {claim_company}."
		)
	return None

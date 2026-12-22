# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim Vehicle Unit company check for ADR-139.

This module does not import Frappe. It does not return a company to write on
the Warranty Claim or the Vehicle Unit. A Warranty Claim with no Vehicle Unit
is left alone. A blank company is not filled from the other document.
"""


class WarrantyClaimUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Warranty Claim."""


def check_warranty_claim_unit_company(unit_name, unit_company, claim_company, unit_found):
	"""Raise WarrantyClaimUnitCompanyError when the named unit must not be used.

	Return None when the Warranty Claim may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise WarrantyClaimUnitCompanyError(f"Vehicle Unit {name} was not found.")
	unit_company = (unit_company or "").strip()
	claim_company = (claim_company or "").strip()
	if unit_company and claim_company and unit_company != claim_company:
		raise WarrantyClaimUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Warranty Claim for {claim_company}."
		)
	return None

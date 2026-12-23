# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate Vehicle Unit company check for ADR-142.

This module does not import Frappe. It does not return a company to write on
the estimate or the Vehicle Unit. An estimate with no Vehicle Unit is left
alone. A blank company is not filled from the other document.
"""


class EstimateUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Repair Estimate."""


def check_estimate_unit_company(
	unit_name, unit_company, estimate_company, unit_found
):
	"""Raise EstimateUnitCompanyError when the named Vehicle Unit must not be used.

	Return None when the estimate may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise EstimateUnitCompanyError(f"Vehicle Unit {name} was not found.")
	unit_company = (unit_company or "").strip()
	estimate_company = (estimate_company or "").strip()
	if unit_company and estimate_company and unit_company != estimate_company:
		raise EstimateUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Repair Estimate for {estimate_company}."
		)
	return None

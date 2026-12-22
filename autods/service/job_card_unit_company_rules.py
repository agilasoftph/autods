# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card Vehicle Unit company check for ADR-138.

This module does not import Frappe. It does not return a company to write on
the Job Card or the Vehicle Unit. A Job Card with no Vehicle Unit is left
alone. A blank company is not filled from the other document.
"""


class JobCardUnitCompanyError(Exception):
	"""This Vehicle Unit cannot be used on this Job Card."""


def check_job_card_unit_company(unit_name, unit_company, job_card_company, unit_found):
	"""Raise JobCardUnitCompanyError when the named unit must not be used.

	Return None when the Job Card may continue. A blank unit name returns None.
	A blank company is not filled from the other document.
	"""
	name = (unit_name or "").strip()
	if not name:
		return None
	if not unit_found:
		raise JobCardUnitCompanyError(f"Vehicle Unit {name} was not found.")
	unit_company = (unit_company or "").strip()
	job_card_company = (job_card_company or "").strip()
	if unit_company and job_card_company and unit_company != job_card_company:
		raise JobCardUnitCompanyError(
			f"Vehicle Unit {name} belongs to {unit_company} and cannot be used on a Job Card for {job_card_company}."
		)
	return None

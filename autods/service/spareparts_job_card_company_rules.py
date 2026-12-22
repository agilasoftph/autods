# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Spareparts Request Job Card company check for ADR-146.

This module does not import Frappe. It does not return a company to write on
the request or the Job Card. A request with no Job Card is left alone. A
blank company is not filled from the other document.
"""


class SparepartsJobCardCompanyError(Exception):
	"""This Job Card cannot be used on this Spareparts Request."""


def check_spareparts_job_card_company(
	job_card_name, job_card_company, request_company, job_card_found
):
	"""Raise SparepartsJobCardCompanyError when the named Job Card must not be used.

	Return None when the request may continue. A blank Job Card name returns None.
	A blank company is not filled from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	if not job_card_found:
		raise SparepartsJobCardCompanyError(f"Job Card {name} was not found.")
	job_card_company = (job_card_company or "").strip()
	request_company = (request_company or "").strip()
	if job_card_company and request_company and job_card_company != request_company:
		raise SparepartsJobCardCompanyError(
			f"Job Card {name} belongs to {job_card_company} and cannot be used on a Spareparts Request for {request_company}."
		)
	return None

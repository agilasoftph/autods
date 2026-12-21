# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Job Card Repair Order company check for ADR-112.

This module does not import Frappe. It does not return a company to write on
the Job Card or the Repair Order. A Job Card with no Repair Order is left
alone. A blank company is not filled from the other document.
"""


class JobCardOrderCompanyError(Exception):
	"""This Repair Order cannot be used on this Job Card."""


def check_job_card_order_company(order_name, order_company, job_card_company, order_found):
	"""Raise JobCardOrderCompanyError when the named order must not be used.

	Return None when the Job Card may continue. A blank order name returns None.
	A blank company is not filled from the other document.
	"""
	name = (order_name or "").strip()
	if not name:
		return None
	if not order_found:
		raise JobCardOrderCompanyError(f"Repair Order {name} was not found.")
	order_company = (order_company or "").strip()
	job_card_company = (job_card_company or "").strip()
	if order_company and job_card_company and order_company != job_card_company:
		raise JobCardOrderCompanyError(
			f"Repair Order {name} belongs to {order_company} and cannot be used on a Job Card for {job_card_company}."
		)
	return None

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Gate Pass Job Card company check for ADR-144.

This module does not import Frappe. It does not return a company to write on
the Gate Pass, the Job Card, or the Repair Order. A Gate Pass with no Job
Card is left alone. A Gate Pass with no Repair Order is left alone. A blank
company is not filled from the other document. Gate Pass has no company
field, so the companies this check reads are the companies already stored on
the Job Card and the Repair Order.
"""


class GatePassJobCardCompanyError(Exception):
	"""This Job Card cannot be used on this Gate Pass."""


def check_gate_pass_job_card_company(
	job_card_name,
	job_card_company,
	repair_order_name,
	repair_order_company,
	job_card_found,
	repair_order_found,
):
	"""Raise GatePassJobCardCompanyError when the named Job Card must not be used.

	Return None when the Gate Pass may continue. A blank Job Card name returns
	None. A blank Repair Order name returns None. A blank company is not
	filled from the other document.
	"""
	name = (job_card_name or "").strip()
	if not name:
		return None
	order_name = (repair_order_name or "").strip()
	if not order_name:
		return None
	if not job_card_found:
		raise GatePassJobCardCompanyError(f"Job Card {name} was not found.")
	if not repair_order_found:
		raise GatePassJobCardCompanyError(f"Repair Order {order_name} was not found.")
	job_card_company = (job_card_company or "").strip()
	repair_order_company = (repair_order_company or "").strip()
	if job_card_company and repair_order_company and job_card_company != repair_order_company:
		raise GatePassJobCardCompanyError(
			f"Job Card {name} belongs to {job_card_company} and cannot be used on a Gate Pass for {repair_order_company}."
		)
	return None

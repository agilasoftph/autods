# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Financing rules for ADR-033, ADR-036, ADR-043, and ADR-155.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. Down payment, proceeds, and amortization stay off
this record. The decision is a status. The policy is a link. The security
interest is text. None of them is an amount.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
DECISIONS = ("Approval", "Condition", "Decline")


class FinancingError(Exception):
	"""A Financing record cannot be saved as given."""


def evaluate_financing(
	*,
	vehicle_sales_order,
	order_found,
	order_vehicle_unit,
	financing_institution,
	institution_found,
	decision,
	policy,
	policy_found,
	security_interest,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_sales_order,
	invoice_vehicle_unit,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise FinancingError when the record cannot be saved."""
	vehicle_sales_order = _required(vehicle_sales_order, "Vehicle Sales Order")
	if not order_found:
		raise FinancingError("Vehicle Sales Order was not found.")
	sold_unit = (order_vehicle_unit or "").strip()
	if not sold_unit:
		raise FinancingError("Vehicle Sales Order must name a Vehicle Unit.")
	_check_lender(financing_institution, institution_found)
	_check_decision(decision)
	_check_policy(policy, policy_found)
	_check_security_interest(security_interest)
	_check_sales_invoice(
		sales_invoice,
		invoice_found,
		invoice_docstatus,
		invoice_vehicle_sales_order,
		invoice_vehicle_unit,
		vehicle_sales_order,
		sold_unit,
	)
	return _status(status, docstatus, submitting)


def _required(value, label):
	cleaned = (value or "").strip()
	if not cleaned:
		raise FinancingError(f"{label} is required.")
	return cleaned


def _check_lender(financing_institution, institution_found):
	name = (financing_institution or "").strip()
	if not name:
		raise FinancingError("Financing Institution is required.")
	if not institution_found:
		raise FinancingError("Financing Institution was not found.")


def _check_decision(value):
	if value is None:
		return
	if not isinstance(value, str) or value.strip() not in ("", *DECISIONS):
		raise FinancingError("Decision must be Approval, Condition, or Decline.")


def _check_security_interest(value):
	if value is None or value == "":
		return
	if not isinstance(value, str):
		raise FinancingError("Security Interest must be text.")


def _check_policy(policy, policy_found):
	if policy is None:
		return
	if not isinstance(policy, str):
		raise FinancingError("Policy was not found.")
	if not policy.strip():
		return
	if not policy_found:
		raise FinancingError("Policy was not found.")


def _check_sales_invoice(
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_sales_order,
	invoice_vehicle_unit,
	vehicle_sales_order,
	sold_unit,
):
	if not (sales_invoice or "").strip():
		return
	if not invoice_found:
		raise FinancingError("Sales Invoice was not found.")
	if invoice_docstatus == 2:
		raise FinancingError("Sales Invoice is cancelled.")
	if (invoice_vehicle_sales_order or "").strip() and (
		invoice_vehicle_sales_order.strip() != vehicle_sales_order
	):
		raise FinancingError("Sales Invoice must name the same Vehicle Sales Order.")
	if (invoice_vehicle_unit or "").strip() and invoice_vehicle_unit.strip() != sold_unit:
		raise FinancingError("Sales Invoice must name the Vehicle Unit on the order.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if (status or "").strip() in ("", DRAFT):
		return DRAFT
	raise FinancingError("A draft Financing stays Draft until it is submitted.")

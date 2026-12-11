# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Discount Approval rules for ADR-046.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. The discount stays on the quote and the order. Any
money stays on the Sales Invoice.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

NEED_ONE = "Set a Vehicle Sales Quote or a Vehicle Sales Order."
NOT_BOTH = "Set a Vehicle Sales Quote or a Vehicle Sales Order, not both."
QUOTE_MISSING = "Vehicle Sales Quote was not found."
ORDER_MISSING = "Vehicle Sales Order was not found."
QUOTE_CANCELLED = "Vehicle Sales Quote is cancelled."
ORDER_CANCELLED = "Vehicle Sales Order is cancelled."
UNIT_MISSING = "Vehicle Unit was not found."
INVOICE_MISSING = "Sales Invoice was not found."
INVOICE_CANCELLED = "Sales Invoice is cancelled."
DRAFT_ONLY = "A draft Discount Approval stays Draft until it is submitted."


class DiscountApprovalError(Exception):
	"""A Discount Approval cannot be saved as given."""


class DiscountApprovalDecision(NamedTuple):
	status: str
	customer_name: str
	vehicle_unit: str


def evaluate_discount_approval(
	*,
	vehicle_sales_quote,
	quote_found,
	quote_docstatus,
	quote_customer_name,
	quote_vehicle_unit,
	vehicle_sales_order,
	order_found,
	order_docstatus,
	order_customer_name,
	order_vehicle_unit,
	unit_found,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	status,
	docstatus,
	submitting,
):
	"""Return the status and the copied party. Raise when the record cannot be saved."""
	quote = _clean(vehicle_sales_quote)
	order = _clean(vehicle_sales_order)
	if quote and order:
		raise DiscountApprovalError(NOT_BOTH)
	if not quote and not order:
		raise DiscountApprovalError(NEED_ONE)
	if quote:
		if not quote_found:
			raise DiscountApprovalError(QUOTE_MISSING)
		if quote_docstatus == 2:
			raise DiscountApprovalError(QUOTE_CANCELLED)
		customer_name = _clean(quote_customer_name)
		vehicle_unit = _clean(quote_vehicle_unit)
	else:
		if not order_found:
			raise DiscountApprovalError(ORDER_MISSING)
		if order_docstatus == 2:
			raise DiscountApprovalError(ORDER_CANCELLED)
		customer_name = _clean(order_customer_name)
		vehicle_unit = _clean(order_vehicle_unit)
	if vehicle_unit and not unit_found:
		raise DiscountApprovalError(UNIT_MISSING)
	invoice = _clean(sales_invoice)
	if invoice:
		if not invoice_found:
			raise DiscountApprovalError(INVOICE_MISSING)
		if invoice_docstatus == 2:
			raise DiscountApprovalError(INVOICE_CANCELLED)
	return DiscountApprovalDecision(_status(status, docstatus, submitting), customer_name, vehicle_unit)


def _clean(value):
	if value is None:
		return ""
	return str(value).strip()


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _clean(status) in ("", DRAFT):
		return DRAFT
	raise DiscountApprovalError(DRAFT_ONLY)

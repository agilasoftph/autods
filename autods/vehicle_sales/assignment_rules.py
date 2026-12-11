# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Assignment rules for ADR-049.

This module does not import Frappe. The DocType controller loads the order and
the User and passes the values in. The assignment records which User is
responsible for the sale. It stores no amount. The Sales Person link on the
order stays on the order.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

ORDER_REQUIRED = "Vehicle Sales Order is required."
ORDER_MISSING = "Vehicle Sales Order was not found."
ORDER_CANCELLED = "Vehicle Sales Order is cancelled."
SALESPERSON_REQUIRED = "Salesperson is required."
USER_MISSING = "Salesperson was not found."
UNIT_MISSING_ON_ORDER = "Vehicle Sales Order has no Vehicle Unit."
UNIT_MISSING = "Vehicle Unit was not found."
DRAFT_ONLY = "A draft Assignment stays Draft until it is submitted."


class AssignmentError(Exception):
	"""An Assignment cannot be saved as given."""


class AssignmentDecision(NamedTuple):
	status: str
	salesperson: str
	customer_name: str
	vehicle_unit: str


def evaluate_assignment(
	*,
	vehicle_sales_order,
	order_found,
	order_docstatus,
	order_customer_name,
	order_vehicle_unit,
	salesperson,
	user_found,
	unit_found,
	status,
	docstatus,
	submitting,
):
	"""Return the status, the User, and the copied party. Raise when the record cannot be saved."""
	order = _clean(vehicle_sales_order)
	if not order:
		raise AssignmentError(ORDER_REQUIRED)
	if not order_found:
		raise AssignmentError(ORDER_MISSING)
	if order_docstatus == 2:
		raise AssignmentError(ORDER_CANCELLED)
	responsible = _clean(salesperson)
	if not responsible:
		raise AssignmentError(SALESPERSON_REQUIRED)
	if not user_found:
		raise AssignmentError(USER_MISSING)
	customer_name = _clean(order_customer_name)
	vehicle_unit = _clean(order_vehicle_unit)
	if not vehicle_unit:
		raise AssignmentError(UNIT_MISSING_ON_ORDER)
	if not unit_found:
		raise AssignmentError(UNIT_MISSING)
	return AssignmentDecision(
		_status(status, docstatus, submitting),
		responsible,
		customer_name,
		vehicle_unit,
	)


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
	raise AssignmentError(DRAFT_ONLY)

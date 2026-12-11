# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Release Authorization rules for ADR-048.

This module does not import Frappe. The DocType controller loads the order and
passes the values in. The authorization records that the unit may be released.
It stores no amount. The delivery checklist, odometer, gate pass, and the
released-on stamp stay on the Vehicle Delivery Note.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

ORDER_REQUIRED = "Vehicle Sales Order is required."
ORDER_MISSING = "Vehicle Sales Order was not found."
ORDER_CANCELLED = "Vehicle Sales Order is cancelled."
UNIT_MISSING_ON_ORDER = "Vehicle Sales Order has no Vehicle Unit."
UNIT_MISSING = "Vehicle Unit was not found."
DRAFT_ONLY = "A draft Release Authorization stays Draft until it is submitted."


class ReleaseAuthorizationError(Exception):
	"""A Release Authorization cannot be saved as given."""


class ReleaseAuthorizationDecision(NamedTuple):
	status: str
	customer_name: str
	vehicle_unit: str


def evaluate_release_authorization(
	*,
	vehicle_sales_order,
	order_found,
	order_docstatus,
	order_customer_name,
	order_vehicle_unit,
	unit_found,
	status,
	docstatus,
	submitting,
):
	"""Return the status and the copied party. Raise when the record cannot be saved."""
	order = _clean(vehicle_sales_order)
	if not order:
		raise ReleaseAuthorizationError(ORDER_REQUIRED)
	if not order_found:
		raise ReleaseAuthorizationError(ORDER_MISSING)
	if order_docstatus == 2:
		raise ReleaseAuthorizationError(ORDER_CANCELLED)
	customer_name = _clean(order_customer_name)
	vehicle_unit = _clean(order_vehicle_unit)
	if not vehicle_unit:
		raise ReleaseAuthorizationError(UNIT_MISSING_ON_ORDER)
	if not unit_found:
		raise ReleaseAuthorizationError(UNIT_MISSING)
	return ReleaseAuthorizationDecision(
		_status(status, docstatus, submitting),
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
	raise ReleaseAuthorizationError(DRAFT_ONLY)

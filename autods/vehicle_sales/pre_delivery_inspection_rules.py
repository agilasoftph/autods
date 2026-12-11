# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Pre-Delivery Inspection rules for ADR-047.

This module does not import Frappe. The DocType controller loads the order and
passes the values in. The inspection is filled before delivery. It stores no
amount. The delivery checklist stays on the Vehicle Delivery Note.
"""

from typing import NamedTuple

DRAFT = "Draft"
SUBMITTED = "Submitted"

ORDER_REQUIRED = "Vehicle Sales Order is required."
ORDER_MISSING = "Vehicle Sales Order was not found."
ORDER_CANCELLED = "Vehicle Sales Order is cancelled."
UNIT_MISSING_ON_ORDER = "Vehicle Sales Order has no Vehicle Unit."
UNIT_MISSING = "Vehicle Unit was not found."
DRAFT_ONLY = "A draft Pre-Delivery Inspection stays Draft until it is submitted."


class PreDeliveryInspectionError(Exception):
	"""A Pre-Delivery Inspection cannot be saved as given."""


class PreDeliveryInspectionDecision(NamedTuple):
	status: str
	customer_name: str
	vehicle_unit: str


def evaluate_pre_delivery_inspection(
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
		raise PreDeliveryInspectionError(ORDER_REQUIRED)
	if not order_found:
		raise PreDeliveryInspectionError(ORDER_MISSING)
	if order_docstatus == 2:
		raise PreDeliveryInspectionError(ORDER_CANCELLED)
	customer_name = _clean(order_customer_name)
	vehicle_unit = _clean(order_vehicle_unit)
	if not vehicle_unit:
		raise PreDeliveryInspectionError(UNIT_MISSING_ON_ORDER)
	if not unit_found:
		raise PreDeliveryInspectionError(UNIT_MISSING)
	return PreDeliveryInspectionDecision(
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
	raise PreDeliveryInspectionError(DRAFT_ONLY)

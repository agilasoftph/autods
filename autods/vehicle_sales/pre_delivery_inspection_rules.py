# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Pre-Delivery Inspection rules for ADR-047 and ADR-115.

This module does not import Frappe. The DocType controller loads the order and
the checklist masters and passes the values in. The inspection is filled before
delivery. It stores no amount. The delivery checklist stays on the Vehicle
Delivery Note.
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
ITEM_REQUIRED = "Checklist Item is required."
ITEM_MISSING = "Delivery Checklist Item was not found."
ITEM_DUPLICATE = "Checklist Item is already on this inspection."


class PreDeliveryInspectionError(Exception):
	"""A Pre-Delivery Inspection cannot be saved as given."""


class PreDeliveryInspectionDecision(NamedTuple):
	status: str
	customer_name: str
	vehicle_unit: str


class ChecklistRow(NamedTuple):
	checklist_item: str
	description: str
	checked: int
	remarks: str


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


def checklist_rows_from_items(items):
	"""Return checklist rows for the master items, in the order given."""
	rows = []
	seen = set()
	for item in items or []:
		name = _item_name(item)
		if not name or name in seen:
			continue
		seen.add(name)
		rows.append(
			ChecklistRow(
				name,
				_item_description(item),
				0,
				"",
			)
		)
	return rows


def missing_checklist_rows(existing_items, masters):
	"""Return master rows that are not already on the inspection."""
	present = {_clean(name) for name in existing_items or [] if _clean(name)}
	return [row for row in checklist_rows_from_items(masters) if row.checklist_item not in present]


def evaluate_checklist(rows, found_items):
	"""Return cleaned checklist rows. Raise when a line cannot be saved."""
	found = {_clean(name) for name in found_items or [] if _clean(name)}
	cleaned = []
	seen = set()
	for row in rows or []:
		item = _clean(_row_value(row, "checklist_item"))
		if not item:
			raise PreDeliveryInspectionError(ITEM_REQUIRED)
		if item in seen:
			raise PreDeliveryInspectionError(ITEM_DUPLICATE)
		if item not in found:
			raise PreDeliveryInspectionError(ITEM_MISSING)
		seen.add(item)
		cleaned.append(
			ChecklistRow(
				item,
				_clean(_row_value(row, "description")),
				1 if _row_value(row, "checked") else 0,
				_clean(_row_value(row, "remarks")),
			)
		)
	return cleaned


def _item_name(item):
	if isinstance(item, dict):
		return _clean(item.get("name") or item.get("checklist_item"))
	return _clean(getattr(item, "name", None) or getattr(item, "checklist_item", item))


def _item_description(item):
	if isinstance(item, dict):
		return _clean(item.get("description"))
	return _clean(getattr(item, "description", ""))


def _row_value(row, fieldname):
	if isinstance(row, dict):
		return row.get(fieldname)
	return getattr(row, fieldname, None)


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

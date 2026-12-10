# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Trade In rules for ADR-032.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"


class TradeInError(Exception):
	"""A Trade In cannot be saved as given."""


def evaluate_trade_in(
	*,
	vehicle_sales_order,
	order_found,
	order_vehicle_unit,
	acquired_vehicle_unit,
	acquired_found,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_sales_order,
	invoice_vehicle_unit,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise TradeInError when the trade-in cannot be saved."""
	vehicle_sales_order = _required(vehicle_sales_order, "Vehicle Sales Order")
	acquired_vehicle_unit = _required(acquired_vehicle_unit, "Acquired Vehicle Unit")
	if not order_found:
		raise TradeInError("Vehicle Sales Order was not found.")
	sold_unit = (order_vehicle_unit or "").strip()
	if not sold_unit:
		raise TradeInError("Vehicle Sales Order must name the Vehicle Unit being sold.")
	if not acquired_found:
		raise TradeInError("Acquired Vehicle Unit was not found.")
	if acquired_vehicle_unit == sold_unit:
		raise TradeInError("Acquired Vehicle Unit must be a different unit from the one on the sale.")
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
		raise TradeInError(f"{label} is required.")
	return cleaned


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
		raise TradeInError("Sales Invoice was not found.")
	if invoice_docstatus == 2:
		raise TradeInError("Sales Invoice is cancelled.")
	if (
		invoice_vehicle_sales_order or ""
	).strip() and invoice_vehicle_sales_order.strip() != vehicle_sales_order:
		raise TradeInError("Sales Invoice must name the same Vehicle Sales Order.")
	if (invoice_vehicle_unit or "").strip() and invoice_vehicle_unit.strip() != sold_unit:
		raise TradeInError("Sales Invoice must name the Vehicle Unit on the sale.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if (status or "").strip() in ("", DRAFT):
		return DRAFT
	raise TradeInError("A draft Trade In stays Draft until it is submitted.")

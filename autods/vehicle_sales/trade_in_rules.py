# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Trade In rules for ADR-032, ADR-035, ADR-045, ADR-154, and ADR-157.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. The allowance stays on the Sales Invoice or on the
Journal Entry. Customer is optional. Blank stays blank. When set, the Customer
must exist. Journal Entry is optional. Blank stays blank. When set, the
Journal Entry must exist and must not be cancelled. Blank text stays blank.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
CONDITIONS = ("Good", "Fair", "Poor")


class TradeInError(Exception):
	"""A Trade In cannot be saved as given."""


def evaluate_trade_in(
	*,
	vehicle_sales_order,
	order_found,
	order_vehicle_unit,
	acquired_vehicle_unit,
	acquired_found,
	customer,
	customer_found,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_sales_order,
	invoice_vehicle_unit,
	journal_entry,
	journal_found,
	journal_docstatus,
	odometer,
	condition,
	encumbered,
	incoming_registration,
	transfer_document,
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
	_check_customer(customer, customer_found)
	_check_sales_invoice(
		sales_invoice,
		invoice_found,
		invoice_docstatus,
		invoice_vehicle_sales_order,
		invoice_vehicle_unit,
		vehicle_sales_order,
		sold_unit,
	)
	_check_journal_entry(journal_entry, journal_found, journal_docstatus)
	_check_odometer(odometer)
	_check_condition(condition)
	_check_encumbered(encumbered)
	_check_optional_text(incoming_registration, "Incoming Registration")
	_check_optional_text(transfer_document, "Transfer Document")
	return _status(status, docstatus, submitting)


def _required(value, label):
	cleaned = (value or "").strip()
	if not cleaned:
		raise TradeInError(f"{label} is required.")
	return cleaned


def _check_customer(customer, customer_found):
	if not (customer or "").strip():
		return
	if not customer_found:
		raise TradeInError("Customer was not found.")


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


def _check_journal_entry(journal_entry, journal_found, journal_docstatus):
	if not (journal_entry or "").strip():
		return
	if not journal_found:
		raise TradeInError("Journal Entry was not found.")
	if journal_docstatus == 2:
		raise TradeInError("Journal Entry is cancelled.")


def _check_odometer(value):
	if value is None or value == "":
		return
	if isinstance(value, bool) or not isinstance(value, int) or value < 0:
		raise TradeInError("Odometer must be a whole number of zero or more.")


def _check_condition(value):
	if value is None:
		return
	if not isinstance(value, str) or value.strip() not in ("", *CONDITIONS):
		raise TradeInError("Condition must be Good, Fair, or Poor.")


def _check_optional_text(value, label):
	if value is None or value == "":
		return
	if not isinstance(value, str):
		raise TradeInError(f"{label} must be text.")
	if not value.strip():
		return


def _check_encumbered(value):
	if value in (None, "", 0, 1, False, True):
		return
	if isinstance(value, str) and value.strip() in ("0", "1"):
		return
	raise TradeInError("Encumbered must be checked or clear.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if (status or "").strip() in ("", DRAFT):
		return DRAFT
	raise TradeInError("A draft Trade In stays Draft until it is submitted.")

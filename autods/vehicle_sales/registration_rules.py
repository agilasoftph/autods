# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration rules for ADR-034.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
SOLD = "Sold"


class RegistrationError(Exception):
	"""A Registration cannot be saved as given."""


def evaluate_registration(
	*,
	vehicle_unit,
	unit_found,
	unit_status,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_unit,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise RegistrationError when the registration cannot be saved."""
	vehicle_unit = _required_unit(vehicle_unit)
	if not unit_found:
		raise RegistrationError("Vehicle Unit was not found.")
	if (unit_status or "").strip() != SOLD:
		raise RegistrationError("Vehicle Unit must be Sold.")
	_check_sales_invoice(
		sales_invoice,
		invoice_found,
		invoice_docstatus,
		invoice_vehicle_unit,
		vehicle_unit,
	)
	return _status(status, docstatus, submitting)


def _required_unit(value):
	cleaned = (value or "").strip()
	if not cleaned:
		raise RegistrationError("Vehicle Unit is required.")
	return cleaned


def _check_sales_invoice(
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_vehicle_unit,
	vehicle_unit,
):
	if not (sales_invoice or "").strip():
		return
	if not invoice_found:
		raise RegistrationError("Sales Invoice was not found.")
	if invoice_docstatus == 2:
		raise RegistrationError("Sales Invoice is cancelled.")
	linked_unit = (invoice_vehicle_unit or "").strip()
	if linked_unit and linked_unit != vehicle_unit:
		raise RegistrationError("Sales Invoice must name this Vehicle Unit.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if (status or "").strip() in ("", DRAFT):
		return DRAFT
	raise RegistrationError("A draft Registration stays Draft until it is submitted.")

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration rules for ADR-034, ADR-037, and ADR-044.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. The filing date, the user who filed, the receipt
number, and the certificate number are facts. A fee is not stored here.
"""

from datetime import date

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
	filing_date,
	filed_by,
	user_found,
	receipt_number,
	certificate_number,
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
	_check_filing_date(filing_date)
	_check_filed_by(filed_by, user_found)
	_check_text(receipt_number, "Receipt Number")
	_check_text(certificate_number, "Certificate Number")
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


def _check_filing_date(value):
	if value is None or value == "":
		return
	if isinstance(value, str):
		text = value.strip()
		if not text:
			return
		if len(text) != 10 or text[4] != "-" or text[7] != "-":
			raise RegistrationError("Filing Date must be a date.")
		try:
			date.fromisoformat(text)
		except ValueError:
			raise RegistrationError("Filing Date must be a date.") from None
		return
	if isinstance(value, date):
		return
	raise RegistrationError("Filing Date must be a date.")


def _check_filed_by(filed_by, user_found):
	if filed_by is None:
		return
	if not isinstance(filed_by, str):
		raise RegistrationError("Filed By was not found.")
	if not filed_by.strip():
		return
	if not user_found:
		raise RegistrationError("Filed By was not found.")


def _check_text(value, label):
	if value is None or value == "":
		return
	if not isinstance(value, str):
		raise RegistrationError(f"{label} must be text.")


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

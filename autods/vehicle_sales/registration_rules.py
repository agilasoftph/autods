# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration rules for ADR-034, ADR-037, ADR-044, ADR-045, and ADR-154.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in. The filing date, the user who filed, the receipt
number, the certificate number, the paper release date, and the temporary
authority are facts. A fee is not stored here.
"""

from datetime import date, datetime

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
	paper_release_date,
	temporary_authority,
	security_interest,
	security_interest_found,
	security_interest_order,
	security_interest_order_found,
	security_interest_order_vehicle_unit,
	compulsory_cover,
	compulsory_cover_found,
	financing,
	financing_found,
	financing_order,
	financing_order_found,
	financing_order_vehicle_unit,
	vehicle_delivery_note,
	delivery_found,
	delivery_vehicle_unit,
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
	_check_paper_release(paper_release_date, filing_date)
	_check_filed_by(filed_by, user_found)
	_check_text(receipt_number, "Receipt Number")
	_check_text(certificate_number, "Certificate Number")
	_check_text(temporary_authority, "Temporary Authority")
	_check_linked_financing(
		security_interest,
		security_interest_found,
		security_interest_order,
		security_interest_order_found,
		security_interest_order_vehicle_unit,
		vehicle_unit,
		"Security Interest was not found.",
	)
	_check_compulsory_cover(compulsory_cover, compulsory_cover_found)
	_check_linked_financing(
		financing,
		financing_found,
		financing_order,
		financing_order_found,
		financing_order_vehicle_unit,
		vehicle_unit,
		"Financing was not found.",
	)
	_check_delivery(
		vehicle_delivery_note,
		delivery_found,
		delivery_vehicle_unit,
		vehicle_unit,
	)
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


def _check_paper_release(paper_release_date, filing_date):
	paper = _as_calendar_date(paper_release_date, "Paper Release Date")
	filing = _as_calendar_date(filing_date, "Filing Date")
	if paper is not None and filing is not None and paper < filing:
		raise RegistrationError("Paper Release Date must be on or after Filing Date.")


def _as_calendar_date(value, label):
	"""Return the calendar date, or None when the value is blank.

	A datetime keeps its calendar day and drops the time. Whitespace is blank.
	"""
	if value is None or value == "":
		return None
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	if isinstance(value, str):
		text = value.strip()
		if not text:
			return None
		if len(text) != 10 or text[4] != "-" or text[7] != "-":
			raise RegistrationError(f"{label} must be a date.")
		try:
			return date.fromisoformat(text)
		except ValueError:
			raise RegistrationError(f"{label} must be a date.") from None
	raise RegistrationError(f"{label} must be a date.")


def _optional_link(value, missing):
	if value is None:
		return None
	if not isinstance(value, str):
		raise RegistrationError(missing)
	cleaned = value.strip()
	if not cleaned:
		return None
	return cleaned


def _check_linked_financing(
	financing,
	financing_found,
	financing_order,
	financing_order_found,
	financing_order_vehicle_unit,
	vehicle_unit,
	missing,
):
	if _optional_link(financing, missing) is None:
		return
	if not financing_found:
		raise RegistrationError(missing)
	if (
		_optional_link(financing_order, "Vehicle Sales Order was not found.") is None
		or not financing_order_found
	):
		raise RegistrationError("Vehicle Sales Order was not found.")
	unit = _optional_link(
		financing_order_vehicle_unit,
		"Vehicle Sales Order must name this Vehicle Unit.",
	)
	if unit is None or unit != vehicle_unit:
		raise RegistrationError("Vehicle Sales Order must name this Vehicle Unit.")


def _check_delivery(vehicle_delivery_note, delivery_found, delivery_vehicle_unit, vehicle_unit):
	if _optional_link(vehicle_delivery_note, "Vehicle Delivery Note was not found.") is None:
		return
	if not delivery_found:
		raise RegistrationError("Vehicle Delivery Note was not found.")
	unit = _optional_link(
		delivery_vehicle_unit,
		"Vehicle Delivery Note must name this Vehicle Unit.",
	)
	if unit is None or unit != vehicle_unit:
		raise RegistrationError("Vehicle Delivery Note must name this Vehicle Unit.")


def _check_compulsory_cover(compulsory_cover, compulsory_cover_found):
	if _optional_link(compulsory_cover, "Compulsory Cover was not found.") is None:
		return
	if not compulsory_cover_found:
		raise RegistrationError("Compulsory Cover was not found.")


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

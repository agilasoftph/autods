# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice rules for ADR-038.

This module does not import Frappe. The DocType controller loads the documents
and passes the values in.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
CANCELLED = "Cancelled"


class CustomerNoticeError(Exception):
	"""A Customer Notice cannot be saved as given."""


def evaluate_customer_notice(
	*,
	service_appointment,
	appointment_found,
	appointment_docstatus,
	appointment_status,
	appointment_customer,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_customer,
	status,
	docstatus,
	submitting,
):
	"""Return the status to store. Raise CustomerNoticeError when the notice cannot be saved."""
	appointment = _clean(service_appointment)
	invoice = _clean(sales_invoice)
	if appointment and invoice:
		raise CustomerNoticeError("A Customer Notice names one Service Appointment or one Sales Invoice.")
	if not appointment and not invoice:
		raise CustomerNoticeError("A Customer Notice names a Service Appointment or a Sales Invoice.")
	if appointment:
		_check_appointment(
			appointment_found,
			appointment_docstatus,
			appointment_status,
			appointment_customer,
		)
	else:
		_check_sales_invoice(invoice_found, invoice_docstatus, invoice_customer)
	return _status(status, docstatus, submitting)


def _clean(value):
	return (value or "").strip()


def _check_appointment(found, docstatus, status, customer):
	if not found:
		raise CustomerNoticeError("Service Appointment was not found.")
	if docstatus == 2 or _clean(status) == CANCELLED:
		raise CustomerNoticeError("Service Appointment is cancelled.")
	if not _clean(customer):
		raise CustomerNoticeError("Service Appointment must name a Customer.")


def _check_sales_invoice(found, docstatus, customer):
	if not found:
		raise CustomerNoticeError("Sales Invoice was not found.")
	if docstatus == 2:
		raise CustomerNoticeError("Sales Invoice is cancelled.")
	if not _clean(customer):
		raise CustomerNoticeError("Sales Invoice must name a Customer.")


def _status(status, docstatus, submitting):
	if submitting or docstatus == 1:
		return SUBMITTED
	if docstatus == 2:
		return DRAFT
	if _clean(status) in ("", DRAFT):
		return DRAFT
	raise CustomerNoticeError("A draft Customer Notice stays Draft until it is submitted.")

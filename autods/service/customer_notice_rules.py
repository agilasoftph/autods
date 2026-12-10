# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice rules for ADR-038, ADR-039, and ADR-040.

This module does not import Frappe. The DocType controller and the website
page load the documents and pass the values in. ADR-039 checks the address
and builds the message. ADR-040 chooses which of those sentences a portal
user may see. This module does not send mail itself.
"""

DRAFT = "Draft"
SUBMITTED = "Submitted"
CANCELLED = "Cancelled"
NO_EMAIL = "Customer has no email address."
QUEUE_LINE = "Submit queues this notice. Save does not. Cancel does not. The Email menu is a different send."
EARLIER_MAIL = "The earlier queued mail still stands."
NAME_LATER = "The subject and message use the notice name. They show here after the draft is saved."
ONE_EVENT = "A Customer Notice names one Service Appointment or one Sales Invoice."
NEED_EVENT = "A Customer Notice names a Service Appointment or a Sales Invoice."
NOT_A_PORTAL_USER = "This login is not a portal user for a customer."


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
	customer_email="",
):
	"""Return the status to store. Raise CustomerNoticeError when the notice cannot be saved."""
	_check_event(
		service_appointment,
		appointment_found,
		appointment_docstatus,
		appointment_status,
		appointment_customer,
		sales_invoice,
		invoice_found,
		invoice_docstatus,
		invoice_customer,
	)
	if submitting:
		require_customer_email(customer_email)
	return _status(status, docstatus, submitting)


def require_customer_email(email_id):
	"""Return the stripped address, or raise when it cannot be queued."""
	email = (email_id or "").strip()
	if not email or "@" not in email or any(character.isspace() for character in email):
		raise CustomerNoticeError(NO_EMAIL)
	return email


def notice_mail(notice_name, service_appointment, sales_invoice):
	"""Return the subject and the one-line message for one event."""
	appointment = _clean(service_appointment)
	invoice = _clean(sales_invoice)
	if appointment and invoice:
		raise CustomerNoticeError(ONE_EVENT)
	if not appointment and not invoice:
		raise CustomerNoticeError(NEED_EVENT)
	name = _clean(notice_name)
	if appointment:
		event_label = "Service Appointment"
		event_name = appointment
	else:
		event_label = "Sales Invoice"
		event_name = invoice
	subject = f"Customer Notice {name}"
	message = f"Your service advisor recorded Customer Notice {name} for {event_label} {event_name}."
	return subject, message


def notice_form_text(
	*,
	notice_name,
	service_appointment,
	appointment_found,
	appointment_docstatus,
	appointment_status,
	appointment_customer,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_customer,
	customer_email,
	notice_cancelled,
):
	"""Return the form intro. A cancelled event and a cancelled notice are separate."""
	try:
		_check_event(
			service_appointment,
			appointment_found,
			appointment_docstatus,
			appointment_status,
			appointment_customer,
			sales_invoice,
			invoice_found,
			invoice_docstatus,
			invoice_customer,
		)
	except CustomerNoticeError as exc:
		text = str(exc)
		if notice_cancelled:
			text = f"{text}\n{EARLIER_MAIL}"
		return text
	customer = _clean(appointment_customer) or _clean(invoice_customer)
	lines = [f"Customer: {customer}"]
	try:
		email = require_customer_email(customer_email)
	except CustomerNoticeError as exc:
		lines.append(str(exc))
	else:
		lines.append(f"Address: {email}")
	name = _clean(notice_name)
	if name:
		subject, message = notice_mail(name, service_appointment, sales_invoice)
		lines.append(f"Subject: {subject}")
		lines.append(message)
	else:
		lines.append(NAME_LATER)
	lines.append(QUEUE_LINE)
	if notice_cancelled:
		lines.append(EARLIER_MAIL)
	return "\n".join(lines)


def _check_event(
	service_appointment,
	appointment_found,
	appointment_docstatus,
	appointment_status,
	appointment_customer,
	sales_invoice,
	invoice_found,
	invoice_docstatus,
	invoice_customer,
):
	appointment = _clean(service_appointment)
	invoice = _clean(sales_invoice)
	if appointment and invoice:
		raise CustomerNoticeError(ONE_EVENT)
	if not appointment and not invoice:
		raise CustomerNoticeError(NEED_EVENT)
	if appointment:
		_check_appointment(
			appointment_found,
			appointment_docstatus,
			appointment_status,
			appointment_customer,
		)
	else:
		_check_sales_invoice(invoice_found, invoice_docstatus, invoice_customer)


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


def visible_customer_notices(user, portal_rows, notices, appointment_customers, invoice_customers):
	"""Return the portal message and the notice sentences for this login.

	Guest and a blank user get no sentences, even if rows are passed in.
	A signed-in user with no Customer portal parent gets ``NOT_A_PORTAL_USER``.
	"""
	customers = _portal_customers(user, portal_rows)
	if not customers:
		message = "" if _clean(user) in ("", "Guest") else NOT_A_PORTAL_USER
		return {"message": message, "notices": []}
	chosen = {}
	for notice in notices or []:
		if not isinstance(notice, dict) or notice.get("docstatus") != 1:
			continue
		name = _clean(notice.get("name"))
		if not name or name in chosen:
			continue
		appointment = _clean(notice.get("service_appointment"))
		invoice = _clean(notice.get("sales_invoice"))
		if bool(appointment) == bool(invoice):
			continue
		if appointment:
			customer = _clean((appointment_customers or {}).get(appointment))
		else:
			customer = _clean((invoice_customers or {}).get(invoice))
		if not customer or customer not in customers:
			continue
		try:
			_subject, line = notice_mail(name, appointment, invoice)
		except CustomerNoticeError:
			continue
		chosen[name] = {"name": name, "line": line}
	ordered = [chosen[name] for name in sorted(chosen)]
	return {"message": "", "notices": ordered}


def _portal_customers(user, rows):
	cleaned = _clean(user)
	if cleaned in ("", "Guest"):
		return []
	found = []
	for row in rows or []:
		if not isinstance(row, dict):
			continue
		if _clean(row.get("user")) != cleaned:
			continue
		if _clean(row.get("parenttype")) != "Customer":
			continue
		parent = _clean(row.get("parent"))
		if parent and parent not in found:
			found.append(parent)
	return found

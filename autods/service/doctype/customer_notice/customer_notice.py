# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice (ADR-038, ADR-039).

The notice names one Service Appointment or one Sales Invoice. The customer
stays on that document. Money stays on the invoice when that is the event.
Submit queues one email to that customer's address. The address is not stored.
This controller does not route the portal, create an invoice, a journal, a
payment, or a cost-ledger row, or change the appointment or the invoice.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.service.customer_notice_rules import (
	DRAFT,
	CustomerNoticeError,
	evaluate_customer_notice,
	notice_form_text,
	notice_mail,
	require_customer_email,
)


class CustomerNotice(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True, customer_email=self._read_customer_email())

	def on_submit(self):
		email = self._email_for_send()
		subject, message = self._message_for_send()
		frappe.sendmail(
			recipients=[email],
			subject=subject,
			message=message,
			reference_doctype=self.doctype,
			reference_name=self.name,
			delayed=True,
			add_unsubscribe_link=0,
		)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting, customer_email=""):
		try:
			return evaluate_customer_notice(
				service_appointment=self.service_appointment,
				appointment_found=self._exists("Service Appointment", self.service_appointment),
				appointment_docstatus=self._value(
					"Service Appointment", self.service_appointment, "docstatus"
				),
				appointment_status=self._value("Service Appointment", self.service_appointment, "status"),
				appointment_customer=self._value("Service Appointment", self.service_appointment, "customer"),
				sales_invoice=self.sales_invoice,
				invoice_found=self._exists("Sales Invoice", self.sales_invoice),
				invoice_docstatus=self._value("Sales Invoice", self.sales_invoice, "docstatus"),
				invoice_customer=self._value("Sales Invoice", self.sales_invoice, "customer"),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
				customer_email=customer_email,
			)
		except CustomerNoticeError as exc:
			frappe.throw(_(str(exc)))

	def _email_for_send(self):
		try:
			return require_customer_email(self._read_customer_email())
		except CustomerNoticeError as exc:
			frappe.throw(_(str(exc)))

	def _message_for_send(self):
		try:
			return notice_mail(self.name, self.service_appointment, self.sales_invoice)
		except CustomerNoticeError as exc:
			frappe.throw(_(str(exc)))

	def _read_customer_email(self):
		appointment = (self.service_appointment or "").strip()
		invoice = (self.sales_invoice or "").strip()
		customer = None
		if appointment and not invoice:
			customer = self._value("Service Appointment", appointment, "customer")
		elif invoice and not appointment:
			customer = self._value("Sales Invoice", invoice, "customer")
		if not (customer or "").strip():
			return None
		frappe.has_permission("Customer", "read", customer, throw=True)
		return self._value("Customer", customer, "email_id")

	def _exists(self, doctype, name):
		return bool(name) and bool(frappe.db.exists(doctype, name))

	def _value(self, doctype, name, fieldname):
		if not name:
			return None
		return frappe.db.get_value(doctype, name, fieldname)


@frappe.whitelist()
def preview_notice(service_appointment=None, sales_invoice=None, notice_name=None, cancelled=0):
	"""Return the form intro. Read only. Does not queue mail."""
	appointment = (service_appointment or "").strip()
	invoice = (sales_invoice or "").strip()
	notice_name = (notice_name or "").strip()
	client_cancelled = str(cancelled) in {"1", "True", "true"}
	notice_row = bool(notice_name) and bool(frappe.db.exists("Customer Notice", notice_name))
	notice_cancelled = False
	if notice_row:
		frappe.has_permission("Customer Notice", "read", notice_name, throw=True)
		notice_cancelled = frappe.db.get_value("Customer Notice", notice_name, "docstatus") == 2
	elif client_cancelled:
		# An unsaved form cannot be cancelled. The flag does not grant a read.
		notice_cancelled = False
	if appointment:
		frappe.has_permission("Service Appointment", "read", appointment, throw=True)
	if invoice:
		frappe.has_permission("Sales Invoice", "read", invoice, throw=True)
	if not appointment and not invoice and not notice_row:
		frappe.has_permission("Customer Notice", "read", throw=True)
	facts = _event_facts(appointment, invoice)
	return notice_form_text(
		notice_name=notice_name,
		customer_email=facts["customer_email"],
		notice_cancelled=notice_cancelled,
		**{key: facts[key] for key in facts if key != "customer_email"},
	)


def _event_facts(appointment, invoice):
	facts = {
		"service_appointment": appointment or None,
		"appointment_found": bool(appointment) and bool(frappe.db.exists("Service Appointment", appointment)),
		"appointment_docstatus": None,
		"appointment_status": None,
		"appointment_customer": None,
		"sales_invoice": invoice or None,
		"invoice_found": bool(invoice) and bool(frappe.db.exists("Sales Invoice", invoice)),
		"invoice_docstatus": None,
		"invoice_customer": None,
		"customer_email": None,
	}
	if appointment and facts["appointment_found"]:
		facts["appointment_docstatus"] = frappe.db.get_value("Service Appointment", appointment, "docstatus")
		facts["appointment_status"] = frappe.db.get_value("Service Appointment", appointment, "status")
		facts["appointment_customer"] = frappe.db.get_value("Service Appointment", appointment, "customer")
	if invoice and facts["invoice_found"]:
		facts["invoice_docstatus"] = frappe.db.get_value("Sales Invoice", invoice, "docstatus")
		facts["invoice_customer"] = frappe.db.get_value("Sales Invoice", invoice, "customer")
	if appointment and invoice:
		return facts
	customer = (facts["appointment_customer"] or facts["invoice_customer"] or "").strip()
	if not customer:
		return facts
	frappe.has_permission("Customer", "read", customer, throw=True)
	facts["customer_email"] = frappe.db.get_value("Customer", customer, "email_id")
	return facts

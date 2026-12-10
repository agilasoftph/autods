# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Customer Notice (ADR-038).

The notice names one Service Appointment or one Sales Invoice. The customer
stays on that document. Money stays on the invoice when that is the event.
This controller does not send a message, route the portal, create an invoice,
a journal, a payment, or a cost-ledger row, or change the appointment or the
invoice.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.service.customer_notice_rules import DRAFT, CustomerNoticeError, evaluate_customer_notice


class CustomerNotice(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting):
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
			)
		except CustomerNoticeError as exc:
			frappe.throw(_(str(exc)))

	def _exists(self, doctype, name):
		return bool(name) and bool(frappe.db.exists(doctype, name))

	def _value(self, doctype, name, fieldname):
		if not name:
			return None
		return frappe.db.get_value(doctype, name, fieldname)

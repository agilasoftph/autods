# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration (ADR-034, ADR-037, ADR-044).

The registration links a Sold Vehicle Unit and the filing facts: the date,
the user who filed, the receipt number, and the certificate number. Any fee
stays on the linked Sales Invoice. Authority names are not labels on this
document. This controller does not create that invoice, a journal, a payment,
a cost-ledger row, or change the unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.registration_rules import DRAFT, RegistrationError, evaluate_registration


class Registration(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting):
		try:
			return evaluate_registration(
				vehicle_unit=self.vehicle_unit,
				unit_found=self._exists("Vehicle Unit", self.vehicle_unit),
				unit_status=self._value("Vehicle Unit", self.vehicle_unit, "status"),
				filing_date=self.filing_date,
				filed_by=self.filed_by,
				user_found=self._exists("User", self.filed_by),
				receipt_number=self.receipt_number,
				certificate_number=self.certificate_number,
				sales_invoice=self.sales_invoice,
				**self._invoice_facts(),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except RegistrationError as exc:
			frappe.throw(_(str(exc)))

	def _exists(self, doctype, name):
		return bool(name) and bool(frappe.db.exists(doctype, name))

	def _value(self, doctype, name, fieldname):
		if not name:
			return None
		return frappe.db.get_value(doctype, name, fieldname)

	def _invoice_facts(self):
		empty = {
			"invoice_found": False,
			"invoice_docstatus": None,
			"invoice_vehicle_unit": None,
		}
		if not self.sales_invoice:
			return empty
		meta = frappe.get_meta("Sales Invoice")
		fields = ["docstatus"]
		if meta.has_field("vehicle_unit"):
			fields.append("vehicle_unit")
		row = frappe.db.get_value("Sales Invoice", self.sales_invoice, fields, as_dict=True)
		if not row:
			return empty
		return {
			"invoice_found": True,
			"invoice_docstatus": row.get("docstatus"),
			"invoice_vehicle_unit": row.get("vehicle_unit"),
		}

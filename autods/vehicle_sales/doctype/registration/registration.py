# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Registration (ADR-034, ADR-037, ADR-044, ADR-045, ADR-154).

The registration links a Sold Vehicle Unit and the filing facts: the date,
the user who filed, the receipt number, the certificate number, the paper
release date, and the temporary authority. Optional links name the security
interest, the compulsory cover, the Financing record, and the Vehicle
Delivery Note for this unit. Any fee stays on the linked Sales Invoice.
Authority names are not labels on this document. This controller does not
create that invoice, a journal, a payment, a cost-ledger row, or change the
unit.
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
				paper_release_date=self.paper_release_date,
				temporary_authority=self.temporary_authority,
				security_interest=self.security_interest,
				**self._security_interest_facts(),
				compulsory_cover=self.compulsory_cover,
				compulsory_cover_found=self._exists("Insurance Company", self.compulsory_cover),
				financing=self.financing,
				**self._financing_facts(),
				vehicle_delivery_note=self.vehicle_delivery_note,
				**self._delivery_facts(),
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

	def _security_interest_facts(self):
		facts = self._linked_financing_facts(self.security_interest)
		return {
			"security_interest_found": facts["financing_found"],
			"security_interest_order": facts["financing_order"],
			"security_interest_order_found": facts["financing_order_found"],
			"security_interest_order_vehicle_unit": facts["financing_order_vehicle_unit"],
		}

	def _financing_facts(self):
		return self._linked_financing_facts(self.financing)

	def _linked_financing_facts(self, financing):
		empty = {
			"financing_found": False,
			"financing_order": None,
			"financing_order_found": False,
			"financing_order_vehicle_unit": None,
		}
		if not isinstance(financing, str) or not financing.strip():
			return empty
		if not frappe.db.exists("Financing", financing):
			return empty
		order = frappe.db.get_value("Financing", financing, "vehicle_sales_order")
		if (
			not isinstance(order, str)
			or not order.strip()
			or not frappe.db.exists("Vehicle Sales Order", order)
		):
			return {
				"financing_found": True,
				"financing_order": order,
				"financing_order_found": False,
				"financing_order_vehicle_unit": None,
			}
		return {
			"financing_found": True,
			"financing_order": order,
			"financing_order_found": True,
			"financing_order_vehicle_unit": frappe.db.get_value("Vehicle Sales Order", order, "vehicle_unit"),
		}

	def _delivery_facts(self):
		empty = {
			"delivery_found": False,
			"delivery_vehicle_unit": None,
		}
		if not isinstance(self.vehicle_delivery_note, str) or not self.vehicle_delivery_note.strip():
			return empty
		if not frappe.db.exists("Vehicle Delivery Note", self.vehicle_delivery_note):
			return empty
		return {
			"delivery_found": True,
			"delivery_vehicle_unit": frappe.db.get_value(
				"Vehicle Delivery Note", self.vehicle_delivery_note, "vehicle_unit"
			),
		}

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

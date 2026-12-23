# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Financing (ADR-033, ADR-036, ADR-043, ADR-155).

The record links a Vehicle Sales Order, the Financing Institution that is the
lender, an optional decision, an optional Insurance policy, and an optional
security interest. Down payment, proceeds, and any amortization stay on the
linked Sales Invoice. This controller does not create that invoice, a second
invoice, a journal, a payment, a loan, or a cost-ledger row, and it does not
change the order, the unit, or the policy.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.financing_rules import DRAFT, FinancingError, evaluate_financing


class Financing(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting):
		try:
			return evaluate_financing(
				vehicle_sales_order=self.vehicle_sales_order,
				order_found=self._exists("Vehicle Sales Order", self.vehicle_sales_order),
				order_vehicle_unit=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"
				),
				financing_institution=self.financing_institution,
				institution_found=self._exists("Financing Institution", self.financing_institution),
				decision=self.decision,
				policy=self.policy,
				policy_found=self._exists("Insurance", self.policy),
				security_interest=self.security_interest,
				sales_invoice=self.sales_invoice,
				**self._invoice_facts(),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except FinancingError as exc:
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
			"invoice_vehicle_sales_order": None,
			"invoice_vehicle_unit": None,
		}
		if not self.sales_invoice:
			return empty
		meta = frappe.get_meta("Sales Invoice")
		fields = ["docstatus"]
		if meta.has_field("vehicle_sales_order"):
			fields.append("vehicle_sales_order")
		if meta.has_field("vehicle_unit"):
			fields.append("vehicle_unit")
		row = frappe.db.get_value("Sales Invoice", self.sales_invoice, fields, as_dict=True)
		if not row:
			return empty
		return {
			"invoice_found": True,
			"invoice_docstatus": row.get("docstatus"),
			"invoice_vehicle_sales_order": row.get("vehicle_sales_order"),
			"invoice_vehicle_unit": row.get("vehicle_unit"),
		}

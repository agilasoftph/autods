# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Trade In (ADR-032, ADR-035, ADR-045, ADR-154, ADR-157).

The trade-in links a Vehicle Sales Order and the acquired Vehicle Unit. The
appraisal stores an odometer, a condition, and whether the incoming
registration is encumbered. Optional text stores the incoming registration
and the transfer document. Customer is the person selling the used vehicle.
Blank stays blank. The allowance stays on the linked Sales Invoice or on
the linked Journal Entry. The desk types that Journal Entry. This
controller does not create that invoice, a journal, a payment, a
cost-ledger row, or a Vehicle Unit, and it does not copy the customer onto
the acquired unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.trade_in_rules import DRAFT, TradeInError, evaluate_trade_in


class TradeIn(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting):
		self.customer = (self.customer or "").strip()
		self.journal_entry = (self.journal_entry or "").strip()
		try:
			return evaluate_trade_in(
				vehicle_sales_order=self.vehicle_sales_order,
				order_found=self._exists("Vehicle Sales Order", self.vehicle_sales_order),
				order_vehicle_unit=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"
				),
				acquired_vehicle_unit=self.acquired_vehicle_unit,
				acquired_found=self._exists("Vehicle Unit", self.acquired_vehicle_unit),
				customer=self.customer,
				customer_found=self._exists("Customer", self.customer),
				sales_invoice=self.sales_invoice,
				**self._invoice_facts(),
				journal_entry=self.journal_entry,
				**self._journal_facts(),
				odometer=self.odometer,
				condition=self.condition,
				encumbered=self.encumbered,
				incoming_registration=self.incoming_registration,
				transfer_document=self.transfer_document,
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except TradeInError as exc:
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

	def _journal_facts(self):
		empty = {
			"journal_found": False,
			"journal_docstatus": None,
		}
		if not self.journal_entry:
			return empty
		row = frappe.db.get_value(
			"Journal Entry", self.journal_entry, ["docstatus"], as_dict=True
		)
		if not row:
			return empty
		return {
			"journal_found": True,
			"journal_docstatus": row.get("docstatus"),
		}

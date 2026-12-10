# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Target (ADR-041, ADR-042).

The record names one Vehicle Make and an optional target quantity. Incentive
and holdback stay off this document. Money, when there is any, stays on the
optional Sales Invoice. This controller does not create that invoice, a
journal, a payment, or a cost-ledger row, and it does not change the make.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.principal_target_rules import DRAFT, PrincipalTargetError, evaluate_principal_target


class PrincipalTarget(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)

	def before_submit(self):
		self.status = self._evaluate(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _evaluate(self, submitting):
		try:
			return evaluate_principal_target(
				vehicle_make=self.vehicle_make,
				make_found=self._exists("Vehicle Make", self.vehicle_make),
				quantity=self.quantity,
				sales_invoice=self.sales_invoice,
				invoice_found=self._exists("Sales Invoice", self.sales_invoice),
				invoice_docstatus=self._value("Sales Invoice", self.sales_invoice, "docstatus"),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except PrincipalTargetError as exc:
			frappe.throw(_(str(exc)))

	def _exists(self, doctype, name):
		return bool(name) and bool(frappe.db.exists(doctype, name))

	def _value(self, doctype, name, fieldname):
		if not name:
			return None
		return frappe.db.get_value(doctype, name, fieldname)

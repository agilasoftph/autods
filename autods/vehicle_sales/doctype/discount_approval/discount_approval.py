# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Discount Approval (ADR-046).

The record names one Vehicle Sales Quote or one Vehicle Sales Order. Customer
name and vehicle unit are copied from that document. The discount stays on the
quote and the order. Money, when there is any, stays on the optional Sales
Invoice. This controller does not create that invoice, a journal, a payment,
or a cost-ledger row, and it does not change the quote, the order, or the unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.discount_approval_rules import (
	DRAFT,
	DiscountApprovalError,
	evaluate_discount_approval,
)


class DiscountApproval(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		try:
			decision = evaluate_discount_approval(
				vehicle_sales_quote=self.vehicle_sales_quote,
				quote_found=self._exists("Vehicle Sales Quote", self.vehicle_sales_quote),
				quote_docstatus=self._value("Vehicle Sales Quote", self.vehicle_sales_quote, "docstatus"),
				quote_customer_name=self._value(
					"Vehicle Sales Quote", self.vehicle_sales_quote, "customer_name"
				),
				quote_vehicle_unit=self._value(
					"Vehicle Sales Quote", self.vehicle_sales_quote, "vehicle_unit"
				),
				vehicle_sales_order=self.vehicle_sales_order,
				order_found=self._exists("Vehicle Sales Order", self.vehicle_sales_order),
				order_docstatus=self._value("Vehicle Sales Order", self.vehicle_sales_order, "docstatus"),
				order_customer_name=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "customer_name"
				),
				order_vehicle_unit=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"
				),
				unit_found=self._selected_unit_found(),
				sales_invoice=self.sales_invoice,
				invoice_found=self._exists("Sales Invoice", self.sales_invoice),
				invoice_docstatus=self._value("Sales Invoice", self.sales_invoice, "docstatus"),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except DiscountApprovalError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.customer_name = decision.customer_name
		self.vehicle_unit = decision.vehicle_unit

	def _selected_unit_found(self):
		quote = _clean(self.vehicle_sales_quote)
		order = _clean(self.vehicle_sales_order)
		if bool(quote) == bool(order):
			return False
		doctype = "Vehicle Sales Quote" if quote else "Vehicle Sales Order"
		name = quote or order
		unit = _clean(self._value(doctype, name, "vehicle_unit"))
		return bool(unit) and bool(frappe.db.exists("Vehicle Unit", unit))

	def _exists(self, doctype, name):
		cleaned = _clean(name)
		return bool(cleaned) and bool(frappe.db.exists(doctype, cleaned))

	def _value(self, doctype, name, fieldname):
		cleaned = _clean(name)
		if not cleaned:
			return None
		return frappe.db.get_value(doctype, cleaned, fieldname)


def _clean(value):
	return (value or "").strip()

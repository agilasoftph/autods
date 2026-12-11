# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Assignment (ADR-049).

The desk names one Vehicle Sales Order and one User. Customer name and vehicle
unit are copied from that order. The User is the person responsible for the
sale. This record stores no amount. The controller does not change the order
or the unit.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.assignment_rules import (
	DRAFT,
	AssignmentError,
	evaluate_assignment,
)


class Assignment(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		try:
			decision = evaluate_assignment(
				vehicle_sales_order=self.vehicle_sales_order,
				order_found=self._exists("Vehicle Sales Order", self.vehicle_sales_order),
				order_docstatus=self._value("Vehicle Sales Order", self.vehicle_sales_order, "docstatus"),
				order_customer_name=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "customer_name"
				),
				order_vehicle_unit=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"
				),
				salesperson=self.salesperson,
				user_found=self._exists("User", self.salesperson),
				unit_found=self._unit_found(),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except AssignmentError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.salesperson = decision.salesperson
		self.customer_name = decision.customer_name
		self.vehicle_unit = decision.vehicle_unit

	def _unit_found(self):
		unit = _clean(self._value("Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"))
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

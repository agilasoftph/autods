# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Pre-Delivery Inspection (ADR-047, ADR-115).

The salesperson names one Vehicle Sales Order before delivery. Customer name
and vehicle unit are copied from that order. An empty checklist is filled from
Delivery Checklist Item. This record stores no amount. The controller does not
change the order or the unit, and it does not create a delivery note.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.vehicle_sales.pre_delivery_inspection_rules import (
	DRAFT,
	PreDeliveryInspectionError,
	checklist_rows_from_items,
	evaluate_checklist,
	evaluate_pre_delivery_inspection,
)


class PreDeliveryInspection(Document):
	def validate(self):
		self._apply(submitting=False)

	def before_submit(self):
		self._apply(submitting=True)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)

	def _apply(self, submitting):
		try:
			decision = evaluate_pre_delivery_inspection(
				vehicle_sales_order=self.vehicle_sales_order,
				order_found=self._exists("Vehicle Sales Order", self.vehicle_sales_order),
				order_docstatus=self._value("Vehicle Sales Order", self.vehicle_sales_order, "docstatus"),
				order_customer_name=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "customer_name"
				),
				order_vehicle_unit=self._value(
					"Vehicle Sales Order", self.vehicle_sales_order, "vehicle_unit"
				),
				unit_found=self._unit_found(),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
			self._fill_empty_checklist()
			rows = evaluate_checklist(self.inspection_checklist, self._found_checklist_items())
		except PreDeliveryInspectionError as exc:
			frappe.throw(_(str(exc)))
		self.status = decision.status
		self.customer_name = decision.customer_name
		self.vehicle_unit = decision.vehicle_unit
		self._write_checklist(rows)

	def _fill_empty_checklist(self):
		if self.inspection_checklist:
			return
		for row in checklist_rows_from_items(self._checklist_masters()):
			self.append(
				"inspection_checklist",
				{
					"checklist_item": row.checklist_item,
					"description": row.description,
					"checked": row.checked,
					"remarks": row.remarks,
				},
			)

	def _write_checklist(self, rows):
		for child, row in zip(self.inspection_checklist, rows, strict=True):
			child.checklist_item = row.checklist_item
			if not _clean(child.description):
				child.description = (
					self._value("Delivery Checklist Item", row.checklist_item, "description") or ""
				)
			child.checked = row.checked
			child.remarks = row.remarks

	def _checklist_masters(self):
		return frappe.get_list(
			"Delivery Checklist Item",
			fields=["name", "description"],
			order_by="code asc",
			limit_page_length=0,
		)

	def _found_checklist_items(self):
		found = []
		for row in self.inspection_checklist or []:
			name = _clean(row.checklist_item)
			if name and frappe.db.exists("Delivery Checklist Item", name):
				found.append(name)
		return found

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

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim (ADR-031).

The claim links a sold Vehicle Unit and a Repair Order. Money stays on the
linked Sales Invoice. This controller does not create that invoice, a journal,
a payment, or a cost-ledger row.
"""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.principal_export import notify_claim
from autods.principal_management.principal_sync import preview_claim_connection
from autods.principal_management.principal_sync_rules import cancel_after_sync_message
from autods.service.warranty_claim_repair_order_company_rules import (
	WarrantyClaimRepairOrderCompanyError,
	check_warranty_claim_repair_order_company,
)
from autods.service.warranty_claim_rules import DRAFT, WarrantyClaimError, evaluate_warranty_claim
from autods.service.warranty_claim_unit_company_rules import (
	WarrantyClaimUnitCompanyError,
	check_warranty_claim_unit_company,
)


class WarrantyClaim(Document):
	def validate(self):
		self.status = self._evaluate(submitting=False)
		self._check_warranty_claim_repair_order_company()
		self._show_principal_fields()
		self._check_warranty_claim_unit_company()

	def before_submit(self):
		self.status = self._evaluate(submitting=True)
		self._check_warranty_claim_repair_order_company()
		self._show_principal_fields()
		self._check_warranty_claim_unit_company()

	def on_submit(self):
		notify_claim(self.name)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)
		notify_claim(self.name)
		message = cancel_after_sync_message(self.remote_name, "claim")
		if message:
			frappe.msgprint(_(message))

	def _show_principal_fields(self):
		self.company = self._value("Repair Order", self.repair_order, "company")
		self.principal_decision = self._value("Repair Order", self.repair_order, "principal_decision")
		self.connection = preview_claim_connection(self.repair_order, self.vehicle_unit)

	def _check_warranty_claim_repair_order_company(self):
		"""Reject a Repair Order of another company. Write nothing on the claim or the Repair Order."""
		name = (self.repair_order or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Repair Order", name, ["company"], as_dict=True)
		try:
			check_warranty_claim_repair_order_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except WarrantyClaimRepairOrderCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _check_warranty_claim_unit_company(self):
		"""Reject a Vehicle Unit of another company. Write nothing on the claim or the unit."""
		name = (self.vehicle_unit or "").strip()
		if not name:
			return
		row = frappe.db.get_value("Vehicle Unit", name, ["company"], as_dict=True)
		try:
			check_warranty_claim_unit_company(
				name,
				row.company if row else None,
				self.company,
				bool(row),
			)
		except WarrantyClaimUnitCompanyError as exc:
			frappe.throw(_(str(exc)))

	def _evaluate(self, submitting):
		try:
			return evaluate_warranty_claim(
				vehicle_unit=self.vehicle_unit,
				vehicle_found=self._exists("Vehicle Unit", self.vehicle_unit),
				vehicle_status=self._value("Vehicle Unit", self.vehicle_unit, "status"),
				repair_order=self.repair_order,
				repair_found=self._exists("Repair Order", self.repair_order),
				repair_vehicle_unit=self._value("Repair Order", self.repair_order, "vehicle_unit"),
				sales_invoice=self.sales_invoice,
				**self._invoice_facts(),
				status=self.status,
				docstatus=self.docstatus,
				submitting=submitting,
			)
		except WarrantyClaimError as exc:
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
			"invoice_repair_order": None,
		}
		if not self.sales_invoice:
			return empty
		meta = frappe.get_meta("Sales Invoice")
		fields = ["docstatus"]
		if meta.has_field("vehicle_unit"):
			fields.append("vehicle_unit")
		if meta.has_field("repair_order"):
			fields.append("repair_order")
		row = frappe.db.get_value("Sales Invoice", self.sales_invoice, fields, as_dict=True)
		if not row:
			return empty
		return {
			"invoice_found": True,
			"invoice_docstatus": row.get("docstatus"),
			"invoice_vehicle_unit": row.get("vehicle_unit"),
			"invoice_repair_order": row.get("repair_order"),
		}

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.data import flt

from autods.vehicle_sales.cost_ledger_company_rules import (
	SUBMITTED_REFERENCE_TYPES,
	CostLedgerCompanyError,
	resolve_cost_ledger_company,
)


class VehicleCostLedger(Document):
	def validate(self):
		self._resolve_cost_company()
		if not self.posting_date:
			self.posting_date = frappe.utils.getdate()

	def _resolve_cost_company(self):
		"""Use the submitted voucher or a stored Dealership company. Do not read a user default."""
		voucher_type = (self.voucher_type or "").strip()
		voucher_no = (self.voucher_no or "").strip()
		reference_company = None
		reference_submitted = False
		if voucher_type in SUBMITTED_REFERENCE_TYPES and voucher_no:
			row = frappe.db.get_value(voucher_type, voucher_no, ["company", "docstatus"], as_dict=True)
			if row and int(row.docstatus or 0) == 1:
				reference_submitted = True
				reference_company = row.company
		ownership = None
		unit_company = None
		if (self.vehicle_unit or "").strip():
			unit = frappe.db.get_value(
				"Vehicle Unit", self.vehicle_unit, ["ownership", "company"], as_dict=True
			)
			if unit:
				ownership = unit.ownership
				unit_company = unit.company
		try:
			self.company = resolve_cost_ledger_company(
				self.company,
				reference_company,
				reference_submitted,
				ownership,
				unit_company,
			)
		except CostLedgerCompanyError as exc:
			frappe.throw(_(str(exc)))

	def on_submit(self):
		recompute_vehicle_unit_cost(self.vehicle_unit)

	def on_cancel(self):
		recompute_vehicle_unit_cost(self.vehicle_unit)


def recompute_vehicle_unit_cost(vehicle_unit):
	"""
	Recompute the Vehicle Unit's current cost as the sum of all submitted
	Vehicle Cost Ledger amounts (Base/Freight/Accessory/Installation/Opening
	add to cost; COGS subtracts; Adjustment is signed by user).
	"""
	if not vehicle_unit or not frappe.db.exists("Vehicle Unit", vehicle_unit):
		return
	rows = frappe.get_all(
		"Vehicle Cost Ledger",
		filters={"vehicle_unit": vehicle_unit, "docstatus": 1},
		fields=["cost_type", "amount"],
	)
	current = 0.0
	accessory_cost = 0.0
	for r in rows:
		amt = flt(r.amount, 2)
		if r.cost_type == "COGS":
			current -= amt
		else:
			current += amt
		if r.cost_type in ("Accessory", "Installation"):
			accessory_cost += amt
	frappe.db.set_value(
		"Vehicle Unit",
		vehicle_unit,
		{
			"current_cost": current,
			"total_accessory_cost": accessory_cost,
			"total_unit_cost": current,
		},
	)


def add_entry(
	vehicle_unit,
	amount,
	cost_type,
	voucher_type=None,
	voucher_no=None,
	account=None,
	cost_center=None,
	posting_date=None,
	company=None,
	journal_entry=None,
	remarks=None,
	is_opening=0,
	submit=True,
):
	"""Programmatic helper to create + (optionally) submit a Vehicle Cost Ledger entry."""
	doc = frappe.new_doc("Vehicle Cost Ledger")
	doc.vehicle_unit = vehicle_unit
	doc.amount = flt(amount, 2)
	doc.cost_type = cost_type
	doc.voucher_type = voucher_type or "Manual"
	doc.voucher_no = voucher_no
	doc.account = account
	doc.cost_center = cost_center
	doc.posting_date = posting_date or frappe.utils.getdate()
	doc.company = company
	doc.journal_entry = journal_entry
	doc.remarks = remarks
	doc.is_opening = 1 if is_opening else 0
	doc.flags.ignore_permissions = True
	doc.insert(ignore_permissions=True)
	if submit:
		doc.submit()
	return doc

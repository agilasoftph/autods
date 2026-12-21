# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Advisory is a recall, campaign, bulletin, or circular. Sync does not open a Repair Order."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.principal_sync_rules import DRAFT, SUBMITTED


class PrincipalAdvisory(Document):
	def validate(self):
		if self.advisory_type not in ("Recall", "Campaign", "Bulletin", "Circular"):
			frappe.throw(_("Advisory Type is required."))
		if not self.vehicle_make:
			frappe.throw(_("Vehicle Make is required."))
		if not self.notice_code:
			frappe.throw(_("Notice Code is required."))
		for row in self.units or []:
			if not row.vehicle_unit and not row.vin:
				frappe.throw(_("Each unit row needs a Vehicle Unit or a VIN."))
		if self.docstatus == 0:
			self.status = DRAFT

	def before_submit(self):
		self.status = SUBMITTED

	def on_submit(self):
		if self.advisory_type != "Recall":
			return
		for row in self.units or []:
			vin = row.vin or row.vehicle_unit
			if not vin:
				continue
			existing = frappe.db.get_value("VINCheck", {"vin": vin}, "name")
			if existing:
				frappe.db.set_value(
					"VINCheck",
					existing,
					{"notice_code": self.notice_code, "notice_message": self.message},
				)

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)


def _open_repair_order(vehicle_unit, notice_code):
	rows = frappe.get_all(
		"Repair Order",
		filters={
			"vehicle_unit": vehicle_unit,
			"campaign": notice_code,
			"docstatus": ["in", [0, 1]],
		},
		fields=["name", "status"],
	)
	for row in rows:
		if row.status not in ("Completed", "Cancelled"):
			return row.name
	return None


@frappe.whitelist()
def open_repair_order(advisory, vehicle_unit=None, vin=None):
	doc = frappe.get_doc("Principal Advisory", advisory)
	doc.check_permission("read")
	if doc.docstatus != 1 or doc.advisory_type != "Recall":
		frappe.throw(_("Open Repair Order is for a submitted recall."))
	unit = vehicle_unit
	if not unit and vin:
		unit = frappe.db.get_value("Vehicle Unit", {"code": vin}, "name") or (
			vin if frappe.db.exists("Vehicle Unit", vin) else None
		)
	if not unit or not frappe.db.exists("Vehicle Unit", unit):
		frappe.throw(_("Vehicle Unit was not found."))
	existing = _open_repair_order(unit, doc.notice_code)
	if existing:
		return existing
	customer = frappe.db.get_value("Vehicle Unit", unit, "customer")
	frappe.flags.autods_recall_blank_company = True
	try:
		repair = frappe.new_doc("Repair Order")
		repair.vehicle_unit = unit
		if customer:
			repair.customer = customer
		repair.campaign = doc.notice_code
		repair.company = ""
		repair.insert()
		if repair.company:
			repair.db_set("company", "", update_modified=False)
			repair.company = ""
	finally:
		frappe.flags.autods_recall_blank_company = False
	return repair.name


@frappe.whitelist()
def notices_for_unit(vehicle_unit):
	if not vehicle_unit:
		return []
	units = frappe.get_all(
		"Principal Advisory Unit",
		filters={"vehicle_unit": vehicle_unit},
		fields=["parent"],
	)
	vin_rows = frappe.get_all(
		"Principal Advisory Unit",
		filters={"vin": vehicle_unit},
		fields=["parent"],
	)
	names = {row.parent for row in units + vin_rows}
	notices = []
	for name in names:
		advisory = frappe.db.get_value(
			"Principal Advisory",
			name,
			["advisory_type", "notice_code", "message", "docstatus"],
			as_dict=True,
		)
		if not advisory or advisory.docstatus != 1:
			continue
		if advisory.advisory_type not in ("Recall", "Campaign"):
			continue
		notices.append(
			{
				"notice_code": advisory.notice_code,
				"message": advisory.message,
				"advisory_type": advisory.advisory_type,
			}
		)
	return notices

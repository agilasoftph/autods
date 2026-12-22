# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Catalog Row stages an inbound master. Accept writes the existing master."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.principal_sync_rules import (
	ACCEPTED,
	PENDING,
	REJECTED,
	PrincipalSyncError,
	catalog_accept_kind,
)


class PrincipalCatalogRow(Document):
	def validate(self):
		if self.kind not in ("Make", "Model", "Variant", "Item"):
			frappe.throw(_("Kind is required."))
		if not self.code:
			frappe.throw(_("Code is required."))
		if not self.status:
			self.status = PENDING


def _roles_for(kind):
	if kind == "Item":
		return {"Stock User", "System Manager"}
	return {"Sales User", "System Manager"}


def _check_accept(kind):
	roles = set(frappe.get_roles())
	if not roles.intersection(_roles_for(kind)):
		frappe.throw(_("Not permitted to accept this catalog row."))
	try:
		catalog_accept_kind(kind, ("Make", "Model", "Variant", "Item"))
	except PrincipalSyncError as exc:
		frappe.throw(_(str(exc)))


def _write_master(row):
	description = row.description or row.code
	if row.kind == "Make":
		if frappe.db.exists("Vehicle Make", row.code):
			frappe.db.set_value("Vehicle Make", row.code, "description", description)
			return
		doc = frappe.get_doc({"doctype": "Vehicle Make", "code": row.code, "description": description})
		doc.insert(ignore_permissions=True)
		return
	if row.kind == "Model":
		if not row.vehicle_make:
			frappe.throw(_("Vehicle Make is required."))
		if frappe.db.exists("Vehicle Model", row.code):
			frappe.db.set_value("Vehicle Model", row.code, "description", description)
			return
		doc = frappe.get_doc(
			{
				"doctype": "Vehicle Model",
				"code": row.code,
				"description": description,
				"make": row.vehicle_make,
			}
		)
		doc.insert(ignore_permissions=True)
		return
	if row.kind == "Variant":
		if not row.vehicle_model:
			frappe.throw(_("Vehicle Model is required."))
		if frappe.db.exists("Vehicle Variant", row.code):
			frappe.db.set_value(
				"Vehicle Variant",
				row.code,
				{"variant_name": description, "description": description},
			)
			return
		doc = frappe.get_doc(
			{
				"doctype": "Vehicle Variant",
				"variant_code": row.code,
				"variant_name": description,
				"model": row.vehicle_model,
			}
		)
		doc.insert(ignore_permissions=True)
		return
	if frappe.db.exists("Item", row.code):
		frappe.db.set_value("Item", row.code, "item_name", description)
		return
	item_group = frappe.db.get_single_value("Stock Settings", "item_group")
	stock_uom = frappe.db.get_single_value("Stock Settings", "stock_uom")
	if not item_group or not stock_uom:
		frappe.throw(_("Stock Settings needs Item Group and Stock UOM before a new Item can be accepted."))
	doc = frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": row.code,
			"item_name": description,
			"item_group": item_group,
			"stock_uom": stock_uom,
		}
	)
	doc.insert(ignore_permissions=True)


@frappe.whitelist()
def accept(name):
	row = frappe.get_doc("Principal Catalog Row", name)
	row.check_permission("read")
	_check_accept(row.kind)
	if row.status == ACCEPTED:
		return row.status
	if row.status != PENDING:
		frappe.throw(_("Only a Pending catalog row can be accepted."))
	_write_master(row)
	row.db_set("status", ACCEPTED)
	return ACCEPTED


@frappe.whitelist()
def reject(name):
	row = frappe.get_doc("Principal Catalog Row", name)
	row.check_permission("read")
	_check_accept(row.kind)
	if row.status != PENDING:
		frappe.throw(_("Only a Pending catalog row can be rejected."))
	row.db_set("status", REJECTED)
	return REJECTED

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Principal Order is the dealer request to the principal. Rates stay on Purchase Order."""

import frappe
from frappe import _
from frappe.model.document import Document

from autods.principal_management.principal_sync import preview_order_connection, sync_order
from autods.principal_management.principal_sync_rules import (
	DRAFT,
	SUBMITTED,
	PrincipalSyncError,
	cancel_after_sync_message,
	order_item_ready,
	purchase_rate,
)


class PrincipalOrder(Document):
	def validate(self):
		if not self.company:
			frappe.throw(_("Company is required."))
		if not self.supplier:
			frappe.throw(_("Supplier is required."))
		if not self.vehicle_make:
			frappe.throw(_("Vehicle Make is required."))
		if self.order_kind not in ("Vehicle", "Parts"):
			frappe.throw(_("Order Kind must be Vehicle or Parts."))
		if not self.items:
			frappe.throw(_("Add at least one item."))
		for row in self.items:
			try:
				row.quantity = order_item_ready(row.item, row.quantity)
			except PrincipalSyncError as exc:
				frappe.throw(_(str(exc)))
		self.connection = preview_order_connection(self.company, self.vehicle_make, self.supplier)
		if self.docstatus == 0:
			self.status = DRAFT

	def before_submit(self):
		self.status = SUBMITTED

	def on_submit(self):
		try:
			sync_order(self.name)
		except Exception:
			pass

	def on_cancel(self):
		self.status = DRAFT
		self.db_set("status", self.status)
		message = cancel_after_sync_message(self.remote_name, "order")
		if message:
			frappe.msgprint(_(message))


@frappe.whitelist()
def preview_connection(company=None, vehicle_make=None, supplier=None):
	return preview_order_connection(company, vehicle_make, supplier)


@frappe.whitelist()
def make_purchase_order(source_name):
	order = frappe.get_doc("Principal Order", source_name)
	order.check_permission("write")
	if order.docstatus != 1:
		frappe.throw(_("Submit the Principal Order first."))
	if order.purchase_order and frappe.db.exists("Purchase Order", order.purchase_order):
		return order.purchase_order
	if order.allocated_quantity in (None, ""):
		frappe.throw(_("Allocated Quantity is required before a Purchase Order."))
	roles = set(frappe.get_roles())
	if "System Manager" not in roles:
		if order.order_kind == "Parts" and "Stock User" not in roles:
			frappe.throw(_("A Parts order needs Stock User to create the Purchase Order."))
		if order.order_kind == "Vehicle" and "Sales User" not in roles:
			frappe.throw(_("A Vehicle order needs Sales User to create the Purchase Order."))
	buying_price_list = frappe.db.get_value(
		"Company", order.company, "default_buying_price_list"
	) or frappe.db.get_single_value("Buying Settings", "buying_price_list")
	po = frappe.new_doc("Purchase Order")
	po.company = order.company
	po.supplier = order.supplier
	po.schedule_date = frappe.utils.nowdate()
	for row in order.items:
		rate = None
		if buying_price_list:
			rate = purchase_rate(
				frappe.db.get_value(
					"Item Price",
					{"item_code": row.item, "price_list": buying_price_list, "buying": 1},
					"price_list_rate",
				)
			)
		item = {
			"item_code": row.item,
			"qty": row.quantity,
			"schedule_date": po.schedule_date,
		}
		if rate is not None:
			item["rate"] = rate
		po.append("items", item)
	po.insert()
	order.db_set("purchase_order", po.name)
	return po.name

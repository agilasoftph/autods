# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read a Repair Order and report a charge and Sales Invoice mismatch.

This module does not insert, submit, cancel, or rewrite an order, a charge,
a Sales Invoice, or a journal. It does not fill a blank company or a blank payer.
"""

import frappe
from frappe import _

from autods.service.repair_invoice_reconciliation import reconcile_repair_invoices

_ORDER_FIELDS = (
	"name",
	"docstatus",
	"company",
	"currency",
	"customer",
	"insurance_company",
	"warranty",
)
_CHARGE_FIELDS = ("name", "item", "amount", "bill_type", "bill_to")
_INVOICE_FIELDS = (
	"name",
	"docstatus",
	"company",
	"customer",
	"currency",
	"is_return",
	"repair_order",
)
_ITEM_FIELDS = ("parent", "item_code", "amount")
_FEE_ITEM_FIELDS = (
	"insurance_participation_item",
	"insurance_depreciation_item",
	"insurance_other_fee_item",
)


@frappe.whitelist()
def report_repair_invoices(repair_order):
	"""Return the read-only charge and invoice comparison for one Repair Order."""
	name = (repair_order or "").strip()
	if not name:
		frappe.throw(_("Repair Order is required."))
	for doctype in ("Repair Order", "Sales Invoice", "Service Settings"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Repair Order", name):
		frappe.throw(_("Repair Order {0} was not found.").format(name))
	order = frappe.db.get_value("Repair Order", name, list(_ORDER_FIELDS), as_dict=True) or {}
	charges = frappe.get_all(
		"Repair Order Charges",
		filters={"parent": name, "parenttype": "Repair Order"},
		fields=list(_CHARGE_FIELDS),
		limit_page_length=0,
	)
	return reconcile_repair_invoices(
		{field: order.get(field) for field in _ORDER_FIELDS},
		[{field: row.get(field) for field in _CHARGE_FIELDS} for row in charges],
		_invoices(name),
		_collectible_items(),
	).as_dict()


def _invoices(repair_order):
	meta = frappe.get_meta("Sales Invoice")
	if not meta.has_field("repair_order"):
		return []
	fields = list(_INVOICE_FIELDS)
	if meta.has_field("custom_repair_bill_type"):
		fields.append("custom_repair_bill_type")
	rows = frappe.get_all(
		"Sales Invoice",
		filters={"repair_order": repair_order},
		fields=fields,
		limit_page_length=0,
	)
	names = [(row.get("name") or "").strip() for row in rows if (row.get("name") or "").strip()]
	items = []
	if names:
		items = frappe.get_all(
			"Sales Invoice Item",
			filters={"parent": ["in", names], "parenttype": "Sales Invoice"},
			fields=list(_ITEM_FIELDS),
			limit_page_length=0,
		)
	by_parent = {}
	for item in items:
		parent = (item.get("parent") or "").strip()
		by_parent.setdefault(parent, []).append(
			{"item_code": item.get("item_code"), "amount": item.get("amount")}
		)
	invoices = []
	for row in rows:
		invoices.append(
			{
				"name": row.get("name"),
				"docstatus": row.get("docstatus"),
				"company": row.get("company"),
				"customer": row.get("customer"),
				"currency": row.get("currency"),
				"is_return": row.get("is_return"),
				"repair_order": row.get("repair_order"),
				"custom_repair_bill_type": row.get("custom_repair_bill_type"),
				"items": by_parent.get((row.get("name") or "").strip(), []),
			}
		)
	return invoices


def _collectible_items():
	try:
		settings = frappe.get_single("Service Settings")
	except Exception:
		return []
	codes = []
	for field in _FEE_ITEM_FIELDS:
		code = (settings.get(field) or "").strip()
		if code:
			codes.append(code)
	return codes

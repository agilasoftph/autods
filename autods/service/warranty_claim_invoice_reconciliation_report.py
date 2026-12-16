# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read a Warranty Claim and report a Sales Invoice link mismatch.

This module does not insert, submit, cancel, or rewrite a claim, a repair
order, or an invoice. It does not fill a blank link or a blank company.
"""

import frappe
from frappe import _

from autods.service.warranty_claim_invoice_reconciliation import reconcile_warranty_claim_invoice

_CLAIM_FIELDS = ("name", "docstatus", "vehicle_unit", "repair_order", "sales_invoice")
_ORDER_FIELDS = ("name", "company")
_INVOICE_FIELDS = ("name", "docstatus", "company", "vehicle_unit", "repair_order")


@frappe.whitelist()
def report_warranty_claim_invoice(warranty_claim):
	"""Return the read-only link comparison for one Warranty Claim."""
	name = (warranty_claim or "").strip()
	if not name:
		frappe.throw(_("Warranty Claim is required."))
	for doctype in ("Warranty Claim", "Repair Order", "Sales Invoice"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Warranty Claim", name):
		frappe.throw(_("Warranty Claim {0} was not found.").format(name))
	claim = frappe.db.get_value("Warranty Claim", name, list(_CLAIM_FIELDS), as_dict=True)
	order_name = (claim.get("repair_order") or "").strip()
	order = {}
	if order_name and frappe.db.exists("Repair Order", order_name):
		order = frappe.db.get_value("Repair Order", order_name, list(_ORDER_FIELDS), as_dict=True) or {}
	return reconcile_warranty_claim_invoice(
		{field: claim.get(field) for field in _CLAIM_FIELDS},
		{field: order.get(field) for field in _ORDER_FIELDS},
		_invoice((claim.get("sales_invoice") or "").strip()),
	).as_dict()


def _invoice(invoice_name):
	if not invoice_name or not frappe.db.exists("Sales Invoice", invoice_name):
		return {"found": False}
	meta = frappe.get_meta("Sales Invoice")
	fields = ["name", "docstatus", "company"]
	for field in ("vehicle_unit", "repair_order"):
		if meta.has_field(field):
			fields.append(field)
	row = frappe.db.get_value("Sales Invoice", invoice_name, fields, as_dict=True) or {}
	values = {field: row.get(field) for field in _INVOICE_FIELDS}
	values["found"] = True
	return values

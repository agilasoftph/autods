# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read Vehicle Unit cost records and report a mismatch.

This module does not insert, submit, cancel, or rewrite a journal, a cost
ledger, or a vehicle cost. It does not fill a blank ownership.
"""

import frappe
from frappe import _

from autods.vehicle_sales.cost_reconciliation import reconcile_vehicle_unit_cost

_UNIT_FIELDS = ("name", "ownership", "company", "current_cost")
_LEDGER_FIELDS = (
	"name",
	"vehicle_unit",
	"company",
	"docstatus",
	"cost_type",
	"amount",
	"account",
	"journal_entry",
)
_GL_FIELDS = (
	"voucher_type",
	"voucher_no",
	"account",
	"company",
	"debit",
	"credit",
	"is_cancelled",
)


@frappe.whitelist()
def report_vehicle_unit_cost(vehicle_unit):
	"""Return the read-only cost comparison for one Vehicle Unit."""
	name = (vehicle_unit or "").strip()
	if not name:
		frappe.throw(_("Vehicle Unit is required."))
	for doctype in ("Vehicle Unit", "Vehicle Cost Ledger", "GL Entry"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Vehicle Unit", name):
		frappe.throw(_("Vehicle Unit {0} was not found.").format(name))
	unit = frappe.db.get_value("Vehicle Unit", name, list(_UNIT_FIELDS), as_dict=True)
	rows = frappe.get_all(
		"Vehicle Cost Ledger",
		filters={"vehicle_unit": name},
		fields=list(_LEDGER_FIELDS),
		limit_page_length=0,
	)
	journals = sorted(
		{(row.get("journal_entry") or "").strip() for row in rows if (row.get("journal_entry") or "").strip()}
	)
	gl_entries = []
	if journals:
		gl_entries = frappe.get_all(
			"GL Entry",
			filters={
				"voucher_type": "Journal Entry",
				"voucher_no": ["in", journals],
				"is_cancelled": 0,
			},
			fields=list(_GL_FIELDS),
			limit_page_length=0,
		)
	return reconcile_vehicle_unit_cost(
		{field: unit.get(field) for field in _UNIT_FIELDS},
		[{field: row.get(field) for field in _LEDGER_FIELDS} for row in rows],
		[{field: entry.get(field) for field in _GL_FIELDS} for entry in gl_entries],
	).as_dict()

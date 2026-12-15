# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read a Vehicle Delivery Note and report a cost mismatch.

This module does not insert, submit, cancel, or rewrite a delivery, a journal,
a cost ledger, or a vehicle cost. It does not fill a blank ownership.
"""

import frappe
from frappe import _

from autods.vehicle_sales.delivery_cost_reconciliation import reconcile_delivery_cost

_DELIVERY_FIELDS = (
	"name",
	"docstatus",
	"company",
	"vehicle_unit",
	"journal_entry",
	"vehicle_cost_ledger",
	"cogs_account",
	"vehicle_inventory_account",
)
_UNIT_FIELDS = ("name", "ownership", "company")
_LEDGER_FIELDS = (
	"name",
	"vehicle_unit",
	"company",
	"docstatus",
	"cost_type",
	"amount",
	"voucher_type",
	"voucher_no",
)
_LINE_FIELDS = ("account", "debit", "credit", "debit_in_account_currency", "credit_in_account_currency")


@frappe.whitelist()
def report_delivery_cost(vehicle_delivery_note):
	"""Return the read-only delivery cost comparison for one Vehicle Delivery Note."""
	name = (vehicle_delivery_note or "").strip()
	if not name:
		frappe.throw(_("Vehicle Delivery Note is required."))
	for doctype in ("Vehicle Delivery Note", "Vehicle Unit", "Vehicle Cost Ledger", "Journal Entry"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Vehicle Delivery Note", name):
		frappe.throw(_("Vehicle Delivery Note {0} was not found.").format(name))
	delivery = frappe.db.get_value("Vehicle Delivery Note", name, list(_DELIVERY_FIELDS), as_dict=True)
	unit_name = (delivery.get("vehicle_unit") or "").strip()
	unit = {}
	rows = []
	if unit_name and frappe.db.exists("Vehicle Unit", unit_name):
		unit = frappe.db.get_value("Vehicle Unit", unit_name, list(_UNIT_FIELDS), as_dict=True) or {}
		rows = frappe.get_all(
			"Vehicle Cost Ledger",
			filters={"vehicle_unit": unit_name},
			fields=list(_LEDGER_FIELDS),
			limit_page_length=0,
		)
	journal_name = (delivery.get("journal_entry") or "").strip()
	journal_lines = _journal_lines(journal_name)
	return reconcile_delivery_cost(
		{field: delivery.get(field) for field in _DELIVERY_FIELDS},
		{field: unit.get(field) for field in _UNIT_FIELDS},
		[{field: row.get(field) for field in _LEDGER_FIELDS} for row in rows],
		journal_lines,
	).as_dict()


def _journal_lines(journal_name):
	if not journal_name or not frappe.db.exists("Journal Entry", journal_name):
		return []
	journal = frappe.db.get_value("Journal Entry", journal_name, ["company", "docstatus"], as_dict=True) or {}
	rows = frappe.get_all(
		"Journal Entry Account",
		filters={"parent": journal_name, "parenttype": "Journal Entry"},
		fields=list(_LINE_FIELDS),
		limit_page_length=0,
	)
	lines = []
	for row in rows:
		lines.append(
			{
				"journal_entry": journal_name,
				"account": row.get("account"),
				"debit": _amount(row, "debit", "debit_in_account_currency"),
				"credit": _amount(row, "credit", "credit_in_account_currency"),
				"company": journal.get("company"),
				"docstatus": journal.get("docstatus"),
			}
		)
	return lines


def _amount(row, base, account_currency):
	value = row.get(base)
	if value not in (None, ""):
		return value
	return row.get(account_currency)

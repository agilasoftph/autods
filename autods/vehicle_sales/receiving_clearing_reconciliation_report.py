# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read a Vehicle Receiving and report a clearing mismatch.

This module does not insert, submit, cancel, or rewrite a receiving, a journal,
or a vehicle cost. It does not fill a blank ownership.
"""

import frappe
from frappe import _

from autods.vehicle_sales.receiving_clearing_reconciliation import reconcile_receiving_clearing

_RECEIVING_FIELDS = (
	"name",
	"docstatus",
	"company",
	"vehicle_unit",
	"journal_entry",
	"stock_received_but_not_billed",
	"total_cost",
)
_UNIT_FIELDS = ("name", "ownership", "company")
_LINE_FIELDS = ("account", "debit", "credit", "debit_in_account_currency", "credit_in_account_currency")


@frappe.whitelist()
def report_receiving_clearing(vehicle_receiving):
	"""Return the read-only clearing comparison for one Vehicle Receiving."""
	name = (vehicle_receiving or "").strip()
	if not name:
		frappe.throw(_("Vehicle Receiving is required."))
	for doctype in ("Vehicle Receiving", "Vehicle Unit", "Journal Entry"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Vehicle Receiving", name):
		frappe.throw(_("Vehicle Receiving {0} was not found.").format(name))
	receiving = frappe.db.get_value("Vehicle Receiving", name, list(_RECEIVING_FIELDS), as_dict=True)
	unit_name = (receiving.get("vehicle_unit") or "").strip()
	unit = {}
	if unit_name and frappe.db.exists("Vehicle Unit", unit_name):
		unit = frappe.db.get_value("Vehicle Unit", unit_name, list(_UNIT_FIELDS), as_dict=True) or {}
	journal_name = (receiving.get("journal_entry") or "").strip()
	return reconcile_receiving_clearing(
		{field: receiving.get(field) for field in _RECEIVING_FIELDS},
		{field: unit.get(field) for field in _UNIT_FIELDS},
		_journal_lines(journal_name),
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

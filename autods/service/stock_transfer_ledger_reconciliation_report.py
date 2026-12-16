# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read one Material Transfer and its Stock Ledger rows and report a mismatch.

This module does not insert a Stock Ledger Entry. It does not rewrite a stock
entry. It does not fill a blank company or a blank warehouse.
"""

import frappe
from frappe import _

from autods.service.stock_transfer_ledger_reconciliation import reconcile_stock_transfer_ledger

_ENTRY_FIELDS = ("name", "docstatus", "company", "purpose")
_LINE_FIELDS = ("item_code", "transfer_qty", "s_warehouse", "t_warehouse")
_LEDGER_FIELDS = (
	"item_code",
	"actual_qty",
	"warehouse",
	"company",
	"voucher_type",
	"voucher_no",
	"is_cancelled",
)


@frappe.whitelist()
def report_stock_transfer_ledger(stock_entry):
	"""Return the read-only stock ledger comparison for one Material Transfer."""
	name = (stock_entry or "").strip()
	if not name:
		frappe.throw(_("Stock Entry is required."))
	for doctype in ("Stock Entry", "Stock Ledger Entry"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Stock Entry", name):
		frappe.throw(_("Stock Entry {0} was not found.").format(name))
	entry = frappe.db.get_value("Stock Entry", name, list(_ENTRY_FIELDS), as_dict=True)
	lines = frappe.get_all(
		"Stock Entry Detail",
		filters={"parent": name, "parenttype": "Stock Entry"},
		fields=list(_LINE_FIELDS),
		limit_page_length=0,
	)
	ledger_rows = frappe.get_all(
		"Stock Ledger Entry",
		filters={"voucher_type": "Stock Entry", "voucher_no": name},
		fields=list(_LEDGER_FIELDS),
		limit_page_length=0,
	)
	return reconcile_stock_transfer_ledger(
		{field: entry.get(field) for field in _ENTRY_FIELDS},
		[{field: line.get(field) for field in _LINE_FIELDS} for line in lines],
		[{field: row.get(field) for field in _LEDGER_FIELDS} for row in ledger_rows],
	).as_dict()

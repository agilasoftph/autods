# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Keep Vehicle Unit and Repair Order accounting-dimension columns in place.

ERPNext budget validation selects those dimension fields. A registered
Accounting Dimension whose column never reached Budget makes Purchase Order
submit fail with Unknown column. Re-running the ERPNext dimension installer
adds a missing field and column. It does not post money and it does not
change a submitted document.
"""

import frappe

# Document type, fieldname. Order matches the original dimension patches.
ACCOUNTING_DIMENSIONS = (
	("Vehicle Unit", "vehicle_unit"),
	("Repair Order", "repair_order"),
)


def repair_accounting_dimensions():
	"""Install and migrate entry point. Recheck both AutoDS dimensions."""
	repair_dimension_columns()


def repair_dimension_columns(document_types=None):
	"""Create missing dimension fields and columns for the named document types.

	``document_types`` is a tuple of DocType names. ``None`` repairs every
	dimension in ``ACCOUNTING_DIMENSIONS``. A dimension that is not registered
	is left for the patch that creates it.
	"""
	if not frappe.db.exists("DocType", "Accounting Dimension"):
		return

	try:
		from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import (
			make_dimension_in_accounting_doctypes,
		)
	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"AutoDS: accounting dimension installer is unavailable",
		)
		return

	wanted = set(document_types) if document_types else None
	for document_type, fieldname in ACCOUNTING_DIMENSIONS:
		if wanted is not None and document_type not in wanted:
			continue
		_repair_one_dimension(document_type, fieldname, make_dimension_in_accounting_doctypes)


def _repair_one_dimension(document_type, fieldname, make_dimension_in_accounting_doctypes):
	dim_name = frappe.db.get_value(
		"Accounting Dimension", {"document_type": document_type}, "name"
	)
	if not dim_name:
		return
	try:
		dim = frappe.get_doc("Accounting Dimension", dim_name)
		make_dimension_in_accounting_doctypes(dim)
		_sync_missing_columns(dim.fieldname or fieldname)
		frappe.db.commit()
	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			f"AutoDS: repair of {document_type} accounting dimension failed",
		)


def _sync_missing_columns(fieldname):
	"""Add the database column when the field exists and the column does not."""
	for doctype in _dimension_doctypes():
		if not doctype or not frappe.db.table_exists(doctype):
			continue
		meta = frappe.get_meta(doctype)
		if meta.has_field(fieldname) and not frappe.db.has_column(doctype, fieldname):
			frappe.db.updatedb(doctype)


def _dimension_doctypes():
	try:
		from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import (
			get_doctypes_with_dimensions,
		)

		rows = get_doctypes_with_dimensions() or []
	except Exception:
		rows = frappe.get_hooks("accounting_dimension_doctypes") or []

	doctypes = []
	for row in rows:
		if isinstance(row, dict):
			name = row.get("doctype") or row.get("document_type")
		else:
			name = row
		if name:
			doctypes.append(name)
	return doctypes

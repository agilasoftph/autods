# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Rename a master to its stored code when that code is filled and unique.

A blank code is not given a value. An empty string is stored as NULL, which is
how Frappe saves an empty unique field, so more than one blank can remain.
A repeated code is not rewritten. A failure on one row does not stop the rest,
and this patch does not raise.
"""

import frappe
from frappe.model.rename_doc import rename_doc

from autods.master_code_rename_rules import rename_plan

# (DocType, code field). VINCheck uses vin. notice_code is not a name.
MASTERS = (
	("Body Type", "code"),
	("Financing Institution", "code"),
	("Insurance", "code"),
	("Repair Concern", "code"),
	("Work Area", "work_area_code"),
	("Concern Category", "code"),
	("VINCheck", "vin"),
)


def execute():
	for doctype, fieldname in MASTERS:
		try:
			_rename_one(doctype, fieldname)
		except Exception:
			_log_skipped(doctype)


def _rename_one(doctype, fieldname):
	if not frappe.db.has_table(doctype) or fieldname not in _columns(doctype):
		return

	table = f"tab{doctype}"
	rows = frappe.db.sql(
		f"select `name`, `{fieldname}` as `code` from `{table}`",
		as_dict=True,
	)
	for old, new in rename_plan(rows):
		try:
			rename_doc(
				doctype,
				old,
				new,
				force=True,
				ignore_permissions=True,
				show_alert=False,
			)
		except Exception:
			_log_skipped(doctype)

	# Commit the renames before the column update and any index change.
	frappe.db.commit()
	frappe.db.sql(
		f"update `{table}` set `{fieldname}` = NULL "
		f"where `{fieldname}` is not null and trim(`{fieldname}`) = ''"
	)
	frappe.db.commit()
	_keep_duplicate_codes_from_stopping_migrate(doctype, fieldname, table)


def _keep_duplicate_codes_from_stopping_migrate(doctype, fieldname, table):
	"""Leave a non-unique index in place when filled codes are repeated.

	Frappe 16 on MariaDB stops migrate if it adds a unique index over repeated
	values. An index whose name is the field name is kept instead, and migrate
	continues. This does not change the stored codes.
	"""
	if frappe.db.db_type != "mariadb":
		return
	if not _filled_codes_repeat(table, fieldname):
		return
	if _column_already_unique(table, fieldname):
		return
	if _index_named(table, fieldname):
		return
	try:
		frappe.db.commit()
		frappe.db.sql(f"alter table `{table}` add index `{fieldname}` (`{fieldname}`)")
		frappe.db.commit()
	except Exception:
		_log_skipped(doctype)


def _filled_codes_repeat(table, fieldname):
	found = frappe.db.sql(
		f"select `{fieldname}` from `{table}` "
		f"where `{fieldname}` is not null and trim(`{fieldname}`) != '' "
		f"group by `{fieldname}` having count(*) > 1 limit 1"
	)
	return bool(found)


def _column_already_unique(table, fieldname):
	rows = frappe.db.sql(
		"""
		select non_unique
		from information_schema.statistics
		where table_schema = database()
			and table_name = %s
			and column_name = %s
		""",
		(table, fieldname),
	)
	return any(int(row[0]) == 0 for row in rows)


def _index_named(table, fieldname):
	rows = frappe.db.sql(
		"""
		select index_name
		from information_schema.statistics
		where table_schema = database()
			and table_name = %s
			and index_name = %s
		limit 1
		""",
		(table, fieldname),
	)
	return bool(rows)


def _columns(doctype):
	try:
		return frappe.db.get_table_columns(doctype) or []
	except Exception:
		return []


def _log_skipped(doctype):
	try:
		frappe.log_error(
			frappe.get_traceback(),
			f"AutoDS: {doctype} code rename skipped",
		)
	except Exception:
		pass

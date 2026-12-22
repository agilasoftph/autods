# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Remove leftover Vehicle Sales Quote timeline rows whose quote is gone.

A Version or Comment row is deleted only when no Vehicle Sales Quote still
uses that name. Live quote history stays. A second run matches no extra rows.
"""

import frappe

from autods.vehicle_sales.vehicle_sales_quote_history_rules import TIMELINE_LINKS

QUOTE = "Vehicle Sales Quote"


def execute():
	if not frappe.db.table_exists(QUOTE):
		return
	for doctype, doctype_field, name_field in TIMELINE_LINKS:
		if not frappe.db.table_exists(doctype):
			continue
		if not frappe.db.has_column(doctype, doctype_field):
			continue
		if not frappe.db.has_column(doctype, name_field):
			continue
		frappe.db.sql(
			f"""
			DELETE FROM `tab{doctype}`
			WHERE `{doctype_field}` = %s
			  AND `{name_field}` IS NOT NULL
			  AND `{name_field}` != ''
			  AND `{name_field}` NOT IN (SELECT `name` FROM `tabVehicle Sales Quote`)
			""",
			QUOTE,
		)

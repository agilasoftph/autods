# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Flag Vehicle Units whose ownership is still blank.

The statement sets ownership_ambiguous only. It does not set ownership or company,
and it does not read a site default company. A second run matches no rows.
"""

import frappe

from autods.vehicle_sales.vehicle_unit_ownership_rules import AMBIGUOUS_OWNERSHIP_UPDATE


def execute():
	if not frappe.db.table_exists("Vehicle Unit"):
		return
	for fieldname in ("ownership", "company", "ownership_ambiguous"):
		if not frappe.db.has_column("Vehicle Unit", fieldname):
			return
	frappe.db.sql(AMBIGUOUS_OWNERSHIP_UPDATE)

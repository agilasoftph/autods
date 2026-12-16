# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Read a Vehicle Receiving and report a purchase price mismatch.

This module does not insert, submit, cancel, or rewrite a receiving or a
vehicle cost. It does not fill a blank ownership.
"""

import frappe
from frappe import _

from autods.vehicle_sales.receiving_purchase_price_reconciliation import (
	reconcile_receiving_purchase_price,
)

_RECEIVING_FIELDS = (
	"name",
	"docstatus",
	"company",
	"vehicle_unit",
	"base_cost",
)
_UNIT_FIELDS = ("name", "ownership", "company", "purchase_price", "vehicle_receiving")


@frappe.whitelist()
def report_receiving_purchase_price(vehicle_receiving):
	"""Return the read-only purchase price comparison for one Vehicle Receiving."""
	name = (vehicle_receiving or "").strip()
	if not name:
		frappe.throw(_("Vehicle Receiving is required."))
	for doctype in ("Vehicle Receiving", "Vehicle Unit"):
		if not frappe.has_permission(doctype, "read"):
			frappe.throw(_("Not permitted to read {0}.").format(doctype), frappe.PermissionError)
	if not frappe.db.exists("Vehicle Receiving", name):
		frappe.throw(_("Vehicle Receiving {0} was not found.").format(name))
	receiving = frappe.db.get_value("Vehicle Receiving", name, list(_RECEIVING_FIELDS), as_dict=True)
	unit_name = (receiving.get("vehicle_unit") or "").strip()
	unit = {}
	if unit_name and frappe.db.exists("Vehicle Unit", unit_name):
		unit = frappe.db.get_value("Vehicle Unit", unit_name, list(_UNIT_FIELDS), as_dict=True) or {}
	return reconcile_receiving_purchase_price(
		{field: receiving.get(field) for field in _RECEIVING_FIELDS},
		{field: unit.get(field) for field in _UNIT_FIELDS},
	).as_dict()

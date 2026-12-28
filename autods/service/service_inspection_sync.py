# Copyright (c) 2025, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import frappe

from autods.service.estimate_inspection_link import (
	missing_inspection_rows,
	repair_order_to_store,
	sole_repair_order,
)
from autods.service.inspected_by_rules import resolve_inspected_by

SI_RO_FIELDS = ["name", "inspection_name", "status", "inspection_date", "inspected_by", "remarks"]
INSPECTED_BY_DOCTYPES = (
	"Service Inspection",
	"Repair Estimate Service Inspection",
	"Repair Order Service Inspection",
)


def map_si_status_to_ro(status):
	status = (status or "").strip()
	if status == "Draft":
		return "Pending"
	if status in ("Pending", "In Progress", "Completed", "Rejected"):
		return status
	return "Pending"


def map_user_to_employee(user):
	if not user:
		return None
	if frappe.db.exists("Employee", user):
		return user
	return frappe.db.get_value("Employee", {"user_id": user}, "name")


def employee_for_inspected_by(value, default_user=None):
	"""Return the Employee to store on Inspected By.

	A blank value uses ``default_user`` when that login has an Employee.
	A login with no Employee is not stored.
	"""
	current = (value or "").strip()
	employee_exists = bool(current and frappe.db.exists("Employee", current))
	employee_for_user = None
	if current and not employee_exists:
		employee_for_user = frappe.db.get_value("Employee", {"user_id": current}, "name")
	default_employee = map_user_to_employee(default_user) if default_user and not current else None
	return resolve_inspected_by(current, employee_exists, employee_for_user, default_employee)


def apply_inspected_by_employee(doc, default_user=None):
	doc.inspected_by = employee_for_inspected_by(getattr(doc, "inspected_by", None), default_user)


def map_quality_inspection_employees(doc):
	for row in doc.quality_inspections or []:
		apply_inspected_by_employee(row)
		_store_employee_on_linked_inspection(getattr(row, "quality_inspection", None))


def _store_employee_on_linked_inspection(inspection_name):
	"""Keep the linked Service Inspection on Employee so fetch_from stays valid."""
	name = (inspection_name or "").strip()
	if not name or not frappe.db.exists("Service Inspection", name):
		return
	current = frappe.db.get_value("Service Inspection", name, "inspected_by")
	mapped = employee_for_inspected_by(current)
	if (current or None) != mapped:
		frappe.db.set_value(
			"Service Inspection",
			name,
			"inspected_by",
			mapped,
			update_modified=False,
		)


def repair_stored_inspected_by():
	"""Rewrite stored Inspected By values that are login users."""
	for doctype in INSPECTED_BY_DOCTYPES:
		if not frappe.db.exists("DocType", doctype) or not frappe.db.has_table(doctype):
			continue
		for row in frappe.get_all(doctype, fields=["name", "inspected_by"]):
			mapped = employee_for_inspected_by(row.inspected_by)
			if (row.inspected_by or None) != mapped:
				frappe.db.set_value(
					doctype,
					row.name,
					"inspected_by",
					mapped,
					update_modified=False,
				)


@frappe.whitelist()
def get_inspected_by_employee(inspected_by=None):
	"""Return the Employee for a stored Inspected By value."""
	return employee_for_inspected_by(inspected_by)


def get_ro_row_values_from_si(si_doc):
	"""Map Service Inspection fields to Repair Order quality_inspections row values."""
	inspected_by = map_user_to_employee(getattr(si_doc, "inspected_by", None))
	return {
		"inspection_name": (si_doc.inspection_name or "").strip(),
		"quality_inspection": si_doc.name,
		"status": map_si_status_to_ro(si_doc.status),
		"inspection_date": si_doc.inspection_date,
		"inspected_by": inspected_by,
		"remarks": si_doc.remarks,
	}


def find_service_inspection(repair_order, inspection_name):
	if not repair_order or not inspection_name:
		return None
	inspection_name = (inspection_name or "").strip()
	if not inspection_name:
		return None
	si = frappe.db.get_value(
		"Service Inspection",
		{"repair_order": repair_order, "inspection_name": inspection_name},
		SI_RO_FIELDS,
		as_dict=True,
	)
	if not si:
		return None
	si.status = map_si_status_to_ro(si.status)
	si.inspected_by = map_user_to_employee(si.inspected_by)
	return si


def apply_si_to_ro_row(row, si):
	if not si:
		return
	row.quality_inspection = si.name
	row.status = map_si_status_to_ro(si.status)
	if si.inspection_date:
		row.inspection_date = si.inspection_date
	employee = map_user_to_employee(getattr(si, "inspected_by", None))
	if employee:
		row.inspected_by = employee
	if si.remarks:
		row.remarks = si.remarks


def sync_repair_order_inspection_links(repair_order_doc):
	"""Match quality_inspections rows to Service Inspection docs by inspection_name."""
	if not repair_order_doc.name or frappe.flags.in_service_inspection_ro_sync:
		return

	inspections = frappe.get_all(
		"Service Inspection",
		filters={"repair_order": repair_order_doc.name},
		fields=SI_RO_FIELDS,
	)
	by_name = {si.inspection_name: si for si in inspections if si.inspection_name}

	for row in repair_order_doc.quality_inspections or []:
		if not row.inspection_name:
			continue
		si = by_name.get(row.inspection_name)
		if si:
			apply_si_to_ro_row(row, si)


def link_service_inspection_to_repair_order(si_doc):
	"""Update or create the matching quality_inspections row on the Repair Order."""
	if frappe.flags.in_service_inspection_ro_sync:
		return
	if not si_doc.repair_order or not si_doc.inspection_name:
		return

	frappe.flags.in_service_inspection_ro_sync = True
	try:
		values = get_ro_row_values_from_si(si_doc)
		child = frappe.db.get_value(
			"Repair Order Service Inspection",
			{
				"parent": si_doc.repair_order,
				"parenttype": "Repair Order",
				"inspection_name": values["inspection_name"],
			},
			"name",
		)
		if child:
			frappe.db.set_value(
				"Repair Order Service Inspection",
				child,
				values,
				update_modified=False,
			)
		else:
			ro = frappe.get_doc("Repair Order", si_doc.repair_order)
			ro.append("quality_inspections", values)
			ro.flags.ignore_validate = True
			ro.save(ignore_permissions=True)
	finally:
		frappe.flags.in_service_inspection_ro_sync = False


def link_estimate_inspections_to_repair_order(estimate, repair_order):
	"""Point each estimate Service Inspection at the new Repair Order.

	The Repair Order name is written only when the inspection is blank or
	already names this order. An inspection on a different Repair Order stays.
	"""
	order_name = (repair_order or "").strip()
	if not order_name:
		return
	for row in getattr(estimate, "quality_inspections", None) or []:
		inspection_name = (getattr(row, "quality_inspection", None) or "").strip()
		if not inspection_name or not frappe.db.exists("Service Inspection", inspection_name):
			continue
		current = frappe.db.get_value("Service Inspection", inspection_name, "repair_order")
		stored = repair_order_to_store(current, order_name)
		if stored and (current or "").strip() != stored:
			frappe.db.set_value(
				"Service Inspection",
				inspection_name,
				"repair_order",
				stored,
				update_modified=False,
			)


def ensure_repair_order_inspection_rows(repair_order, estimate):
	"""Copy estimate inspection rows the draft Repair Order does not already have."""
	if not repair_order or int(getattr(repair_order, "docstatus", 0) or 0) != 0:
		return
	missing = missing_inspection_rows(
		getattr(estimate, "quality_inspections", None),
		getattr(repair_order, "quality_inspections", None),
	)
	if not missing:
		return
	for row in missing:
		repair_order.append(
			"quality_inspections",
			{
				"inspection_name": getattr(row, "inspection_name", None),
				"quality_inspection": getattr(row, "quality_inspection", None),
				"status": getattr(row, "status", None),
				"inspection_date": getattr(row, "inspection_date", None),
				"inspected_by": getattr(row, "inspected_by", None),
				"remarks": getattr(row, "remarks", None),
			},
		)
	repair_order.flags.ignore_validate = True
	repair_order.save(ignore_permissions=True)


def repair_estimate_inspection_links():
	"""Link Service Inspections already copied onto a Repair Order.

	A draft Repair Order that names a Repair Estimate also receives any
	estimate inspection rows it does not already have. A submitted Repair
	Order is not rewritten. An inspection named on two Repair Orders is left
	blank.
	"""
	if not frappe.db.exists("DocType", "Repair Order") or not frappe.db.has_table("Repair Order"):
		return
	orders = frappe.get_all(
		"Repair Order",
		filters={"repair_estimate": ["is", "set"], "docstatus": ["<", 2]},
		fields=["name", "repair_estimate", "docstatus"],
	)
	claimed = {}
	for order in orders:
		estimate_name = (order.repair_estimate or "").strip()
		if not estimate_name or not frappe.db.exists("Repair Estimate", estimate_name):
			continue
		estimate = frappe.get_doc("Repair Estimate", estimate_name)
		repair_order = frappe.get_doc("Repair Order", order.name)
		if int(order.docstatus or 0) == 0:
			ensure_repair_order_inspection_rows(repair_order, estimate)
			repair_order.reload()
		for row in repair_order.quality_inspections or []:
			inspection_name = (row.quality_inspection or "").strip()
			if inspection_name:
				claimed.setdefault(inspection_name, []).append(repair_order.name)
		for row in estimate.quality_inspections or []:
			inspection_name = (row.quality_inspection or "").strip()
			if inspection_name:
				claimed.setdefault(inspection_name, []).append(repair_order.name)

	for inspection_name, order_names in claimed.items():
		if not frappe.db.exists("Service Inspection", inspection_name):
			continue
		target = sole_repair_order(order_names)
		if not target:
			continue
		current = frappe.db.get_value("Service Inspection", inspection_name, "repair_order")
		stored = repair_order_to_store(current, target)
		if stored and (current or "").strip() != stored:
			frappe.db.set_value(
				"Service Inspection",
				inspection_name,
				"repair_order",
				stored,
				update_modified=False,
			)

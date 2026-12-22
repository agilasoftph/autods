# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Remove Spareparts Request. Workshop parts demand stays on Material Request."""

import frappe
from frappe.utils.data import getdate, nowdate


SKIP_STATUSES = frozenset({"Cancelled", "Rejected"})


def execute():
	_copy_open_requests_to_material_request()
	_delete_spareparts_request_link()
	for name in ("Spareparts Request Item", "Spareparts Request"):
		if frappe.db.exists("DocType", name):
			frappe.delete_doc("DocType", name, force=True, ignore_on_trash=True)
	frappe.clear_cache()


def _copy_open_requests_to_material_request():
	if not frappe.db.table_exists("Spareparts Request"):
		return
	if not frappe.db.table_exists("Spareparts Request Item"):
		return
	if not frappe.db.exists("DocType", "Material Request"):
		return

	has_job_card = frappe.get_meta("Material Request").has_field("job_card")
	has_repair_order = frappe.get_meta("Material Request").has_field("repair_order")
	has_spareparts_request = frappe.get_meta("Material Request").has_field("spareparts_request")

	for row in frappe.get_all(
		"Spareparts Request",
		fields=["name", "job_card", "repair_order", "company", "status"],
	):
		status = (row.status or "").strip()
		if status in SKIP_STATUSES:
			continue
		if has_spareparts_request and frappe.db.exists(
			"Material Request", {"spareparts_request": row.name}
		):
			continue
		job_card = (row.job_card or "").strip()
		if has_job_card and job_card and frappe.db.exists("Material Request", {"job_card": job_card}):
			continue
		items = frappe.get_all(
			"Spareparts Request Item",
			filters={"parent": row.name, "parenttype": "Spareparts Request"},
			fields=["item_code", "qty", "uom", "warehouse"],
			order_by="idx asc",
		)
		if not items:
			continue
		_insert_material_request(row, items, has_job_card, has_repair_order, has_spareparts_request)


def _insert_material_request(row, items, has_job_card, has_repair_order, has_spareparts_request):
	material_request = frappe.new_doc("Material Request")
	material_request.material_request_type = "Material Issue"
	material_request.schedule_date = getdate(nowdate())
	company = (row.company or "").strip() or _linked_company(row)
	if company:
		material_request.company = company
	if has_job_card and row.job_card:
		material_request.job_card = row.job_card
	if has_repair_order and row.repair_order:
		material_request.repair_order = row.repair_order
	if has_spareparts_request:
		material_request.spareparts_request = row.name
	for item in items:
		item_code = (item.item_code or "").strip()
		if not item_code:
			continue
		uom = item.uom or frappe.db.get_value("Item", item_code, "stock_uom")
		material_request.append(
			"items",
			{
				"item_code": item_code,
				"qty": item.qty or 1,
				"uom": uom,
				"warehouse": item.warehouse,
				"schedule_date": material_request.schedule_date,
			},
		)
	if not material_request.items:
		return
	material_request.insert(ignore_permissions=True)


def _linked_company(row):
	repair_order = (row.repair_order or "").strip()
	if repair_order:
		company = frappe.db.get_value("Repair Order", repair_order, "company")
		if isinstance(company, str) and company.strip():
			return company.strip()
	job_card = (row.job_card or "").strip()
	if job_card:
		company = frappe.db.get_value("Job Card", job_card, "company")
		if isinstance(company, str) and company.strip():
			return company.strip()
	return None


def _delete_spareparts_request_link():
	custom = frappe.db.exists(
		"Custom Field", {"dt": "Material Request", "fieldname": "spareparts_request"}
	)
	if custom:
		frappe.delete_doc("Custom Field", custom, force=True, ignore_on_trash=True)

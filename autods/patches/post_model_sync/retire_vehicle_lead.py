# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Copy leftover Vehicle Lead rows onto ERPNext Lead and retire the extra list.

Vehicle Lead is not an AutoDS DocType. A site that still has that record
keeps the inquiry on Lead. The Vehicle Lead DocType is deleted only when
AutoDS owns it or it is a custom DocType. Another app's Vehicle Lead stays
on disk after the copy, so that app can remove it.
"""

from __future__ import annotations

import frappe

from autods.crm.vehicle_lead_retirement import (
	lead_values_from_vehicle_lead,
	linked_crm_lead_name,
	linked_lead_name,
)

VEHICLE_LEAD = "Vehicle Lead"
DESK_DOCTYPES = (
	"Workspace Link",
	"Workspace Shortcut",
	"Workspace Sidebar Item",
	"Sidebar Item",
	"Desktop Icon",
)


def execute():
	_remove_desk_links()
	if not frappe.db.exists("DocType", VEHICLE_LEAD):
		return

	copied = _copy_vehicle_leads_to_lead()
	if not copied:
		return

	if _autods_may_delete_vehicle_lead():
		frappe.delete_doc("DocType", VEHICLE_LEAD, force=True, ignore_on_trash=True)
		frappe.clear_cache(doctype=VEHICLE_LEAD)


def _copy_vehicle_leads_to_lead():
	meta = frappe.get_meta(VEHICLE_LEAD)
	fieldnames = ["name"] + [df.fieldname for df in meta.fields if df.fieldname]
	rows = frappe.get_all(VEHICLE_LEAD, fields=fieldnames)
	failed = False
	for row in rows:
		try:
			_ensure_lead_for_vehicle_lead(row)
		except Exception:
			failed = True
			frappe.log_error(
				title="Retire Vehicle Lead",
				message=frappe.get_traceback(),
			)
	return not failed


def _ensure_lead_for_vehicle_lead(row):
	existing = _existing_lead_name(row)
	if existing:
		return existing

	values = lead_values_from_vehicle_lead(row)
	crm_lead = _crm_lead_row(row)
	if crm_lead:
		values = lead_values_from_vehicle_lead({**crm_lead, **dict(row)}) or values
	if not values:
		frappe.throw(f"Vehicle Lead {row.get('name')} has no name to copy onto Lead")

	if values.get("customer") and not frappe.db.exists("Customer", values["customer"]):
		values.pop("customer")
	if values.get("source") and frappe.db.exists("DocType", "Lead Source"):
		if not frappe.db.exists("Lead Source", values["source"]):
			values.pop("source")

	lead = frappe.get_doc(values)
	lead.flags.ignore_permissions = True
	lead.insert()
	return lead.name


def _existing_lead_name(row):
	linked = linked_lead_name(row)
	if linked and frappe.db.exists("Lead", linked):
		return linked

	crm_lead = _crm_lead_row(row)
	email = (row.get("email_id") or row.get("email") or (crm_lead or {}).get("email_id") or "").strip()
	phone = (
		row.get("phone")
		or row.get("mobile_no")
		or row.get("mobile")
		or (crm_lead or {}).get("mobile_no")
		or ""
	).strip()
	if email:
		found = frappe.db.get_value("Lead", {"email_id": email}, "name")
		if found:
			return found
	if phone:
		found = frappe.db.get_value("Lead", {"mobile_no": phone}, "name")
		if found:
			return found
	return None


def _crm_lead_row(row):
	name = linked_crm_lead_name(row)
	if not name or not frappe.db.exists("DocType", "CRM Lead"):
		return None
	if not frappe.db.exists("CRM Lead", name):
		return None
	wanted = ("lead_name", "first_name", "last_name", "email_id", "mobile_no", "phone", "source", "status")
	available = {df.fieldname for df in frappe.get_meta("CRM Lead").fields}
	fields = [fieldname for fieldname in wanted if fieldname in available]
	if not fields:
		return None
	return frappe.db.get_value("CRM Lead", name, fields, as_dict=True)


def _autods_may_delete_vehicle_lead():
	custom = frappe.db.get_value("DocType", VEHICLE_LEAD, "custom")
	if custom:
		return True
	module = frappe.db.get_value("DocType", VEHICLE_LEAD, "module")
	if not module:
		return False
	app_name = frappe.db.get_value("Module Def", module, "app_name")
	return app_name == "autods"


def _remove_desk_links():
	for doctype in DESK_DOCTYPES:
		if not frappe.db.exists("DocType", doctype):
			continue
		filters = {"link_to": VEHICLE_LEAD}
		if doctype == "Desktop Icon":
			filters = {"link_to": VEHICLE_LEAD}
		for name in frappe.get_all(doctype, filters=filters, pluck="name"):
			frappe.delete_doc(doctype, name, force=True, ignore_missing=True)
	frappe.clear_cache()

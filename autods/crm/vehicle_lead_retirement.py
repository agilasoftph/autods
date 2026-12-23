# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Map a leftover Vehicle Lead row onto ERPNext Lead.

Vehicle Lead is not an AutoDS DocType. Sites that still have that record
copy name, phone, email, customer, source, and stage onto Lead.
"""

from __future__ import annotations

NAME_FIELDS = ("lead_name", "full_name", "customer_name", "title", "first_name")
PHONE_FIELDS = ("phone", "mobile_no", "mobile", "phone_no", "contact_mobile")
EMAIL_FIELDS = ("email_id", "email", "contact_email")
STAGE_FIELDS = ("stage", "status")
SOURCE_FIELDS = ("source", "lead_source")
CUSTOMER_FIELDS = ("customer",)
LEAD_LINK_FIELDS = ("lead", "erpnext_lead")
CRM_LEAD_LINK_FIELDS = ("crm_lead",)

STAGE_TO_LEAD_STATUS = {
	"new": "Lead",
	"contacted": "Open",
	"open": "Open",
	"replied": "Replied",
	"opportunity": "Opportunity",
	"quotation": "Quotation",
	"lost quotation": "Lost Quotation",
	"interested": "Interested",
	"converted": "Converted",
	"do not contact": "Do Not Contact",
}


def first_value(row, fieldnames):
	"""Return the first non-empty value for the given field names."""
	if row is None:
		return ""
	getter = row.get if hasattr(row, "get") else lambda key, default=None: getattr(row, key, default)
	for fieldname in fieldnames:
		value = getter(fieldname)
		if value is None:
			continue
		text = str(value).strip()
		if text:
			return text
	return ""


def lead_status_from_stage(stage):
	"""Map a Vehicle Lead stage onto an ERPNext Lead status."""
	key = (stage or "").strip().lower()
	return STAGE_TO_LEAD_STATUS.get(key, "Lead")


def lead_values_from_vehicle_lead(row):
	"""Build Lead field values from a Vehicle Lead row.

	Returns None when the row has no usable name.
	"""
	lead_name = first_value(row, NAME_FIELDS)
	if not lead_name:
		return None

	first_name = first_value(row, ("first_name",)) or lead_name.split()[0]
	values = {
		"doctype": "Lead",
		"lead_name": lead_name,
		"first_name": first_name,
		"status": lead_status_from_stage(first_value(row, STAGE_FIELDS)),
	}

	last_name = first_value(row, ("last_name",))
	if last_name:
		values["last_name"] = last_name

	phone = first_value(row, PHONE_FIELDS)
	if phone:
		values["mobile_no"] = phone

	email = first_value(row, EMAIL_FIELDS)
	if email:
		values["email_id"] = email

	source = first_value(row, SOURCE_FIELDS)
	if source:
		values["source"] = source

	customer = first_value(row, CUSTOMER_FIELDS)
	if customer:
		values["customer"] = customer

	return values


def linked_lead_name(row):
	"""Return a linked ERPNext Lead name when the Vehicle Lead row stores one."""
	return first_value(row, LEAD_LINK_FIELDS)


def linked_crm_lead_name(row):
	"""Return a linked CRM Lead name when the Vehicle Lead row stores one."""
	return first_value(row, CRM_LEAD_LINK_FIELDS)

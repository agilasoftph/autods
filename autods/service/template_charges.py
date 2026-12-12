# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Map Service Template charge rows onto Repair Order / Repair Estimate charges."""

import frappe
from frappe import _

TEMPLATE_CHARGE_FIELDS = (
	"service_item_type",
	"item",
	"item_name",
	"service_type",
	"description",
	"service_row",
	"standard_hours",
	"qty",
	"uom",
	"rate",
	"amount",
	"bill_type",
	"bill_to",
	"item_type",
	"warehouse",
	"color_code",
	"paint_type",
)


def charge_row_from_template(row, template_name, extra=None):
	"""Build a charges child row dict from a Service Template Charges row."""
	data = {"service_template": template_name}
	for field in TEMPLATE_CHARGE_FIELDS:
		val = row.get(field) if isinstance(row, dict) else getattr(row, field, None)
		if val is not None and val != "":
			data[field] = val
	if extra:
		data.update(extra)
	return data


def apply_template_terms(doc, template):
	"""Copy Terms and Conditions link and details from a Service Template."""
	terms = getattr(template, "terms_and_conditions", None)
	doc.terms_and_conditions = terms
	if terms:
		doc.tc_notes = (
			frappe.db.get_value("Terms and Conditions", terms, "terms")
			or getattr(template, "tc_notes", None)
		)
	else:
		doc.tc_notes = getattr(template, "tc_notes", None)


def authorize_template_apply(doc, service_template):
	"""Check write on a saved doc and read on the template. Return (template, authorized name)."""
	if not service_template:
		frappe.throw(_("Please select a Service Template"))
	if doc.name:
		doc.check_permission("write")
	try:
		template = frappe.get_doc("Service Template", service_template)
	except frappe.DoesNotExistError:
		frappe.throw(_("Service Template {0} not found").format(frappe.bold(service_template)))
	template.check_permission("read")
	return template, doc.name


def assert_template_apply_target(doc, authorized_name):
	"""Refuse to save when the document is no longer the one that was authorized."""
	if doc.name != authorized_name:
		frappe.throw(_("Document changed after the permission check"), frappe.PermissionError)


def load_template_apply_target(doctype, requested_doctype=None, name=None, doc=None):
	"""Return the one document a whitelisted template apply acts on, pinned to doctype."""
	if requested_doctype and requested_doctype != doctype:
		frappe.throw(_("This method only applies to {0}").format(doctype), frappe.PermissionError)

	if isinstance(doc, str):
		try:
			doc = frappe.parse_json(doc)
		except Exception:
			frappe.throw(_("Invalid document format"))
	if doc and not isinstance(doc, dict):
		frappe.throw(_("Invalid document format"))

	payload_name = (doc or {}).get("name")
	if name and payload_name and payload_name != name:
		frappe.throw(_("Document name does not match the request"), frappe.PermissionError)

	target_name = name or payload_name
	if target_name:
		return frappe.get_doc(doctype, target_name)
	if doc:
		new_doc = frappe.new_doc(doctype)
		new_doc.update({key: value for key, value in doc.items() if key not in ("doctype", "name")})
		return new_doc
	frappe.throw(_("{0} document is required").format(doctype))

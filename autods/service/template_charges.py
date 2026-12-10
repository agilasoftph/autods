# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Map Service Template charge rows onto Repair Order / Repair Estimate charges."""

import frappe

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
	"""Return the Service Template to copy after checking the caller may change ``doc`` and read it.

	Callers must copy from the returned document and save ``doc`` itself, not reload either by name.
	"""
	from frappe import _

	if not service_template:
		frappe.throw(_("Please select a Service Template"))
	is_new = bool(doc.get("__islocal")) or not doc.name
	doc.check_permission("create" if is_new else "write")
	if int(doc.docstatus or 0) != 0:
		frappe.throw(_("A Service Template can only be loaded on a draft {0}.").format(_(doc.doctype)))
	try:
		template = frappe.get_doc("Service Template", service_template)
	except frappe.DoesNotExistError:
		frappe.throw(_("Service Template {0} not found").format(frappe.bold(service_template)))
	template.check_permission("read")
	return template


def load_template_target(expected_doctype, doctype=None, name=None, doc=None):
	"""Resolve the single document a whitelisted template loader may change."""
	from frappe import _

	doctype = doctype or frappe.form_dict.get("doctype") or expected_doctype
	if doctype != expected_doctype:
		frappe.throw(
			_("This Service Template loader only applies to {0}.").format(_(expected_doctype)),
			frappe.PermissionError,
		)
	name = name or frappe.form_dict.get("name")
	if not doc:
		doc = frappe.form_dict.get("doc")
	if isinstance(doc, str):
		try:
			doc = frappe.parse_json(doc)
		except Exception:
			frappe.throw(_("Invalid document format"))
	if doc and not isinstance(doc, dict):
		frappe.throw(_("Invalid document format"))

	payload = doc or {}
	if payload.get("__islocal") or (payload and not payload.get("name") and not name):
		new_doc = frappe.new_doc(expected_doctype)
		new_doc.update({k: v for k, v in payload.items() if k not in ("doctype", "name", "docstatus")})
		return new_doc

	doc_name = payload.get("name")
	if name and doc_name and name != doc_name:
		frappe.throw(_("The document name does not match the document sent."))
	target = name or doc_name
	if not target:
		frappe.throw(_("{0} document is required").format(_(expected_doctype)))
	return frappe.get_doc(expected_doctype, target)

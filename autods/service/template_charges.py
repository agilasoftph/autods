# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Map Service Template charge rows onto Repair Order / Repair Estimate charges."""

import frappe
from frappe import _

from autods.service.template_warehouse_rules import (
	TemplateWarehouseError,
	check_charge_warehouses,
	resolve_template_warehouse,
)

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


def charge_row_from_template(
	row, template_name, extra=None, company=None, warehouse_state=None, notices=None
):
	"""Build a charges child row dict from a Service Template Charges row.

	company is the Repair Estimate or Repair Order company. warehouse_state is
	(warehouse_company, disabled, is_group) for the row warehouse. The warehouse
	is kept only when it is an enabled leaf of company.
	"""
	data = {"service_template": template_name}
	for field in TEMPLATE_CHARGE_FIELDS:
		val = row.get(field) if isinstance(row, dict) else getattr(row, field, None)
		if val is not None and val != "":
			data[field] = val
	if extra:
		data.update(extra)
	_keep_template_warehouse(data, company, warehouse_state, notices)
	return data


def template_charge_rows(template, company):
	"""Map template charges for the destination company.

	An incompatible warehouse is omitted. Notices name that warehouse and the company.
	"""
	notices = []
	mapped = []
	template_name = getattr(template, "name", None)
	if not template_name and isinstance(template, dict):
		template_name = template.get("name")
	charges = getattr(template, "charges", None)
	if charges is None and isinstance(template, dict):
		charges = template.get("charges")
	for row in charges or []:
		raw = row.as_dict() if hasattr(row, "as_dict") else row
		warehouse = raw.get("warehouse") if isinstance(raw, dict) else getattr(row, "warehouse", None)
		charge_row = charge_row_from_template(
			raw,
			template_name,
			company=company,
			warehouse_state=warehouse_state(warehouse),
			notices=notices,
		)
		tax = getattr(row, "item_tax_template", None)
		if not tax and isinstance(raw, dict):
			tax = raw.get("item_tax_template")
		if tax:
			charge_row["item_tax_template"] = tax
		mapped.append(charge_row)
	return mapped, notices


def warehouse_state(warehouse):
	"""Return (company, disabled, is_group) for a Warehouse. None when the name is blank."""
	name = warehouse.strip() if isinstance(warehouse, str) else ""
	if not name:
		return None
	row = frappe.db.get_value("Warehouse", name, ["company", "disabled", "is_group"], as_dict=True)
	if not row:
		return (None, 0, 0)
	return (row.company, row.disabled, row.is_group)


def validate_document_warehouses(company, charge_rows):
	"""Reject a saved charge warehouse that is not an enabled leaf of company."""
	states = []
	for row in charge_rows or []:
		warehouse = getattr(row, "warehouse", None)
		if not isinstance(warehouse, str) or not warehouse.strip():
			if isinstance(row, dict):
				warehouse = row.get("warehouse")
		if not isinstance(warehouse, str) or not warehouse.strip():
			continue
		state = warehouse_state(warehouse)
		owner, disabled, is_group = state if state else (None, 0, 0)
		states.append((warehouse, owner, disabled, is_group))
	try:
		check_charge_warehouses(company, states)
	except TemplateWarehouseError as exc:
		frappe.throw(_(str(exc)))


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


def _keep_template_warehouse(data, company, warehouse_state_value, notices):
	warehouse = data.get("warehouse")
	if not isinstance(warehouse, str) or not warehouse.strip():
		return
	if warehouse_state_value is None:
		owner, disabled, is_group = None, 0, 0
	else:
		owner, disabled, is_group = warehouse_state_value
	kept, message = resolve_template_warehouse(company, warehouse, owner, disabled, is_group)
	if kept:
		data["warehouse"] = kept
	else:
		data.pop("warehouse", None)
	if message and notices is not None and message not in notices:
		notices.append(message)

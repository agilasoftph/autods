# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Pre-Delivery Inspection follows ADR-047 and ADR-115.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``pre_delivery_inspection_rules``, which does not import Frappe. A bench
that has already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.pre_delivery_inspection_rules import (
	DRAFT,
	SUBMITTED,
	PreDeliveryInspectionError,
	checklist_rows_from_items,
	evaluate_checklist,
	evaluate_pre_delivery_inspection,
	missing_checklist_rows,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
INSPECTION_JSON = VEHICLE_SALES / "doctype" / "pre_delivery_inspection" / "pre_delivery_inspection.json"
INSPECTION_PY = VEHICLE_SALES / "doctype" / "pre_delivery_inspection" / "pre_delivery_inspection.py"
INSPECTION_JS = VEHICLE_SALES / "doctype" / "pre_delivery_inspection" / "pre_delivery_inspection.js"
CHECKLIST_JSON = (
	VEHICLE_SALES / "doctype" / "pre_delivery_inspection_checklist" / "pre_delivery_inspection_checklist.json"
)
ITEM_JSON = VEHICLE_SALES / "doctype" / "delivery_checklist_item" / "delivery_checklist_item.json"
RULES_PY = VEHICLE_SALES / "pre_delivery_inspection_rules.py"
DELIVERY_JSON = VEHICLE_SALES / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.json"
MODULES_TXT = APP / "modules.txt"
HOOKS_PY = APP / "hooks.py"
WORKSPACE = VEHICLE_SALES / "workspace" / "vehicle_sales" / "vehicle_sales.json"
SERVICE_WORKSPACE = APP / "service" / "workspace" / "service" / "service.json"

FORBIDDEN_FIELDS = (
	"discount_amount",
	"additional_discount_percentage",
	"sales_invoice",
	"amount",
	"fee",
	"incentive",
	"holdback",
	"premium",
	"amortization",
	"odometer_reading",
	"delivery_checklist",
	"gate_pass",
	"plate_no",
	"chassis_number",
	"engine_number",
	"code",
)

CONTROLLER_BANNED = (
	"session",
	"frappe.whitelist",
	"frappe.db.set_value",
	".save(",
	"insert(",
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Stock Entry",
	"Vehicle Cost Ledger",
)


def _meta():
	return json.loads(INSPECTION_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _inspection(**overrides):
	values = {
		"vehicle_sales_order": "O-1",
		"order_found": True,
		"order_docstatus": 1,
		"order_customer_name": "Ada",
		"order_vehicle_unit": "UNIT-1",
		"unit_found": True,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_pre_delivery_inspection(**values)


class TestPreDeliveryInspectionDocument(unittest.TestCase):
	def test_doctype_is_a_vehicle_sales_inspection(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Pre-Delivery Inspection")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "PDI-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_047_and_adr_115_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_sales_order",
				"customer_name",
				"vehicle_unit",
				"column_break_status",
				"status",
				"checklist_section",
				"inspection_checklist",
				"connections_tab",
			],
		)

	def test_order_is_required_and_party_is_read_only(self):
		meta = _meta()
		order = _field(meta, "vehicle_sales_order")
		self.assertEqual(order["fieldtype"], "Link")
		self.assertEqual(order["options"], "Vehicle Sales Order")
		self.assertEqual(order["reqd"], 1)
		self.assertEqual(order.get("in_list_view"), 1)
		self.assertEqual(order.get("in_standard_filter"), 1)
		customer = _field(meta, "customer_name")
		unit = _field(meta, "vehicle_unit")
		self.assertEqual(customer["fieldtype"], "Data")
		self.assertEqual(customer["label"], "Customer Name")
		self.assertEqual(unit["options"], "Vehicle Unit")
		for field in (customer, unit):
			self.assertEqual(field.get("read_only"), 1)
			self.assertFalse(field.get("reqd"))
			self.assertNotIn("fetch_from", field)
			self.assertNotIn("allow_on_submit", field)
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))

	def test_checklist_table_names_the_inspection_row(self):
		meta = _meta()
		section = _field(meta, "checklist_section")
		self.assertEqual(section["fieldtype"], "Section Break")
		self.assertEqual(section["label"], "Checklist")
		table = _field(meta, "inspection_checklist")
		self.assertEqual(table["fieldtype"], "Table")
		self.assertEqual(table["label"], "Checklist")
		self.assertEqual(table["options"], "Pre-Delivery Inspection Checklist")
		self.assertFalse(table.get("reqd"))
		child = json.loads(CHECKLIST_JSON.read_text(encoding="utf-8"))
		self.assertEqual(child["name"], "Pre-Delivery Inspection Checklist")
		self.assertTrue(child.get("istable"))
		self.assertEqual(child["module"], "Vehicle Sales")
		self.assertEqual(
			child["field_order"],
			["checklist_item", "description", "checked", "remarks"],
		)
		item = next(field for field in child["fields"] if field["fieldname"] == "checklist_item")
		self.assertEqual(item["fieldtype"], "Link")
		self.assertEqual(item["options"], "Delivery Checklist Item")
		self.assertEqual(item.get("reqd"), 1)
		description = next(field for field in child["fields"] if field["fieldname"] == "description")
		self.assertEqual(description.get("fetch_from"), "checklist_item.description")
		self.assertEqual(description.get("read_only"), 1)
		checked = next(field for field in child["fields"] if field["fieldname"] == "checked")
		self.assertEqual(checked["fieldtype"], "Check")

	def test_money_stays_off_and_delivery_checklist_stays_on_the_note(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Sales Order", "Vehicle Unit"})
		delivery = json.loads(DELIVERY_JSON.read_text(encoding="utf-8"))
		delivery_names = {field["fieldname"] for field in delivery["fields"]}
		self.assertIn("delivery_checklist", delivery_names)
		self.assertIn("odometer_reading", delivery_names)
		self.assertIn("gate_pass", delivery_names)

	def test_sales_user_can_read_delivery_checklist_item(self):
		item = json.loads(ITEM_JSON.read_text(encoding="utf-8"))
		by_role = {row["role"]: row for row in item["permissions"]}
		self.assertEqual(by_role["System Manager"]["write"], 1)
		self.assertEqual(by_role["Sales User"]["read"], 1)
		self.assertFalse(by_role["Sales User"].get("write"))
		self.assertFalse(by_role["Sales User"].get("create"))
		self.assertFalse(by_role["Sales User"].get("delete"))

	def test_controller_copies_the_party_and_fills_an_empty_checklist(self):
		source = INSPECTION_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_pre_delivery_inspection", source)
		self.assertIn("evaluate_checklist", source)
		self.assertIn("checklist_rows_from_items", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.customer_name = decision.customer_name", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn("frappe.get_list", source)
		self.assertIn("Delivery Checklist Item", source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.customer_name", cancel_body)
		self.assertNotIn("self.vehicle_unit", cancel_body)
		self.assertNotIn("inspection_checklist", cancel_body)
		for word in CONTROLLER_BANNED:
			self.assertNotIn(word, source)

	def test_permissions_are_system_manager_and_sales_user(self):
		rows = _meta()["permissions"]
		self.assertEqual([row["role"] for row in rows], ["System Manager", "Sales User"])
		for row in rows:
			for key in ("read", "write", "create", "submit", "cancel", "amend"):
				self.assertEqual(row[key], 1)
			self.assertNotIn("if_owner", row)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Sales User"].get("delete"))

	def test_no_new_module_hook_or_service_shortcut(self):
		modules = [
			line.strip() for line in MODULES_TXT.read_text(encoding="utf-8").splitlines() if line.strip()
		]
		self.assertEqual(
			modules,
			["AutoDS", "Vehicle Sales", "Service", "Spareparts", "Sales and Pricing", "Principal Management"],
		)
		self.assertNotIn("Pre-Delivery Inspection", HOOKS_PY.read_text(encoding="utf-8"))
		self.assertFalse((APP / "desktop_icon" / "pre_delivery_inspection.json").exists())
		self.assertNotIn("Pre-Delivery Inspection", SERVICE_WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_beside_discount_approval(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		inspection_at = labels.index("Pre-Delivery Inspection")
		self.assertEqual(labels[inspection_at - 1], "Discount Approval")
		added = workspace["shortcuts"][inspection_at]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Pre-Delivery Inspection")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc7")
		self.assertEqual(ids[added_at - 1], "vs_sc6")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Pre-Delivery Inspection")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["vs_sc6"]["data"]["col"], 4)
		self.assertEqual(by_id["vs_sc6"]["data"]["shortcut_name"], "Discount Approval")
		self.assertEqual([by_id[key]["data"]["col"] for key in ("vs_sc4", "vs_sc5")], [6, 6])
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_form_script_copies_the_party_and_loads_the_checklist(self):
		script = INSPECTION_JS.read_text(encoding="utf-8")
		for snippet in (
			"frappe.db.get_value",
			"set_value",
			"vehicle_sales_order",
			"customer_name",
			"vehicle_unit",
			"frm.doc.vehicle_sales_order",
			"Delivery Checklist Item",
			"inspection_checklist",
			"Load Checklist",
			"add_child",
		):
			self.assertIn(snippet, script)
		self.assertIn('frm.set_value("customer_name", "")', script)
		self.assertIn('frm.set_value("vehicle_unit", "")', script)
		for banned in ("frm.save", "frappe.call", "whitelist", "session"):
			self.assertNotIn(banned, script)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestPreDeliveryInspectionRules(unittest.TestCase):
	def test_submitted_order_copies_the_party_and_stays_draft(self):
		decision = _inspection()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_draft_order_is_allowed(self):
		decision = _inspection(order_docstatus=0)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_blank_customer_name_stays_blank(self):
		for customer_name in (None, "", " "):
			decision = _inspection(order_customer_name=customer_name)
			self.assertEqual(decision.customer_name, "")
			self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_whitespace_order_is_required(self):
		for order in ("", "  ", None):
			with self.assertRaises(PreDeliveryInspectionError) as raised:
				_inspection(vehicle_sales_order=order, order_found=False, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order is required.")

	def test_missing_order_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			_inspection(order_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order was not found.")

	def test_cancelled_order_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			_inspection(order_docstatus=2)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order is cancelled.")

	def test_order_without_a_unit_raises(self):
		for unit in ("", "  ", None):
			with self.assertRaises(PreDeliveryInspectionError) as raised:
				_inspection(order_vehicle_unit=unit, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order has no Vehicle Unit.")

	def test_missing_unit_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			_inspection(order_vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_inspection(status="").status, DRAFT)
		self.assertEqual(_inspection(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			_inspection(status=SUBMITTED)
		self.assertEqual(
			str(raised.exception), "A draft Pre-Delivery Inspection stays Draft until it is submitted."
		)

	def test_submitting_returns_submitted(self):
		decision = _inspection(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_inspection(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_party(self):
		decision = _inspection(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestPreDeliveryInspectionChecklistRules(unittest.TestCase):
	def test_masters_become_unchecked_rows(self):
		rows = checklist_rows_from_items(
			[
				{"name": "LIGHTS", "description": "Lights"},
				{"name": "SPARE", "description": "Spare tire"},
			]
		)
		self.assertEqual([row.checklist_item for row in rows], ["LIGHTS", "SPARE"])
		self.assertEqual(rows[0].description, "Lights")
		self.assertEqual(rows[0].checked, 0)
		self.assertEqual(rows[1].remarks, "")

	def test_blank_and_duplicate_masters_are_skipped(self):
		rows = checklist_rows_from_items(
			[
				{"name": "LIGHTS", "description": "Lights"},
				{"name": " ", "description": "Blank"},
				{"name": "LIGHTS", "description": "Again"},
			]
		)
		self.assertEqual([row.checklist_item for row in rows], ["LIGHTS"])

	def test_missing_rows_are_the_masters_not_already_present(self):
		rows = missing_checklist_rows(
			["LIGHTS"],
			[
				{"name": "LIGHTS", "description": "Lights"},
				{"name": "SPARE", "description": "Spare tire"},
			],
		)
		self.assertEqual([row.checklist_item for row in rows], ["SPARE"])

	def test_saved_rows_keep_the_tick_and_remarks(self):
		rows = evaluate_checklist(
			[
				{
					"checklist_item": " LIGHTS ",
					"description": " Lights ",
					"checked": 1,
					"remarks": " OK ",
				}
			],
			["LIGHTS"],
		)
		self.assertEqual(rows[0].checklist_item, "LIGHTS")
		self.assertEqual(rows[0].description, "Lights")
		self.assertEqual(rows[0].checked, 1)
		self.assertEqual(rows[0].remarks, "OK")

	def test_blank_item_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			evaluate_checklist([{"checklist_item": " "}], ["LIGHTS"])
		self.assertEqual(str(raised.exception), "Checklist Item is required.")

	def test_missing_item_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			evaluate_checklist([{"checklist_item": "MISSING"}], ["LIGHTS"])
		self.assertEqual(str(raised.exception), "Delivery Checklist Item was not found.")

	def test_duplicate_item_raises(self):
		with self.assertRaises(PreDeliveryInspectionError) as raised:
			evaluate_checklist(
				[{"checklist_item": "LIGHTS"}, {"checklist_item": "LIGHTS"}],
				["LIGHTS"],
			)
		self.assertEqual(str(raised.exception), "Checklist Item is already on this inspection.")

	def test_empty_checklist_is_allowed(self):
		self.assertEqual(evaluate_checklist([], []), [])
		self.assertEqual(evaluate_checklist(None, None), [])

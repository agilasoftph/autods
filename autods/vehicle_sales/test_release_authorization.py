# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Release Authorization follows ADR-048.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``release_authorization_rules``, which does not import Frappe. A bench
that has already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.release_authorization_rules import (
	DRAFT,
	SUBMITTED,
	ReleaseAuthorizationError,
	evaluate_release_authorization,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
AUTHORIZATION_JSON = VEHICLE_SALES / "doctype" / "release_authorization" / "release_authorization.json"
AUTHORIZATION_PY = VEHICLE_SALES / "doctype" / "release_authorization" / "release_authorization.py"
AUTHORIZATION_JS = VEHICLE_SALES / "doctype" / "release_authorization" / "release_authorization.js"
RULES_PY = VEHICLE_SALES / "release_authorization_rules.py"
DELIVERY_JSON = VEHICLE_SALES / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.json"
CHECKLIST_JSON = VEHICLE_SALES / "doctype" / "vehicle_delivery_checklist" / "vehicle_delivery_checklist.json"
REGISTRATION_JSON = VEHICLE_SALES / "doctype" / "registration" / "registration.json"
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
	"released_on",
	"released_by",
	"paper_release_date",
	"vehicle_delivery_note",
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
	"Vehicle Delivery Note",
)


def _meta():
	return json.loads(AUTHORIZATION_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _authorization(**overrides):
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
	return evaluate_release_authorization(**values)


class TestReleaseAuthorizationDocument(unittest.TestCase):
	def test_doctype_is_a_vehicle_sales_authorization(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Release Authorization")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "RA-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_048_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_sales_order",
				"customer_name",
				"vehicle_unit",
				"column_break_status",
				"status",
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

	def test_money_and_delivery_checklist_are_not_fields(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Sales Order", "Vehicle Unit"})
		delivery = json.loads(DELIVERY_JSON.read_text(encoding="utf-8"))
		delivery_names = {field["fieldname"] for field in delivery["fields"]}
		for kept in ("delivery_checklist", "odometer_reading", "gate_pass", "released_on", "released_by"):
			self.assertIn(kept, delivery_names)
		checklist = json.loads(CHECKLIST_JSON.read_text(encoding="utf-8"))
		self.assertEqual(checklist["name"], "Vehicle Delivery Checklist")
		self.assertTrue(checklist.get("istable"))
		registration = json.loads(REGISTRATION_JSON.read_text(encoding="utf-8"))
		registration_names = {field["fieldname"] for field in registration["fields"]}
		self.assertIn("paper_release_date", registration_names)

	def test_controller_copies_the_party_and_cancel_sets_status(self):
		source = AUTHORIZATION_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_release_authorization", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.customer_name = decision.customer_name", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.customer_name", cancel_body)
		self.assertNotIn("self.vehicle_unit", cancel_body)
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
		self.assertNotIn("Release Authorization", HOOKS_PY.read_text(encoding="utf-8"))
		self.assertFalse((APP / "desktop_icon" / "release_authorization.json").exists())
		self.assertNotIn("Release Authorization", SERVICE_WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_beside_pre_delivery_inspection(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		added_label = labels.index("Release Authorization")
		self.assertEqual(labels[added_label - 1], "Pre-Delivery Inspection")
		added = workspace["shortcuts"][added_label]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Release Authorization")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc8")
		self.assertEqual(ids[added_at - 1], "vs_sc7")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Release Authorization")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["vs_sc7"]["data"]["col"], 4)
		self.assertEqual(by_id["vs_sc7"]["data"]["shortcut_name"], "Pre-Delivery Inspection")
		self.assertEqual(by_id["vs_sc6"]["data"]["shortcut_name"], "Discount Approval")
		self.assertEqual(
			[by_id[key]["data"]["col"] for key in ("vs_sc6", "vs_sc7", "vs_sc8")],
			[4, 4, 4],
		)
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_form_script_copies_the_party_and_does_not_save(self):
		script = AUTHORIZATION_JS.read_text(encoding="utf-8")
		for snippet in (
			"frappe.db.get_value",
			"set_value",
			"vehicle_sales_order",
			"customer_name",
			"vehicle_unit",
			"frm.doc.vehicle_sales_order",
		):
			self.assertIn(snippet, script)
		self.assertIn('frm.set_value("customer_name", "")', script)
		self.assertIn('frm.set_value("vehicle_unit", "")', script)
		for banned in ("frm.save", "frappe.call", "whitelist", "session"):
			self.assertNotIn(banned, script)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestReleaseAuthorizationRules(unittest.TestCase):
	def test_submitted_order_copies_the_party_and_stays_draft(self):
		decision = _authorization()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_draft_order_is_allowed(self):
		decision = _authorization(order_docstatus=0)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_blank_customer_name_stays_blank(self):
		for customer_name in (None, "", " "):
			decision = _authorization(order_customer_name=customer_name)
			self.assertEqual(decision.customer_name, "")
			self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_whitespace_order_is_required(self):
		for order in ("", "  ", None):
			with self.assertRaises(ReleaseAuthorizationError) as raised:
				_authorization(vehicle_sales_order=order, order_found=False, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order is required.")

	def test_missing_order_raises(self):
		with self.assertRaises(ReleaseAuthorizationError) as raised:
			_authorization(order_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order was not found.")

	def test_cancelled_order_raises(self):
		with self.assertRaises(ReleaseAuthorizationError) as raised:
			_authorization(order_docstatus=2)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order is cancelled.")

	def test_order_without_a_unit_raises(self):
		for unit in ("", "  ", None):
			with self.assertRaises(ReleaseAuthorizationError) as raised:
				_authorization(order_vehicle_unit=unit, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order has no Vehicle Unit.")

	def test_missing_unit_raises(self):
		with self.assertRaises(ReleaseAuthorizationError) as raised:
			_authorization(order_vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_authorization(status="").status, DRAFT)
		self.assertEqual(_authorization(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(ReleaseAuthorizationError) as raised:
			_authorization(status=SUBMITTED)
		self.assertEqual(
			str(raised.exception), "A draft Release Authorization stays Draft until it is submitted."
		)

	def test_submitting_returns_submitted(self):
		decision = _authorization(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_authorization(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_party(self):
		decision = _authorization(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)

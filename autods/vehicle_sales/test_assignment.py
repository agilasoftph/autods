# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Assignment follows ADR-049.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``assignment_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.assignment_rules import (
	DRAFT,
	SUBMITTED,
	AssignmentError,
	evaluate_assignment,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
ASSIGNMENT_JSON = VEHICLE_SALES / "doctype" / "assignment" / "assignment.json"
ASSIGNMENT_PY = VEHICLE_SALES / "doctype" / "assignment" / "assignment.py"
ASSIGNMENT_JS = VEHICLE_SALES / "doctype" / "assignment" / "assignment.js"
RULES_PY = VEHICLE_SALES / "assignment_rules.py"
ORDER_JSON = VEHICLE_SALES / "doctype" / "vehicle_sales_order" / "vehicle_sales_order.json"
QUOTE_JSON = VEHICLE_SALES / "doctype" / "vehicle_sales_quote" / "vehicle_sales_quote.json"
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
	"commission",
	"commission_amount",
	"commission_rate",
	"percent",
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
	"Sales Person",
	"commission",
)


def _meta():
	return json.loads(ASSIGNMENT_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _assignment(**overrides):
	values = {
		"vehicle_sales_order": "O-1",
		"order_found": True,
		"order_docstatus": 1,
		"order_customer_name": "Ada",
		"order_vehicle_unit": "UNIT-1",
		"salesperson": "ada@example.com",
		"user_found": True,
		"unit_found": True,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_assignment(**values)


class TestAssignmentDocument(unittest.TestCase):
	def test_doctype_is_a_vehicle_sales_assignment(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Assignment")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "AS-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_049_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_sales_order",
				"salesperson",
				"customer_name",
				"vehicle_unit",
				"column_break_status",
				"status",
				"connections_tab",
			],
		)

	def test_salesperson_is_a_required_user(self):
		salesperson = _field(_meta(), "salesperson")
		self.assertEqual(salesperson["fieldtype"], "Link")
		self.assertEqual(salesperson["label"], "Salesperson")
		self.assertEqual(salesperson["options"], "User")
		self.assertEqual(salesperson["reqd"], 1)
		self.assertFalse(salesperson.get("read_only"))
		self.assertNotIn("fetch_from", salesperson)
		self.assertNotIn("allow_on_submit", salesperson)
		self.assertEqual(salesperson.get("in_list_view"), 1)
		self.assertEqual(salesperson.get("in_standard_filter"), 1)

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

	def test_money_is_not_a_field_and_the_order_keeps_sales_person(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Sales Order", "User", "Vehicle Unit"})
		for path in (ORDER_JSON, QUOTE_JSON, DELIVERY_JSON):
			document = json.loads(path.read_text(encoding="utf-8"))
			salesperson = next(field for field in document["fields"] if field["fieldname"] == "salesperson")
			self.assertEqual(salesperson["options"], "Sales Person")
			self.assertEqual(salesperson["label"], "Sales Person")

	def test_controller_copies_the_party_and_keeps_the_user(self):
		source = ASSIGNMENT_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_assignment", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.salesperson = decision.salesperson", source)
		self.assertIn("self.customer_name = decision.customer_name", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn('self._exists("User", self.salesperson)', source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.salesperson", cancel_body)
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
		self.assertNotIn("Assignment", HOOKS_PY.read_text(encoding="utf-8"))
		self.assertFalse((APP / "desktop_icon" / "assignment.json").exists())
		self.assertNotIn("Assignment", SERVICE_WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_after_release_authorization(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		added_label = labels.index("Assignment")
		self.assertEqual(labels[added_label - 1], "Release Authorization")
		added = workspace["shortcuts"][added_label]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Assignment")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc9")
		self.assertEqual(ids[added_at - 1], "vs_sc8")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Assignment")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["vs_sc8"]["data"]["shortcut_name"], "Release Authorization")
		self.assertEqual(
			[by_id[key]["data"]["col"] for key in ("vs_sc6", "vs_sc7", "vs_sc8", "vs_sc9")],
			[4, 4, 4, 4],
		)
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_form_script_copies_the_party_and_does_not_save(self):
		script = ASSIGNMENT_JS.read_text(encoding="utf-8")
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
		self.assertNotIn("salesperson", script)
		for banned in ("frm.save", "frappe.call", "whitelist", "session"):
			self.assertNotIn(banned, script)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestAssignmentRules(unittest.TestCase):
	def test_submitted_order_copies_the_party_and_stays_draft(self):
		decision = _assignment()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_draft_order_is_allowed(self):
		decision = _assignment(order_docstatus=0)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.salesperson, "ada@example.com")

	def test_salesperson_whitespace_is_stripped(self):
		decision = _assignment(salesperson="  ada@example.com  ")
		self.assertEqual(decision.salesperson, "ada@example.com")

	def test_blank_customer_name_stays_blank(self):
		for customer_name in (None, "", " "):
			decision = _assignment(order_customer_name=customer_name)
			self.assertEqual(decision.customer_name, "")
			self.assertEqual(decision.salesperson, "ada@example.com")

	def test_whitespace_order_is_required(self):
		for order in ("", "  ", None):
			with self.assertRaises(AssignmentError) as raised:
				_assignment(vehicle_sales_order=order, order_found=False, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order is required.")

	def test_missing_order_raises(self):
		with self.assertRaises(AssignmentError) as raised:
			_assignment(order_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order was not found.")

	def test_cancelled_order_raises(self):
		with self.assertRaises(AssignmentError) as raised:
			_assignment(order_docstatus=2)
		self.assertEqual(str(raised.exception), "Vehicle Sales Order is cancelled.")

	def test_salesperson_is_required(self):
		for salesperson in ("", "  ", None):
			with self.assertRaises(AssignmentError) as raised:
				_assignment(salesperson=salesperson, user_found=False)
			self.assertEqual(str(raised.exception), "Salesperson is required.")

	def test_missing_user_raises(self):
		with self.assertRaises(AssignmentError) as raised:
			_assignment(salesperson="missing@example.com", user_found=False)
		self.assertEqual(str(raised.exception), "Salesperson was not found.")

	def test_order_without_a_unit_raises(self):
		for unit in ("", "  ", None):
			with self.assertRaises(AssignmentError) as raised:
				_assignment(order_vehicle_unit=unit, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Sales Order has no Vehicle Unit.")

	def test_missing_unit_raises(self):
		with self.assertRaises(AssignmentError) as raised:
			_assignment(order_vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_assignment(status="").status, DRAFT)
		self.assertEqual(_assignment(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(AssignmentError) as raised:
			_assignment(status=SUBMITTED)
		self.assertEqual(str(raised.exception), "A draft Assignment stays Draft until it is submitted.")

	def test_submitting_returns_submitted(self):
		decision = _assignment(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.customer_name, "Ada")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_assignment(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_user(self):
		decision = _assignment(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.customer_name, "Ada")
		self.assertEqual(decision.vehicle_unit, "UNIT-1")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)

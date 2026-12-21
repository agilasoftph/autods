# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Test Drive follows ADR-050.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``test_drive_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.test_drive_rules import (
	DRAFT,
	SUBMITTED,
	TestDriveError,
	evaluate_test_drive,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
DRIVE_JSON = VEHICLE_SALES / "doctype" / "test_drive" / "test_drive.json"
DRIVE_PY = VEHICLE_SALES / "doctype" / "test_drive" / "test_drive.py"
DRIVE_JS = VEHICLE_SALES / "doctype" / "test_drive" / "test_drive.js"
RULES_PY = VEHICLE_SALES / "test_drive_rules.py"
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
	"odometer",
	"odometer_reading",
	"ends_on",
	"vehicle_sales_order",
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
	return json.loads(DRIVE_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _drive(**overrides):
	values = {
		"vehicle_unit": "UNIT-1",
		"unit_found": True,
		"customer": "Ada Motors",
		"customer_found": True,
		"prospect_name": "",
		"salesperson": "ada@example.com",
		"user_found": True,
		"starts_on": "2026-12-11 09:00:00",
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_test_drive(**values)


class TestTestDriveDocument(unittest.TestCase):
	def test_doctype_is_a_vehicle_sales_drive(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Test Drive")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "TD-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_050_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_unit",
				"customer",
				"prospect_name",
				"salesperson",
				"starts_on",
				"column_break_status",
				"status",
				"connections_tab",
			],
		)

	def test_unit_customer_user_and_start_are_the_desk_fields(self):
		meta = _meta()
		unit = _field(meta, "vehicle_unit")
		self.assertEqual(unit["fieldtype"], "Link")
		self.assertEqual(unit["options"], "Vehicle Unit")
		self.assertEqual(unit["reqd"], 1)
		self.assertFalse(unit.get("read_only"))
		customer = _field(meta, "customer")
		self.assertEqual(customer["fieldtype"], "Link")
		self.assertEqual(customer["options"], "Customer")
		self.assertEqual(customer["label"], "Customer")
		self.assertFalse(customer.get("reqd"))
		self.assertFalse(customer.get("read_only"))
		prospect = _field(meta, "prospect_name")
		self.assertEqual(prospect["fieldtype"], "Data")
		self.assertEqual(prospect["label"], "Prospect Name")
		self.assertFalse(prospect.get("reqd"))
		self.assertFalse(prospect.get("read_only"))
		salesperson = _field(meta, "salesperson")
		self.assertEqual(salesperson["fieldtype"], "Link")
		self.assertEqual(salesperson["label"], "Salesperson")
		self.assertEqual(salesperson["options"], "User")
		self.assertEqual(salesperson["reqd"], 1)
		self.assertFalse(salesperson.get("read_only"))
		start = _field(meta, "starts_on")
		self.assertEqual(start["fieldtype"], "Datetime")
		self.assertEqual(start["label"], "Starts On")
		self.assertEqual(start["reqd"], 1)
		for field in (unit, customer, prospect, salesperson, start):
			self.assertNotIn("fetch_from", field)
			self.assertNotIn("allow_on_submit", field)
			self.assertEqual(field.get("in_list_view"), 1)
			self.assertEqual(field.get("in_standard_filter"), 1)
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))

	def test_money_is_not_a_field(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Unit", "Customer", "User"})

	def test_controller_keeps_the_drive_facts_and_cancel_sets_status(self):
		source = DRIVE_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_test_drive", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn("self.customer = decision.customer", source)
		self.assertIn("self.prospect_name = decision.prospect_name", source)
		self.assertIn("self.salesperson = decision.salesperson", source)
		self.assertIn("self.starts_on = decision.starts_on", source)
		self.assertIn('self._exists("User", self.salesperson)', source)
		self.assertIn('self._exists("Customer", self.customer)', source)
		self.assertIn('self._exists("Vehicle Unit", self.vehicle_unit)', source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.vehicle_unit", cancel_body)
		self.assertNotIn("self.customer", cancel_body)
		self.assertNotIn("self.prospect_name", cancel_body)
		self.assertNotIn("self.salesperson", cancel_body)
		self.assertNotIn("self.starts_on", cancel_body)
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
		self.assertNotIn("Test Drive", HOOKS_PY.read_text(encoding="utf-8"))
		self.assertFalse((APP / "desktop_icon" / "test_drive.json").exists())
		self.assertNotIn("Test Drive", SERVICE_WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_after_assignment(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		added_label = labels.index("Test Drive")
		self.assertEqual(labels[added_label - 1], "Assignment")
		added = workspace["shortcuts"][added_label]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Test Drive")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc10")
		self.assertEqual(ids[added_at - 1], "vs_sc9")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Test Drive")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["vs_sc9"]["data"]["shortcut_name"], "Assignment")
		self.assertEqual(by_id["vs_sc9"]["data"]["col"], 4)
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_form_script_keeps_one_party_and_does_not_save(self):
		script = DRIVE_JS.read_text(encoding="utf-8")
		self.assertIn('frm.set_value("prospect_name", "")', script)
		self.assertIn('frm.set_value("customer", "")', script)
		self.assertIn("frm.doc.customer", script)
		self.assertIn("frm.doc.prospect_name", script)
		for banned in ("frm.save", "frappe.call", "frappe.db.get_value", "whitelist", "session"):
			self.assertNotIn(banned, script)
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


class TestTestDriveRules(unittest.TestCase):
	def test_customer_drive_stays_draft(self):
		decision = _drive()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.customer, "Ada Motors")
		self.assertEqual(decision.prospect_name, "")
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.starts_on, "2026-12-11 09:00:00")

	def test_prospect_name_is_accepted(self):
		decision = _drive(customer="", customer_found=False, prospect_name="  Bea  ")
		self.assertEqual(decision.customer, "")
		self.assertEqual(decision.prospect_name, "Bea")

	def test_whitespace_is_stripped(self):
		decision = _drive(
			vehicle_unit="  UNIT-1  ",
			customer="  Ada Motors  ",
			salesperson="  ada@example.com  ",
			starts_on="  2026-12-11 09:00:00  ",
		)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.customer, "Ada Motors")
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.starts_on, "2026-12-11 09:00:00")

	def test_customer_and_prospect_name_together_raise(self):
		with self.assertRaises(TestDriveError) as raised:
			_drive(prospect_name="Bea")
		self.assertEqual(str(raised.exception), "Set a Customer or a prospect name, not both.")

	def test_neither_party_raises(self):
		for customer, prospect_name in (("", ""), ("  ", None), (None, "  ")):
			with self.assertRaises(TestDriveError) as raised:
				_drive(customer=customer, customer_found=False, prospect_name=prospect_name)
			self.assertEqual(str(raised.exception), "Set a Customer or a prospect name.")

	def test_missing_customer_raises(self):
		with self.assertRaises(TestDriveError) as raised:
			_drive(customer="Missing", customer_found=False)
		self.assertEqual(str(raised.exception), "Customer was not found.")

	def test_unit_is_required(self):
		for unit in ("", "  ", None):
			with self.assertRaises(TestDriveError) as raised:
				_drive(vehicle_unit=unit, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Unit is required.")

	def test_missing_unit_raises(self):
		with self.assertRaises(TestDriveError) as raised:
			_drive(vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_salesperson_is_required(self):
		for salesperson in ("", "  ", None):
			with self.assertRaises(TestDriveError) as raised:
				_drive(salesperson=salesperson, user_found=False)
			self.assertEqual(str(raised.exception), "Salesperson is required.")

	def test_missing_user_raises(self):
		with self.assertRaises(TestDriveError) as raised:
			_drive(salesperson="missing@example.com", user_found=False)
		self.assertEqual(str(raised.exception), "Salesperson was not found.")

	def test_start_is_required(self):
		for starts_on in ("", "  ", None):
			with self.assertRaises(TestDriveError) as raised:
				_drive(starts_on=starts_on)
			self.assertEqual(str(raised.exception), "Starts On is required.")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_drive(status="").status, DRAFT)
		self.assertEqual(_drive(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(TestDriveError) as raised:
			_drive(status=SUBMITTED)
		self.assertEqual(str(raised.exception), "A draft Test Drive stays Draft until it is submitted.")

	def test_submitting_returns_submitted(self):
		decision = _drive(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.customer, "Ada Motors")
		self.assertEqual(decision.starts_on, "2026-12-11 09:00:00")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_drive(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_facts(self):
		decision = _drive(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.salesperson, "ada@example.com")
		self.assertEqual(decision.starts_on, "2026-12-11 09:00:00")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)

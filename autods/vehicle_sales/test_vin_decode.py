# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""VIN Decode follows ADR-052.

This file reads the DocType JSON, the controller, and the form script, and it
imports ``vin_decode_rules``, which does not import Frappe. A bench that has
already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.vehicle_sales.vin_decode_rules import (
	DRAFT,
	SUBMITTED,
	VinDecodeError,
	evaluate_vin_decode,
)

VEHICLE_SALES = Path(__file__).resolve().parent
APP = VEHICLE_SALES.parent
DECODE_JSON = VEHICLE_SALES / "doctype" / "vin_decode" / "vin_decode.json"
DECODE_PY = VEHICLE_SALES / "doctype" / "vin_decode" / "vin_decode.py"
DECODE_JS = VEHICLE_SALES / "doctype" / "vin_decode" / "vin_decode.js"
RULES_PY = VEHICLE_SALES / "vin_decode_rules.py"
PAGE = APP / "www" / "autods-docs" / "vin-decode.md"
MODULES_TXT = APP / "modules.txt"
HOOKS_PY = APP / "hooks.py"
WORKSPACE = VEHICLE_SALES / "workspace" / "vehicle_sales" / "vehicle_sales.json"
SERVICE_WORKSPACE = APP / "service" / "workspace" / "service" / "service.json"
UNIT_JSON = VEHICLE_SALES / "doctype" / "vehicle_unit" / "vehicle_unit.json"
STUB_JSON = APP / "autods" / "doctype" / "vehicle_unit" / "vehicle_unit.json"
VINCHECK_JSON = APP / "autods" / "doctype" / "vincheck" / "vincheck.json"
VINCHECK_PY = APP / "autods" / "doctype" / "vincheck" / "vincheck.py"
DECISION_LOGS = (
	APP.parent / "docs" / "autods" / "DECISION_LOG.md",
	APP.parent / "docs" / "project" / "DECISION_LOG.md",
)

FORBIDDEN_FIELDS = (
	"vin",
	"code",
	"chassis_number",
	"engine_number",
	"plate_no",
	"sales_invoice",
	"amount",
	"currency",
	"discount_amount",
	"percent",
	"year_model",
	"parts_demand",
	"workshop_load",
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
	"Sales Invoice",
	"VINCheck",
	"chassis_number",
	"plate_no",
	"engine_number",
	'"code"',
)


def _meta():
	return json.loads(DECODE_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _decode(**overrides):
	values = {
		"vehicle_unit": "UNIT-1",
		"unit_found": True,
		"unit_make": "Toyota",
		"unit_model": "Vios",
		"unit_year": 2024,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_vin_decode(**values)


class TestVinDecodeDocument(unittest.TestCase):
	def test_doctype_is_a_vehicle_sales_decode(self):
		meta = _meta()
		self.assertEqual(meta["name"], "VIN Decode")
		self.assertEqual(meta["module"], "Vehicle Sales")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		self.assertEqual(meta["documentation"], "/autods-docs/vin-decode")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "VIN-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_052_list(self):
		self.assertEqual(
			_meta()["field_order"],
			[
				"naming_series",
				"vehicle_unit",
				"decoded_make",
				"decoded_model",
				"decoded_year",
				"column_break_status",
				"status",
				"connections_tab",
			],
		)

	def test_unit_link_and_three_texts_are_the_desk_fields(self):
		meta = _meta()
		unit = _field(meta, "vehicle_unit")
		self.assertEqual(unit["fieldtype"], "Link")
		self.assertEqual(unit["options"], "Vehicle Unit")
		self.assertEqual(unit["reqd"], 1)
		self.assertFalse(unit.get("read_only"))
		make = _field(meta, "decoded_make")
		model = _field(meta, "decoded_model")
		year = _field(meta, "decoded_year")
		self.assertEqual(make["label"], "Make")
		self.assertEqual(model["label"], "Model")
		self.assertEqual(year["label"], "Year")
		for field in (make, model, year):
			self.assertEqual(field["fieldtype"], "Data")
			self.assertEqual(field.get("read_only"), 1)
			self.assertFalse(field.get("reqd"))
			self.assertNotIn("fetch_from", field)
			self.assertNotIn("allow_on_submit", field)
			self.assertEqual(field.get("in_list_view"), 1)
			self.assertEqual(field.get("in_standard_filter"), 1)
		self.assertNotIn("fetch_from", unit)
		self.assertNotIn("allow_on_submit", unit)
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))

	def test_money_and_identity_are_not_fields(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Int", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)
		links = {field["options"] for field in meta["fields"] if field["fieldtype"] == "Link"}
		self.assertEqual(links, {"Vehicle Unit"})

	def test_controller_writes_the_texts_and_cancel_sets_status(self):
		source = DECODE_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_vin_decode", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.vehicle_unit = decision.vehicle_unit", source)
		self.assertIn("self.decoded_make = decision.decoded_make", source)
		self.assertIn("self.decoded_model = decision.decoded_model", source)
		self.assertIn("self.decoded_year = decision.decoded_year", source)
		self.assertIn('self._value(unit, "make")', source)
		self.assertIn('self._value(unit, "model")', source)
		self.assertIn('self._value(unit, "year_model")', source)
		self.assertIn('frappe.db.get_value("Vehicle Unit"', source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.vehicle_unit", cancel_body)
		self.assertNotIn("decoded_make", cancel_body)
		self.assertNotIn("decoded_model", cancel_body)
		self.assertNotIn("decoded_year", cancel_body)
		for word in CONTROLLER_BANNED:
			self.assertNotIn(word, source)
		self.assertNotIn("import frappe", RULES_PY.read_text(encoding="utf-8"))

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
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("VIN Decode", hooks)
		self.assertNotIn("vin_decode", hooks)
		self.assertFalse((APP / "desktop_icon" / "vin_decode.json").exists())
		service = SERVICE_WORKSPACE.read_text(encoding="utf-8")
		self.assertNotIn("VIN Decode", service)
		self.assertFalse((VEHICLE_SALES / "doctype" / "parts_demand").exists())
		self.assertFalse((APP / "service" / "doctype" / "workshop_load").exists())

	def test_workspace_adds_one_shortcut_after_test_drive(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		added_label = labels.index("VIN Decode")
		self.assertEqual(labels[added_label - 1], "Test Drive")
		added = workspace["shortcuts"][added_label]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "VIN Decode")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("vs_sc11")
		self.assertEqual(ids[added_at - 1], "vs_sc10")
		self.assertLess(added_at, ids.index("vs_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "VIN Decode")
		self.assertEqual(block["data"]["col"], 4)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["vs_sc10"]["data"]["shortcut_name"], "Test Drive")
		self.assertEqual(by_id["vs_sc10"]["data"]["col"], 4)
		self.assertEqual(by_id["vs_h_ms"]["data"]["col"], 12)

	def test_form_script_copies_the_three_texts_and_does_not_save(self):
		script = DECODE_JS.read_text(encoding="utf-8")
		self.assertIn("frappe.db.get_value", script)
		self.assertIn('"make"', script)
		self.assertIn('"model"', script)
		self.assertIn('"year_model"', script)
		self.assertIn('frm.set_value("decoded_make"', script)
		self.assertIn('frm.set_value("decoded_model"', script)
		self.assertIn('frm.set_value("decoded_year"', script)
		for banned in ("frm.save", "frappe.call", "whitelist", "session", "VINCheck", "chassis_number"):
			self.assertNotIn(banned, script)

	def test_page_names_the_three_texts(self):
		page = PAGE.read_text(encoding="utf-8")
		self.assertIn("Make is read only.", page)
		self.assertIn("Model is read only.", page)
		self.assertIn("Year is read only.", page)
		self.assertIn("[Vehicle Unit](/autods-docs/vehicle-unit)", page)
		self.assertIn("Draft, then Submitted.", page)
		self.assertNotIn("Sales Invoice", page)
		self.assertNotIn("₱", page)

	def test_chassis_stays_the_unit_code_and_vincheck_stays_a_shell(self):
		unit = json.loads(UNIT_JSON.read_text(encoding="utf-8"))
		self.assertEqual(unit["autoname"], "field:code")
		unit_names = {field["fieldname"] for field in unit["fields"]}
		self.assertIn("code", unit_names)
		self.assertIn("chassis_number", unit_names)
		self.assertIn("make", unit_names)
		self.assertIn("model", unit_names)
		self.assertIn("year_model", unit_names)
		self.assertNotIn("vin", unit_names)
		self.assertNotIn("decoded_make", unit_names)
		stub = json.loads(STUB_JSON.read_text(encoding="utf-8"))
		stub_names = {field["fieldname"] for field in stub["fields"]}
		self.assertIn("code", stub_names)
		self.assertNotIn("decoded_make", stub_names)
		self.assertNotIn("vin", stub_names)
		vincheck = json.loads(VINCHECK_JSON.read_text(encoding="utf-8"))
		self.assertEqual(vincheck["name"], "VINCheck")
		self.assertEqual(vincheck["module"], "AutoDS")
		vin_names = [field["fieldname"] for field in vincheck["fields"]]
		self.assertEqual(
			vin_names,
			["vin", "make", "model", "column_break_dvyo", "notice_code", "notice_message"],
		)
		self.assertNotIn("vehicle_unit", vin_names)
		controller = VINCHECK_PY.read_text(encoding="utf-8")
		self.assertIn("class VINCheck(Document):", controller)
		self.assertIn("pass", controller)
		self.assertNotIn("vehicle_unit", controller)
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-052 — VIN Decode field list", text)
			self.assertIn("VINCheck stays", text)


class TestVinDecodeRules(unittest.TestCase):
	def test_save_writes_the_three_texts(self):
		decision = _decode()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.decoded_make, "Toyota")
		self.assertEqual(decision.decoded_model, "Vios")
		self.assertEqual(decision.decoded_year, "2024")

	def test_blank_make_model_and_year_stay_blank(self):
		decision = _decode(unit_make="", unit_model=None, unit_year=None)
		self.assertEqual(decision.decoded_make, "")
		self.assertEqual(decision.decoded_model, "")
		self.assertEqual(decision.decoded_year, "")

	def test_zero_year_stays_blank(self):
		for year in (0, "0", "000", False):
			self.assertEqual(_decode(unit_year=year).decoded_year, "")

	def test_whitespace_is_stripped(self):
		decision = _decode(
			vehicle_unit="  UNIT-1  ",
			unit_make="  Toyota  ",
			unit_model="  Vios  ",
			unit_year="  2024  ",
		)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.decoded_make, "Toyota")
		self.assertEqual(decision.decoded_model, "Vios")
		self.assertEqual(decision.decoded_year, "2024")

	def test_whole_float_year_is_text(self):
		self.assertEqual(_decode(unit_year=2024.0).decoded_year, "2024")

	def test_fractional_year_raises(self):
		with self.assertRaises(VinDecodeError) as raised:
			_decode(unit_year=2024.5)
		self.assertEqual(str(raised.exception), "Year on the Vehicle Unit is not a whole number.")

	def test_negative_year_raises(self):
		with self.assertRaises(VinDecodeError) as raised:
			_decode(unit_year=-1)
		self.assertEqual(str(raised.exception), "Year on the Vehicle Unit is not a whole number.")

	def test_text_year_that_is_not_digits_raises(self):
		with self.assertRaises(VinDecodeError) as raised:
			_decode(unit_year="year")
		self.assertEqual(str(raised.exception), "Year on the Vehicle Unit is not a whole number.")

	def test_unit_is_required(self):
		for unit in ("", "  ", None):
			with self.assertRaises(VinDecodeError) as raised:
				_decode(vehicle_unit=unit, unit_found=False)
			self.assertEqual(str(raised.exception), "Vehicle Unit is required.")

	def test_missing_unit_raises(self):
		with self.assertRaises(VinDecodeError) as raised:
			_decode(vehicle_unit="UNIT-MISSING", unit_found=False)
		self.assertEqual(str(raised.exception), "Vehicle Unit was not found.")

	def test_blank_status_returns_draft(self):
		self.assertEqual(_decode(status="").status, DRAFT)
		self.assertEqual(_decode(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(VinDecodeError) as raised:
			_decode(status=SUBMITTED)
		self.assertEqual(str(raised.exception), "A draft VIN Decode stays Draft until it is submitted.")

	def test_submitting_returns_submitted_and_keeps_the_texts(self):
		decision = _decode(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.decoded_make, "Toyota")
		self.assertEqual(decision.decoded_year, "2024")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_decode(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_texts(self):
		decision = _decode(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.vehicle_unit, "UNIT-1")
		self.assertEqual(decision.decoded_model, "Vios")
		self.assertEqual(decision.decoded_year, "2024")

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


if __name__ == "__main__":
	unittest.main()

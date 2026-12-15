# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Master code naming follows ADR-078.

This file reads DocType JSON, the patch, and the decision logs. It imports
``master_code_rename_rules``, which does not import Frappe. It does not patch
``frappe.session.user``.
"""

import json
import unittest
from pathlib import Path

from autods.master_code_rename_rules import NAME_LENGTH, rename_plan, stored_code

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "autods"
PATCH = APP / "patches" / "pre_model_sync" / "rename_master_documents_to_code.py"
PATCHES_TXT = APP / "patches.txt"
HOOKS = APP / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)

NAMED_BY_CODE = {
	"Body Type": APP / "autods" / "doctype" / "body_type" / "body_type.json",
	"Financing Institution": APP / "autods" / "doctype" / "financing_institution" / "financing_institution.json",
	"Insurance": APP / "autods" / "doctype" / "insurance" / "insurance.json",
	"Repair Concern": APP / "service" / "doctype" / "repair_concern" / "repair_concern.json",
	"Concern Category": APP / "service" / "doctype" / "concern_category" / "concern_category.json",
}


def _load(path):
	return json.loads(path.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(row for row in meta["fields"] if row["fieldname"] == fieldname)


class TestMasterCodeSchemas(unittest.TestCase):
	def test_code_masters_name_by_code(self):
		for name, path in NAMED_BY_CODE.items():
			meta = _load(path)
			self.assertEqual(meta["name"], name)
			self.assertEqual(meta["autoname"], "field:code")
			self.assertEqual(meta["naming_rule"], "By fieldname")
			code = _field(meta, "code")
			self.assertEqual(code["reqd"], 1)
			self.assertEqual(code["unique"], 1)

	def test_work_area_names_by_its_code(self):
		meta = _load(APP / "service" / "doctype" / "work_area" / "work_area.json")
		self.assertEqual(meta["autoname"], "field:work_area_code")
		self.assertEqual(meta["naming_rule"], "By fieldname")
		code = _field(meta, "work_area_code")
		self.assertEqual(code["reqd"], 1)
		self.assertEqual(code["unique"], 1)
		label = _field(meta, "work_area_name")
		self.assertEqual(label["reqd"], 1)
		self.assertEqual(label["unique"], 1)

	def test_vincheck_names_by_vin_and_leaves_notice_code(self):
		meta = _load(APP / "autods" / "doctype" / "vincheck" / "vincheck.json")
		self.assertEqual(meta["autoname"], "field:vin")
		self.assertEqual(meta["naming_rule"], "By fieldname")
		vin = _field(meta, "vin")
		self.assertEqual(vin["reqd"], 1)
		self.assertEqual(vin["unique"], 1)
		notice = _field(meta, "notice_code")
		self.assertIsNone(notice.get("reqd"))
		self.assertIsNone(notice.get("unique"))
		self.assertEqual(
			[row["fieldname"] for row in meta["fields"]],
			["vin", "make", "model", "column_break_dvyo", "notice_code", "notice_message"],
		)

	def test_vehicle_unit_plate_title_stays(self):
		unit = _load(APP / "vehicle_sales" / "doctype" / "vehicle_unit" / "vehicle_unit.json")
		self.assertEqual(unit["autoname"], "field:code")
		self.assertEqual(unit["naming_rule"], "By fieldname")
		self.assertEqual(unit["title_field"], "plate_no")
		self.assertEqual(unit["show_title_field_in_link"], 1)
		stub = _load(APP / "autods" / "doctype" / "vehicle_unit" / "vehicle_unit.json")
		self.assertEqual(stub["autoname"], "field:code")
		self.assertEqual(stub["naming_rule"], "By fieldname")
		self.assertIsNone(stub.get("title_field"))

	def test_an_existing_code_name_and_its_title_stay(self):
		drive = _load(APP / "autods" / "doctype" / "drive_type" / "drive_type.json")
		self.assertEqual(drive["autoname"], "field:code")
		self.assertEqual(drive["naming_rule"], "By fieldname")
		self.assertIsNone(drive.get("title_field"))
		service_type = _load(APP / "service" / "doctype" / "service_type" / "service_type.json")
		self.assertEqual(service_type["autoname"], "field:code")
		self.assertEqual(service_type["naming_rule"], "By fieldname")
		self.assertEqual(service_type["title_field"], "description")
		self.assertEqual(service_type["show_title_field_in_link"], 1)


class TestRenamePlan(unittest.TestCase):
	def test_blank_codes_are_left(self):
		self.assertIsNone(stored_code(None))
		self.assertIsNone(stored_code(""))
		self.assertIsNone(stored_code("   "))
		plan = rename_plan(
			[
				{"name": "Sedan", "code": ""},
				{"name": "Wagon", "code": None},
				{"name": "Van", "code": "  "},
			]
		)
		self.assertEqual(plan, [])

	def test_a_filled_unique_code_is_the_new_name(self):
		plan = rename_plan(
			[
				{"name": "Sedan", "code": "SDN"},
				{"name": "HBK", "code": "HBK"},
			]
		)
		self.assertEqual(plan, [("Sedan", "SDN")])

	def test_a_repeated_code_is_not_rewritten(self):
		plan = rename_plan(
			[
				{"name": "One", "code": "SDN"},
				{"name": "Two", "code": "sdn"},
				{"name": "Three", "code": "HBK"},
			]
		)
		self.assertEqual(plan, [("Three", "HBK")])

	def test_a_chain_renames_the_row_that_frees_the_name_first(self):
		plan = rename_plan(
			[
				{"name": "OLD", "code": "MID"},
				{"name": "MID", "code": "NEW"},
			]
		)
		self.assertEqual(plan, [("MID", "NEW"), ("OLD", "MID")])

	def test_a_cycle_is_left(self):
		plan = rename_plan(
			[
				{"name": "A", "code": "B"},
				{"name": "B", "code": "A"},
			]
		)
		self.assertEqual(plan, [])

	def test_a_code_already_used_as_a_staying_name_is_left(self):
		plan = rename_plan(
			[
				{"name": "Prompt", "code": "SDN"},
				{"name": "SDN", "code": ""},
			]
		)
		self.assertEqual(plan, [])

	def test_a_code_longer_than_a_document_name_is_left(self):
		plan = rename_plan([{"name": "Short", "code": "X" * (NAME_LENGTH + 1)}])
		self.assertEqual(plan, [])

	def test_the_plan_does_not_invent_a_code(self):
		rows = [
			{"name": "Sedan", "code": "SDN"},
			{"name": "Blank", "code": ""},
			{"name": "Same", "code": "DUP"},
			{"name": "Other", "code": "DUP"},
		]
		codes = {row["code"] for row in rows}
		for _old, new in rename_plan(rows):
			self.assertIn(new, codes)


class TestPatchAndDecision(unittest.TestCase):
	def test_patch_is_registered_without_editing_hooks(self):
		patch = PATCH.read_text(encoding="utf-8")
		self.assertNotIn("frappe.throw", patch)
		self.assertIn("rename_plan", patch)
		self.assertIn("notice_code is not a name", patch)
		self.assertIn('("VINCheck", "vin")', patch)
		self.assertNotIn("notice_code", patch.split("notice_code is not a name", 1)[1])
		listed = PATCHES_TXT.read_text(encoding="utf-8")
		self.assertIn(
			"autods.patches.pre_model_sync.rename_master_documents_to_code",
			listed,
		)
		self.assertNotIn("rename_master_documents_to_code", HOOKS.read_text(encoding="utf-8"))

	def test_adr_078_is_in_both_logs(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-077 — Read-only vehicle cost comparison", text)
			self.assertIn("## ADR-078 — Master records are named by the code they already store", text)
			self.assertLess(
				text.index("## ADR-077 — Read-only vehicle cost comparison"),
				text.index("## ADR-078 — Master records are named by the code they already store"),
			)
			self.assertIn("open pull request 243", text)
			self.assertIn("VINCheck", text)
			self.assertIn("notice_code", text)
			self.assertIn("Vehicle Unit", text)

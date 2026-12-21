# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Workshop Load Suggestion follows ADR-054.

This file reads the DocType JSON and the controller, and it imports
``workshop_load_suggestion_rules``, which does not import Frappe. A bench
that has already loaded Frappe is left alone.
"""

import json
import unittest
from datetime import date, datetime
from pathlib import Path

from autods.service.workshop_load_suggestion_rules import (
	DRAFT,
	SUBMITTED,
	WorkshopLoadSuggestionError,
	evaluate_workshop_load_suggestion,
)

SERVICE = Path(__file__).resolve().parent
APP = SERVICE.parent
DOC_JSON = SERVICE / "doctype" / "workshop_load_suggestion" / "workshop_load_suggestion.json"
DOC_PY = SERVICE / "doctype" / "workshop_load_suggestion" / "workshop_load_suggestion.py"
RULES_PY = SERVICE / "workshop_load_suggestion_rules.py"
PAGE = APP / "www" / "autods-docs" / "workshop-load-suggestion.md"
MODULES_TXT = APP / "modules.txt"
HOOKS_PY = APP / "hooks.py"
WORKSPACE = SERVICE / "workspace" / "service" / "service.json"
VEHICLE_WORKSPACE = APP / "vehicle_sales" / "workspace" / "vehicle_sales" / "vehicle_sales.json"
SPAREPARTS_WORKSPACE = APP / "spareparts" / "workspace" / "spareparts" / "spareparts.json"
DECISION_LOGS = (
	APP.parent / "docs" / "autods" / "DECISION_LOG.md",
	APP.parent / "docs" / "project" / "DECISION_LOG.md",
)

FORBIDDEN_FIELDS = (
	"rate",
	"amount",
	"price",
	"currency",
	"sales_invoice",
	"shopfloor_schedule",
	"job_card",
	"repair_order",
	"suggested_quantity",
)

CONTROLLER_BANNED = (
	"session",
	"frappe.whitelist",
	"frappe.db.set_value",
	"frappe.db.exists",
	".save(",
	"insert(",
	"GL Entry",
	"Journal Entry",
	"Payment Entry",
	"Stock Entry",
	"Sales Invoice",
	"ShopFloor",
	"Currency",
	"Parts Demand",
)


def _meta():
	return json.loads(DOC_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _suggestion(**overrides):
	values = {
		"load_date": "2026-12-12",
		"suggested_job_count": 6,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_workshop_load_suggestion(**values)


class TestWorkshopLoadSuggestionDocument(unittest.TestCase):
	def test_doctype_is_a_service_suggestion(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Workshop Load Suggestion")
		self.assertEqual(meta["module"], "Service")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		self.assertEqual(meta["documentation"], "/autods-docs/workshop-load-suggestion")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "WLS-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_054_list(self):
		self.assertEqual(
			_meta()["field_order"],
			["naming_series", "load_date", "suggested_job_count", "column_break_status", "status", "connections_tab"],
		)

	def test_date_and_count_are_the_desk_fields(self):
		meta = _meta()
		day = _field(meta, "load_date")
		self.assertEqual(day["fieldtype"], "Date")
		self.assertEqual(day["label"], "Date")
		self.assertEqual(day["reqd"], 1)
		self.assertFalse(day.get("read_only"))
		count = _field(meta, "suggested_job_count")
		self.assertEqual(count["fieldtype"], "Int")
		self.assertEqual(count["label"], "Suggested Job Count")
		self.assertEqual(count["reqd"], 1)
		self.assertEqual(count.get("non_negative"), 1)
		self.assertNotIn("allow_on_submit", count)
		status = _field(meta, "status")
		self.assertEqual(status["options"], "Draft\nSubmitted")
		self.assertEqual(status.get("default"), "Draft")
		self.assertEqual(status.get("read_only"), 1)
		self.assertEqual(status.get("no_copy"), 1)
		self.assertFalse(status.get("allow_on_submit"))

	def test_money_is_not_a_field(self):
		meta = _meta()
		fieldtypes = {field["fieldtype"] for field in meta["fields"]}
		for fieldtype in ("Currency", "Percent", "Float", "Link", "Table"):
			self.assertNotIn(fieldtype, fieldtypes)
		fieldnames = {field["fieldname"] for field in meta["fields"]}
		for forbidden in FORBIDDEN_FIELDS:
			self.assertNotIn(forbidden, fieldnames)

	def test_controller_writes_the_date_and_count_and_cancel_sets_status(self):
		source = DOC_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_workshop_load_suggestion", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.load_date = decision.load_date", source)
		self.assertIn("self.suggested_job_count = decision.suggested_job_count", source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("load_date", cancel_body)
		self.assertNotIn("suggested_job_count", cancel_body)
		for word in CONTROLLER_BANNED:
			self.assertNotIn(word, source)
		self.assertNotIn("import frappe", RULES_PY.read_text(encoding="utf-8"))

	def test_permissions_are_the_service_desk(self):
		rows = _meta()["permissions"]
		self.assertEqual(
			[row["role"] for row in rows],
			["System Manager", "Service User", "Service Manager"],
		)
		for row in rows:
			for key in ("read", "write", "create", "submit", "cancel", "amend"):
				self.assertEqual(row[key], 1)
			self.assertNotIn("if_owner", row)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Service User"].get("delete"))
		self.assertFalse(by_role["Service Manager"].get("delete"))

	def test_no_new_module_or_hook(self):
		modules = [
			line.strip() for line in MODULES_TXT.read_text(encoding="utf-8").splitlines() if line.strip()
		]
		self.assertEqual(
			modules,
			["AutoDS", "Vehicle Sales", "Service", "Spareparts", "Sales and Pricing", "Principal Management"],
		)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("Workshop Load Suggestion", hooks)
		self.assertNotIn("workshop_load_suggestion", hooks)
		self.assertFalse((APP / "desktop_icon" / "workshop_load_suggestion.json").exists())
		self.assertNotIn("Workshop Load Suggestion", VEHICLE_WORKSPACE.read_text(encoding="utf-8"))
		self.assertNotIn("Workshop Load Suggestion", SPAREPARTS_WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_after_sales_invoice(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		added = next(row for row in workspace["shortcuts"] if row["label"] == "Workshop Load Suggestion")
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Workshop Load Suggestion")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("svc_sc9")
		self.assertEqual(ids[added_at - 1], "svc_sc8")
		self.assertLess(added_at, ids.index("svc_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Workshop Load Suggestion")
		self.assertEqual(block["data"]["col"], 3)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["svc_sc8"]["data"]["shortcut_name"], "Sales Invoice")
		self.assertEqual(by_id["svc_sc8"]["data"]["col"], 3)
		self.assertEqual(by_id["svc_h_ms"]["data"]["col"], 12)

	def test_page_names_the_date_and_the_count(self):
		page = PAGE.read_text(encoding="utf-8")
		self.assertIn("Date is required.", page)
		self.assertIn("Suggested Job Count is required.", page)
		self.assertIn("Draft, then Submitted.", page)
		self.assertNotIn("Sales Invoice", page)
		self.assertNotIn("₱", page)

	def test_adr_054_is_in_both_logs(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-054 — Workshop Load Suggestion field list", text)


class TestWorkshopLoadSuggestionRules(unittest.TestCase):
	def test_save_keeps_the_date_and_the_count(self):
		decision = _suggestion()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.load_date, "2026-12-12")
		self.assertEqual(decision.suggested_job_count, 6)
		self.assertIsInstance(decision.suggested_job_count, int)

	def test_a_date_object_and_a_datetime_keep_the_day(self):
		day = date(2026, 12, 12)
		self.assertEqual(_suggestion(load_date=day).load_date, "2026-12-12")
		stamp = datetime(2026, 12, 12, 9, 30)
		self.assertEqual(_suggestion(load_date=stamp).load_date, "2026-12-12")
		self.assertEqual(_suggestion(load_date="2026-12-12 09:30:00").load_date, "2026-12-12")

	def test_whitespace_on_the_date_is_stripped(self):
		self.assertEqual(_suggestion(load_date="  2026-12-12  ").load_date, "2026-12-12")

	def test_date_is_required(self):
		for value in (None, "", "  ", False):
			with self.assertRaises(WorkshopLoadSuggestionError) as raised:
				_suggestion(load_date=value)
			self.assertEqual(str(raised.exception), "Date is required.")

	def test_a_bad_date_raises(self):
		for value in ("2026-13-01", "12/12/2026", "yesterday"):
			with self.assertRaises(WorkshopLoadSuggestionError) as raised:
				_suggestion(load_date=value)
			self.assertEqual(str(raised.exception), "Date must be a date.")

	def test_zero_is_a_count(self):
		for count in (0, "0", 0.0):
			self.assertEqual(_suggestion(suggested_job_count=count).suggested_job_count, 0)

	def test_digit_text_and_a_whole_float_become_an_int(self):
		self.assertEqual(_suggestion(suggested_job_count="  12  ").suggested_job_count, 12)
		self.assertEqual(_suggestion(suggested_job_count=8.0).suggested_job_count, 8)

	def test_blank_count_raises(self):
		for count in (None, "", "  ", False):
			with self.assertRaises(WorkshopLoadSuggestionError) as raised:
				_suggestion(suggested_job_count=count)
			self.assertEqual(str(raised.exception), "Suggested Job Count is required.")

	def test_negative_count_raises(self):
		with self.assertRaises(WorkshopLoadSuggestionError) as raised:
			_suggestion(suggested_job_count=-1)
		self.assertEqual(
			str(raised.exception),
			"Suggested Job Count must be a whole number of zero or more.",
		)

	def test_fractional_count_raises(self):
		for count in (1.5, "1.5", "six"):
			with self.assertRaises(WorkshopLoadSuggestionError) as raised:
				_suggestion(suggested_job_count=count)
			self.assertEqual(
				str(raised.exception),
				"Suggested Job Count must be a whole number of zero or more.",
			)

	def test_blank_status_returns_draft(self):
		self.assertEqual(_suggestion(status="").status, DRAFT)
		self.assertEqual(_suggestion(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(WorkshopLoadSuggestionError) as raised:
			_suggestion(status=SUBMITTED)
		self.assertEqual(
			str(raised.exception),
			"A draft Workshop Load Suggestion stays Draft until it is submitted.",
		)

	def test_submitting_returns_submitted_and_keeps_the_count(self):
		decision = _suggestion(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.suggested_job_count, 6)
		self.assertEqual(decision.load_date, "2026-12-12")

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_suggestion(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_facts(self):
		decision = _suggestion(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.load_date, "2026-12-12")
		self.assertEqual(decision.suggested_job_count, 6)

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


if __name__ == "__main__":
	unittest.main()

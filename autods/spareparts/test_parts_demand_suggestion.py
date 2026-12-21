# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Parts Demand Suggestion follows ADR-053.

This file reads the DocType JSON and the controller, and it imports
``parts_demand_suggestion_rules``, which does not import Frappe. A bench that
has already loaded Frappe is left alone.
"""

import json
import unittest
from pathlib import Path

from autods.spareparts.parts_demand_suggestion_rules import (
	DRAFT,
	SUBMITTED,
	PartsDemandSuggestionError,
	evaluate_parts_demand_suggestion,
)

SPAREPARTS = Path(__file__).resolve().parent
APP = SPAREPARTS.parent
DOC_JSON = SPAREPARTS / "doctype" / "parts_demand_suggestion" / "parts_demand_suggestion.json"
DOC_PY = SPAREPARTS / "doctype" / "parts_demand_suggestion" / "parts_demand_suggestion.py"
RULES_PY = SPAREPARTS / "parts_demand_suggestion_rules.py"
PAGE = APP / "www" / "autods-docs" / "parts-demand-suggestion.md"
MODULES_TXT = APP / "modules.txt"
HOOKS_PY = APP / "hooks.py"
WORKSPACE = SPAREPARTS / "workspace" / "spareparts" / "spareparts.json"
VEHICLE_WORKSPACE = APP / "vehicle_sales" / "workspace" / "vehicle_sales" / "vehicle_sales.json"
SERVICE_WORKSPACE = APP / "service" / "workspace" / "service" / "service.json"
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
	"material_request",
	"stock_entry",
	"qty",
	"workshop_load",
	"vehicle_unit",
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
	"Material Request",
	"Vehicle Cost Ledger",
	"Sales Invoice",
	"Parts Compatibility",
	"ShopFloor",
	"workshop_load",
	"Currency",
)


def _meta():
	return json.loads(DOC_JSON.read_text(encoding="utf-8"))


def _field(meta, fieldname):
	return next(field for field in meta["fields"] if field["fieldname"] == fieldname)


def _suggestion(**overrides):
	values = {
		"item": "OIL-FILTER",
		"item_found": True,
		"suggested_quantity": 4,
		"status": DRAFT,
		"docstatus": 0,
		"submitting": False,
	}
	values.update(overrides)
	return evaluate_parts_demand_suggestion(**values)


class TestPartsDemandSuggestionDocument(unittest.TestCase):
	def test_doctype_is_a_spareparts_suggestion(self):
		meta = _meta()
		self.assertEqual(meta["name"], "Parts Demand Suggestion")
		self.assertEqual(meta["module"], "Spareparts")
		self.assertEqual(meta["is_submittable"], 1)
		self.assertEqual(meta.get("track_changes"), 1)
		self.assertEqual(meta["autoname"], "naming_series:")
		self.assertEqual(meta["documentation"], "/autods-docs/parts-demand-suggestion")
		series = _field(meta, "naming_series")
		self.assertEqual(series["options"], "PDS-.YYYY.-")
		self.assertEqual(series["reqd"], 1)

	def test_fields_are_the_adr_053_list(self):
		self.assertEqual(
			_meta()["field_order"],
			["naming_series", "item", "suggested_quantity", "column_break_status", "status", "connections_tab"],
		)

	def test_item_and_quantity_are_the_desk_fields(self):
		meta = _meta()
		item = _field(meta, "item")
		self.assertEqual(item["fieldtype"], "Link")
		self.assertEqual(item["options"], "Item")
		self.assertEqual(item["label"], "Item")
		self.assertEqual(item["reqd"], 1)
		self.assertFalse(item.get("read_only"))
		self.assertNotIn("fetch_from", item)
		self.assertNotIn("link_filters", item)
		quantity = _field(meta, "suggested_quantity")
		self.assertEqual(quantity["fieldtype"], "Int")
		self.assertEqual(quantity["label"], "Suggested Quantity")
		self.assertEqual(quantity["reqd"], 1)
		self.assertEqual(quantity.get("non_negative"), 1)
		self.assertNotIn("allow_on_submit", quantity)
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
		self.assertEqual(links, {"Item"})

	def test_controller_writes_the_count_and_cancel_sets_status(self):
		source = DOC_PY.read_text(encoding="utf-8")
		self.assertIn("def validate(self):", source)
		self.assertIn("def before_submit(self):", source)
		self.assertIn("self._apply(submitting=False)", source)
		self.assertIn("self._apply(submitting=True)", source)
		self.assertIn("evaluate_parts_demand_suggestion", source)
		self.assertIn("self.status = decision.status", source)
		self.assertIn("self.item = decision.item", source)
		self.assertIn("self.suggested_quantity = decision.suggested_quantity", source)
		self.assertIn('frappe.db.exists("Item"', source)
		self.assertIn('db_set("status"', source)
		cancel_body = source.split("def on_cancel", 1)[1].split("def _apply", 1)[0]
		self.assertNotIn("self.item", cancel_body)
		self.assertNotIn("suggested_quantity", cancel_body)
		for word in CONTROLLER_BANNED:
			self.assertNotIn(word, source)
		self.assertNotIn("import frappe", RULES_PY.read_text(encoding="utf-8"))

	def test_permissions_are_system_manager_and_stock_manager(self):
		rows = _meta()["permissions"]
		self.assertEqual([row["role"] for row in rows], ["System Manager", "Stock Manager"])
		for row in rows:
			for key in ("read", "write", "create", "submit", "cancel", "amend"):
				self.assertEqual(row[key], 1)
			self.assertNotIn("if_owner", row)
		by_role = {row["role"]: row for row in rows}
		self.assertEqual(by_role["System Manager"]["delete"], 1)
		self.assertFalse(by_role["Stock Manager"].get("delete"))

	def test_no_new_module_hook_or_workshop_load(self):
		modules = [
			line.strip() for line in MODULES_TXT.read_text(encoding="utf-8").splitlines() if line.strip()
		]
		self.assertEqual(
			modules,
			["AutoDS", "Vehicle Sales", "Service", "Spareparts", "Sales and Pricing", "Principal Management"],
		)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("Parts Demand Suggestion", hooks)
		self.assertNotIn("parts_demand_suggestion", hooks)
		self.assertFalse((APP / "desktop_icon" / "parts_demand_suggestion.json").exists())
		self.assertFalse((APP / "service" / "doctype" / "workshop_load").exists())
		self.assertNotIn("Parts Demand Suggestion", VEHICLE_WORKSPACE.read_text(encoding="utf-8"))
		self.assertNotIn("Parts Demand Suggestion", SERVICE_WORKSPACE.read_text(encoding="utf-8"))
		self.assertNotIn("Workshop Load", WORKSPACE.read_text(encoding="utf-8"))

	def test_workspace_adds_one_shortcut_after_sales_invoice(self):
		workspace = json.loads(WORKSPACE.read_text(encoding="utf-8"))
		labels = [row["label"] for row in workspace["shortcuts"]]
		added_label = labels.index("Parts Demand Suggestion")
		self.assertEqual(labels[added_label - 1], "Sales Invoice")
		added = workspace["shortcuts"][added_label]
		self.assertEqual(added["type"], "DocType")
		self.assertEqual(added["link_to"], "Parts Demand Suggestion")
		self.assertEqual(added["doc_view"], "List")
		self.assertEqual(added["color"], "Grey")
		self.assertEqual(added["stats_filter"], "[]")
		content = json.loads(workspace["content"])
		ids = [block["id"] for block in content]
		added_at = ids.index("sp_sc5")
		self.assertEqual(ids[added_at - 1], "sp_sc4")
		self.assertLess(added_at, ids.index("sp_h_ms"))
		block = content[added_at]
		self.assertEqual(block["type"], "shortcut")
		self.assertEqual(block["data"]["shortcut_name"], "Parts Demand Suggestion")
		self.assertEqual(block["data"]["col"], 3)
		by_id = {item["id"]: item for item in content}
		self.assertEqual(by_id["sp_sc4"]["data"]["shortcut_name"], "Sales Invoice")
		self.assertEqual(by_id["sp_sc4"]["data"]["col"], 3)
		self.assertEqual(by_id["sp_h_ms"]["data"]["col"], 12)

	def test_page_names_the_count(self):
		page = PAGE.read_text(encoding="utf-8")
		self.assertIn("Suggested Quantity is required.", page)
		self.assertIn("Item is required.", page)
		self.assertIn("Draft, then Submitted.", page)
		self.assertNotIn("Sales Invoice", page)
		self.assertNotIn("₱", page)

	def test_adr_053_is_in_both_logs(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-053 — Parts Demand Suggestion field list", text)


class TestPartsDemandSuggestionRules(unittest.TestCase):
	def test_save_keeps_the_count(self):
		decision = _suggestion()
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.item, "OIL-FILTER")
		self.assertEqual(decision.suggested_quantity, 4)
		self.assertIsInstance(decision.suggested_quantity, int)

	def test_zero_is_a_count(self):
		for quantity in (0, "0", 0.0):
			self.assertEqual(_suggestion(suggested_quantity=quantity).suggested_quantity, 0)

	def test_digit_text_and_whole_float_become_an_int(self):
		self.assertEqual(_suggestion(suggested_quantity="  12  ").suggested_quantity, 12)
		self.assertEqual(_suggestion(suggested_quantity=8.0).suggested_quantity, 8)

	def test_whitespace_on_the_item_is_stripped(self):
		self.assertEqual(_suggestion(item="  OIL-FILTER  ").item, "OIL-FILTER")

	def test_item_is_required(self):
		for item in ("", "  ", None):
			with self.assertRaises(PartsDemandSuggestionError) as raised:
				_suggestion(item=item, item_found=False)
			self.assertEqual(str(raised.exception), "Item is required.")

	def test_missing_item_raises(self):
		with self.assertRaises(PartsDemandSuggestionError) as raised:
			_suggestion(item="MISSING", item_found=False)
		self.assertEqual(str(raised.exception), "Item was not found.")

	def test_blank_quantity_raises(self):
		for quantity in (None, "", "  ", False):
			with self.assertRaises(PartsDemandSuggestionError) as raised:
				_suggestion(suggested_quantity=quantity)
			self.assertEqual(str(raised.exception), "Suggested Quantity is required.")

	def test_negative_quantity_raises(self):
		with self.assertRaises(PartsDemandSuggestionError) as raised:
			_suggestion(suggested_quantity=-1)
		self.assertEqual(str(raised.exception), "Suggested Quantity must be a whole number of zero or more.")

	def test_fractional_quantity_raises(self):
		for quantity in (1.5, "1.5", "four"):
			with self.assertRaises(PartsDemandSuggestionError) as raised:
				_suggestion(suggested_quantity=quantity)
			self.assertEqual(
				str(raised.exception),
				"Suggested Quantity must be a whole number of zero or more.",
			)

	def test_blank_status_returns_draft(self):
		self.assertEqual(_suggestion(status="").status, DRAFT)
		self.assertEqual(_suggestion(status=None).status, DRAFT)

	def test_draft_cannot_be_labeled_submitted(self):
		with self.assertRaises(PartsDemandSuggestionError) as raised:
			_suggestion(status=SUBMITTED)
		self.assertEqual(
			str(raised.exception),
			"A draft Parts Demand Suggestion stays Draft until it is submitted.",
		)

	def test_submitting_returns_submitted_and_keeps_the_count(self):
		decision = _suggestion(submitting=True)
		self.assertEqual(decision.status, SUBMITTED)
		self.assertEqual(decision.suggested_quantity, 4)

	def test_submitted_docstatus_returns_submitted(self):
		self.assertEqual(_suggestion(docstatus=1, status=DRAFT).status, SUBMITTED)

	def test_cancelled_docstatus_returns_draft_and_the_count(self):
		decision = _suggestion(docstatus=2, status=SUBMITTED)
		self.assertEqual(decision.status, DRAFT)
		self.assertEqual(decision.item, "OIL-FILTER")
		self.assertEqual(decision.suggested_quantity, 4)

	def test_rules_do_not_import_frappe(self):
		rules = RULES_PY.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("sys.modules", rules)


if __name__ == "__main__":
	unittest.main()

# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Repair Estimate conversion copies valid concern rows. ADR-167.

This file reads the controllers, the form script, and the decision logs,
and it imports ``estimate_concern_copy``, which does not import Frappe.
"""

import ast
import unittest
from pathlib import Path

from autods.service.estimate_concern_copy import (
	concern_row_is_valid,
	copied_concern_rows,
	copied_diagnostic_rows,
	diagnostic_row_is_valid,
)

SERVICE = Path(__file__).resolve().parent
REPO = SERVICE.parents[1]
RULES = SERVICE / "estimate_concern_copy.py"
ESTIMATE = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.py"
ESTIMATE_JS = SERVICE / "doctype" / "repair_estimate" / "repair_estimate.js"
ORDER = SERVICE / "doctype" / "repair_order" / "repair_order.py"
HOOKS = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


def _method(source, name, class_name=None):
	tree = ast.parse(source)
	nodes = tree.body
	if class_name:
		nodes = []
		for node in tree.body:
			if isinstance(node, ast.ClassDef) and node.name == class_name:
				nodes = node.body
				break
	for node in nodes:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			return ast.get_source_segment(source, node)
	raise AssertionError(f"{name} is missing")


class TestEstimateConcernCopy(unittest.TestCase):
	def test_a_blank_concern_row_is_not_valid(self):
		self.assertFalse(concern_row_is_valid({}))
		self.assertFalse(
			concern_row_is_valid(
				{
					"customer_concern": "  ",
					"concern_category": "",
					"concern": None,
					"description": "Engine noise",
					"notes": "",
				}
			)
		)

	def test_a_customer_concern_or_code_is_valid(self):
		self.assertTrue(concern_row_is_valid({"customer_concern": "Engine knocking"}))
		self.assertTrue(concern_row_is_valid({"concern": "ENG-NOISE"}))
		self.assertTrue(concern_row_is_valid({"notes": "Started this morning"}))

	def test_copy_keeps_valid_rows_and_skips_blank_rows(self):
		rows = [
			{
				"customer_concern": "Engine knocking",
				"concern_category": "ENGINE",
				"concern": "ENG-NOISE",
				"description": "Engine noise",
				"notes": "On cold start",
			},
			{"customer_concern": "", "concern_category": "", "concern": "", "notes": ""},
			{
				"customer_concern": "Aircon not cooling",
				"concern_category": "HVAC",
				"concern": "AC-COOL",
				"description": "",
				"notes": "",
			},
		]
		copied = copied_concern_rows(rows)
		self.assertEqual(len(copied), 2)
		self.assertEqual(copied[0]["customer_concern"], "Engine knocking")
		self.assertEqual(copied[0]["concern"], "ENG-NOISE")
		self.assertEqual(copied[0]["notes"], "On cold start")
		self.assertEqual(copied[1]["customer_concern"], "Aircon not cooling")
		self.assertEqual(copied[1]["description"], "")

	def test_copy_keeps_valid_diagnostic_rows(self):
		self.assertFalse(diagnostic_row_is_valid({"customer_concern": "", "diagnostic": ""}))
		copied = copied_diagnostic_rows(
			[
				{
					"customer_concern": "Engine knocking",
					"concern": "ENG-NOISE",
					"diagnostic": "LOW-OIL",
					"notes": "Check level",
				},
				{"customer_concern": "", "concern": "", "diagnostic": "", "notes": ""},
			]
		)
		self.assertEqual(len(copied), 1)
		self.assertEqual(copied[0]["diagnostic"], "LOW-OIL")

	def test_conversion_reloads_the_estimate_and_copies_valid_rows(self):
		source = ESTIMATE.read_text(encoding="utf-8")
		create = _method(source, "create_repair_order", "RepairEstimate")
		copy = _method(source, "_copy_concerns_and_diagnostics", "RepairEstimate")
		ensure = _method(source, "_ensure_order_concerns", "RepairEstimate")
		wrapper = _method(source, "create_repair_order")
		self.assertIn("self.reload()", create)
		self.assertLess(create.index("self.reload()"), create.index("self.docstatus != 1"))
		self.assertIn("_copy_concerns_and_diagnostics", create)
		self.assertLess(create.index("_copy_concerns_and_diagnostics"), create.index("ro.insert"))
		self.assertIn("_ensure_order_concerns", create)
		self.assertLess(create.index("ro.insert()"), create.index("_ensure_order_concerns"))
		self.assertIn("copied_concern_rows", copy)
		self.assertIn("copied_diagnostic_rows", copy)
		self.assertIn("Repair Concern", copy)
		self.assertIn("repair_order.save()", ensure)
		self.assertIn("frappe.get_doc", wrapper)
		self.assertNotIn("get_user_default", create)

	def test_new_repair_order_copies_missing_estimate_concerns(self):
		source = ORDER.read_text(encoding="utf-8")
		before_insert = _method(source, "before_insert", "RepairOrder")
		copy = _method(source, "_copy_estimate_concerns_if_missing", "RepairOrder")
		self.assertIn("_copy_estimate_concerns_if_missing", before_insert)
		self.assertIn("copied_concern_rows", copy)
		self.assertIn("copied_diagnostic_rows", copy)
		self.assertIn("Repair Estimate", copy)
		self.assertIn('self.append("concerns"', copy)
		self.assertNotIn("get_user_default", copy)

	def test_form_creates_the_order_from_the_stored_estimate(self):
		script = ESTIMATE_JS.read_text(encoding="utf-8")
		self.assertIn(
			"autods.service.doctype.repair_estimate.repair_estimate.create_repair_order",
			script,
		)
		self.assertIn("Creating Repair Order", script)
		self.assertNotIn("doc: frm.doc,\n\t\t\t\t\tmethod: 'create_repair_order'", script)

	def test_helper_does_not_import_frappe(self):
		rules = RULES.read_text(encoding="utf-8")
		for banned in ("import frappe", "session.user", "get_user_default", "sys.modules"):
			self.assertNotIn(banned, rules)
		self.assertNotIn("estimate_concern_copy", HOOKS.read_text(encoding="utf-8"))

	def test_adr_167_records_the_concern_copy(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-166"), text.index("## ADR-167"))
			self.assertIn("## ADR-167 — Repair Estimate concern copy", text)
			self.assertIn("valid Concern rows", text)
			self.assertIn("blank concern row is skipped", text)


if __name__ == "__main__":
	unittest.main()

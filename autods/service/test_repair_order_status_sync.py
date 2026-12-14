# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Submitted Repair Orders are not left as Draft.

This file reads the controller and imports ``repair_order_status_rules``,
which does not import Frappe. It does not replace a Frappe module and it does
not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.repair_order_status_rules import (
	AMBIGUOUS_STATUS_NAMES,
	CANCELLED_STATUS_UPDATE,
	SUBMITTED_STATUS_UPDATE,
	RepairOrderStatusError,
	status_for_cancel,
	status_for_submit,
	status_for_validate,
)

SERVICE = Path(__file__).resolve().parent
REPAIR_PY = SERVICE / "doctype" / "repair_order" / "repair_order.py"
RULES_PY = SERVICE / "repair_order_status_rules.py"
PATCH_PY = SERVICE.parent / "patches" / "post_model_sync" / "sync_repair_order_status.py"
PATCHES_TXT = SERVICE.parent / "patches.txt"
HOOKS_PY = SERVICE.parent / "hooks.py"
DECISION_LOGS = (
	SERVICE.parents[1] / "docs" / "autods" / "DECISION_LOG.md",
	SERVICE.parents[1] / "docs" / "project" / "DECISION_LOG.md",
)


class TestRepairOrderStatusTransitions(unittest.TestCase):
	def test_submit_sets_submitted_and_keeps_completed(self):
		self.assertEqual(status_for_submit("Draft"), "Submitted")
		self.assertEqual(status_for_submit(None), "Submitted")
		self.assertEqual(status_for_submit("Submitted"), "Submitted")
		self.assertEqual(status_for_submit("Completed"), "Completed")
		with self.assertRaises(RepairOrderStatusError):
			status_for_submit("Cancelled")

	def test_cancel_sets_cancelled(self):
		self.assertEqual(status_for_cancel(), "Cancelled")

	def test_draft_rejects_submitted_and_cancelled(self):
		self.assertEqual(status_for_validate(0, "Draft"), "Draft")
		self.assertEqual(status_for_validate(0, "Completed"), "Completed")
		self.assertEqual(status_for_validate(0, None), "Draft")
		for current in ("Submitted", "Cancelled"):
			with self.assertRaises(RepairOrderStatusError):
				status_for_validate(0, current)

	def test_first_submit_still_allows_draft_until_before_submit(self):
		self.assertEqual(status_for_validate(1, "Draft", previous_docstatus=0), "Draft")
		self.assertEqual(status_for_validate(1, "Completed", previous_docstatus=0), "Completed")

	def test_submitted_document_cannot_return_to_draft(self):
		self.assertEqual(status_for_validate(1, "Submitted", previous_docstatus=1), "Submitted")
		self.assertEqual(status_for_validate(1, "Completed", previous_docstatus=1), "Completed")
		with self.assertRaises(RepairOrderStatusError):
			status_for_validate(1, "Draft", previous_docstatus=1)
		with self.assertRaises(RepairOrderStatusError):
			status_for_validate(1, "Cancelled", previous_docstatus=1)

	def test_rules_do_not_import_frappe(self):
		source = RULES_PY.read_text(encoding="utf-8")
		tree = ast.parse(source)
		for node in ast.walk(tree):
			if isinstance(node, ast.Import):
				names = [alias.name.split(".")[0] for alias in node.names]
			elif isinstance(node, ast.ImportFrom):
				names = [(node.module or "").split(".")[0]]
			else:
				continue
			self.assertNotIn("frappe", names)
		for banned in ("set_value", "insert(", "commit(", "session.user", "GR000000003"):
			self.assertNotIn(banned, source)


class TestRepairOrderStatusController(unittest.TestCase):
	def test_submit_and_cancel_write_status_outside_validate(self):
		source = REPAIR_PY.read_text(encoding="utf-8")
		validate = _method(source, "validate")
		self.assertNotIn("self.status", validate)
		self.assertIn("check_repair_order_facts(", validate)
		self.assertIn("_check_repair_order_status", validate)
		before = _method(source, "before_submit")
		self.assertLess(before.index("require_entry_gate_pass"), before.index("status_for_submit"))
		self.assertIn("self.status = status_for_submit(self.status)", before)
		cancel = _method(source, "before_cancel")
		self.assertIn("self.status = status_for_cancel()", cancel)
		invoice = _function(source, "make_sales_invoice")
		self.assertNotIn("self.status", invoice)
		self.assertNotIn("status_for_submit", invoice)
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("status_for_submit", hooks)
		self.assertNotIn("repair_order_status_rules", hooks)

	def test_migration_fixes_known_rows_and_leaves_completed(self):
		self.assertIn("docstatus = 1", SUBMITTED_STATUS_UPDATE)
		self.assertIn("'Draft'", SUBMITTED_STATUS_UPDATE)
		self.assertNotIn("Completed", SUBMITTED_STATUS_UPDATE)
		self.assertIn("docstatus = 2", CANCELLED_STATUS_UPDATE)
		self.assertNotIn("Completed", CANCELLED_STATUS_UPDATE)
		self.assertTrue(AMBIGUOUS_STATUS_NAMES.lower().startswith("select"))
		self.assertNotIn("update", AMBIGUOUS_STATUS_NAMES.lower())
		patch = PATCH_PY.read_text(encoding="utf-8")
		self.assertIn("SUBMITTED_STATUS_UPDATE", patch)
		self.assertIn("CANCELLED_STATUS_UPDATE", patch)
		self.assertIn("AMBIGUOUS_STATUS_NAMES", patch)
		self.assertNotIn("commit(", patch)
		self.assertNotIn("GR000000003", patch)
		patches = PATCHES_TXT.read_text(encoding="utf-8")
		self.assertIn("autods.patches.post_model_sync.sync_repair_order_status", patches)

	def test_adr_069_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-069 — Repair Order submitted status", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


def _method(source, name):
	tree = ast.parse(source)
	for node in tree.body:
		if not isinstance(node, ast.ClassDef):
			continue
		for item in node.body:
			if isinstance(item, ast.FunctionDef) and item.name == name:
				segment = ast.get_source_segment(source, item)
				if segment is None:
					raise AssertionError(name)
				return segment
	raise AssertionError(name)


def _function(source, name):
	tree = ast.parse(source)
	for node in tree.body:
		if isinstance(node, ast.FunctionDef) and node.name == name:
			segment = ast.get_source_segment(source, node)
			if segment is None:
				raise AssertionError(name)
			return segment
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()

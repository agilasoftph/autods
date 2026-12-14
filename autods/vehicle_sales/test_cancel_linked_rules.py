# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.cancel_linked_rules import cancel_submitted, finish_source_cancel

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "vehicle_sales" / "cancel_linked_rules.py"
RECEIVING = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
DELIVERY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
HOOKS = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)


class TestCancelLinkedRules(unittest.TestCase):
	def test_successful_cancel_returns_only_after_both(self):
		calls = []

		def journal():
			calls.append("journal")

		def ledger():
			calls.append("ledger")

		self.assertTrue(cancel_submitted(1, journal))
		calls.clear()
		self.assertEqual(finish_source_cancel(journal, ledger), "cancelled")
		self.assertEqual(calls, ["journal", "ledger"])

	def test_journal_cancel_failure_leaves_source_uncancelled(self):
		calls = []

		def journal():
			raise RuntimeError("journal cancel failed")

		def ledger():
			calls.append("ledger")

		with self.assertRaises(RuntimeError):
			finish_source_cancel(journal, ledger)
		self.assertEqual(calls, [])

	def test_cost_ledger_cancel_failure_leaves_source_uncancelled(self):
		calls = []

		def journal():
			calls.append("journal")

		def ledger():
			raise RuntimeError("ledger cancel failed")

		with self.assertRaises(RuntimeError):
			finish_source_cancel(journal, ledger)
		self.assertEqual(calls, ["journal"])

	def test_unsubmitted_link_is_not_cancelled(self):
		calls = []

		def cancel():
			calls.append("cancel")

		self.assertFalse(cancel_submitted(0, cancel))
		self.assertFalse(cancel_submitted(2, cancel))
		self.assertFalse(cancel_submitted(None, cancel))
		self.assertEqual(calls, [])

	def test_controllers_do_not_catch_cancel_failures(self):
		for path in (RECEIVING, DELIVERY):
			tree = ast.parse(path.read_text())
			before = _method(tree, "before_cancel")
			on_cancel = _method(tree, "on_cancel")
			self.assertLess(_call_line(before, "finish_source_cancel"), _status_line(before))
			self.assertIsNone(_call_line(on_cancel, "finish_source_cancel"))
			self.assertIsNone(_call_line(on_cancel, "_cancel_journal_entry"))
			self.assertIsNone(_call_line(on_cancel, "_cancel_cost_ledger"))
			for name in ("_cancel_journal_entry", "_cancel_cost_ledger"):
				method = _method(tree, name)
				self.assertFalse(any(isinstance(node, ast.Try) for node in ast.walk(method)))
				segment = ast.get_source_segment(path.read_text(), method)
				self.assertNotIn("log_error", segment)
				self.assertNotIn("commit", segment)
				self.assertIsNotNone(_call_line(method, "cancel_submitted"))

	def test_rules_do_not_set_a_vehicle_status_or_commit(self):
		source = RULES.read_text()
		self.assertNotIn("import frappe", source)
		self.assertNotIn("session.user", source)
		self.assertNotIn("commit", source)
		for status in ("Available", "Reserved", "Sold", "Received", "Delivered"):
			self.assertNotIn(status, source)
		self.assertNotIn("cancel_linked_rules", HOOKS.read_text())

	def test_adr_072_records_the_cancel_stop(self):
		for path in DECISION_LOGS:
			text = path.read_text()
			self.assertIn("## ADR-072", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


def _method(tree, name):
	for node in tree.body:
		if isinstance(node, ast.ClassDef):
			for item in node.body:
				if isinstance(item, ast.FunctionDef) and item.name == name:
					return item
	raise AssertionError(name)


def _call_line(fn, name):
	for node in ast.walk(fn):
		if not isinstance(node, ast.Call):
			continue
		func = node.func
		called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
		if called == name:
			return node.lineno
	return None


def _status_line(fn):
	for node in fn.body:
		if isinstance(node, ast.Assign):
			for target in node.targets:
				if isinstance(target, ast.Attribute) and target.attr == "status":
					return node.lineno
	raise AssertionError("status")


if __name__ == "__main__":
	unittest.main()

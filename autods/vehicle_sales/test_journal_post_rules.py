# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""A journal insert or submit failure leaves the source unsubmitted.

This file reads the controllers as text and imports ``journal_post_rules``,
which does not import Frappe. It does not replace a Frappe module and it does
not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.journal_post_rules import apply_source_posting

REPO = Path(__file__).resolve().parents[2]
RECEIVING_PY = REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_receiving" / "vehicle_receiving.py"
DELIVERY_PY = (
	REPO / "autods" / "vehicle_sales" / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
RULES_PY = REPO / "autods" / "vehicle_sales" / "journal_post_rules.py"
HOOKS_PY = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
DRAFT_ON_FAILURE = "created in Draft state due to a posting error."


def _blank_source():
	return {
		"docstatus": 0,
		"journal_entry": None,
		"vehicle_complete": False,
		"ledger_complete": False,
	}


class TestJournalPostOutcome(unittest.TestCase):
	def test_insert_failure_leaves_the_source_unsubmitted(self):
		source = _blank_source()

		def insert():
			raise RuntimeError("journal insert failed")

		def submit(name):
			raise AssertionError(name)

		with self.assertRaises(RuntimeError):
			apply_source_posting(source, None, insert, submit)

		self.assertEqual(source["docstatus"], 0)
		self.assertIsNone(source["journal_entry"])
		self.assertFalse(source["vehicle_complete"])
		self.assertFalse(source["ledger_complete"])

	def test_submit_failure_leaves_the_source_unsubmitted(self):
		source = _blank_source()
		submitted = []

		def insert():
			return "JE-1"

		def submit(name):
			submitted.append(name)
			raise RuntimeError("journal submit failed")

		with self.assertRaises(RuntimeError):
			apply_source_posting(source, None, insert, submit)

		self.assertEqual(submitted, ["JE-1"])
		self.assertEqual(source["docstatus"], 0)
		self.assertIsNone(source["journal_entry"])
		self.assertFalse(source["vehicle_complete"])
		self.assertFalse(source["ledger_complete"])

	def test_successful_post_marks_the_source_once(self):
		source = _blank_source()
		calls = []

		def insert():
			calls.append("insert")
			return "JE-1"

		def submit(name):
			calls.append(name)

		apply_source_posting(source, None, insert, submit)

		self.assertEqual(source["docstatus"], 1)
		self.assertEqual(source["journal_entry"], "JE-1")
		self.assertTrue(source["vehicle_complete"])
		self.assertTrue(source["ledger_complete"])

		apply_source_posting(source, source["journal_entry"], insert, submit)

		self.assertEqual(calls, ["insert", "JE-1"])
		self.assertEqual(source["journal_entry"], "JE-1")
		self.assertEqual(source["docstatus"], 1)


class TestJournalPostControllers(unittest.TestCase):
	def test_rules_do_not_import_frappe_or_commit(self):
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
		for banned in ("set_value", ".insert(", "commit(", "session.user", "db.commit"):
			self.assertNotIn(banned, source)

	def test_receiving_and_delivery_let_the_journal_error_stop_submit(self):
		hooks = HOOKS_PY.read_text(encoding="utf-8")
		self.assertNotIn("run_journal_post", hooks)
		self.assertNotIn("journal_post_rules", hooks)
		for path, journal_method, ledger_call in (
			(RECEIVING_PY, "_post_journal_entry", "_post_cost_ledger"),
			(DELIVERY_PY, "_post_cogs_journal_entry", "_post_cogs_cost_ledger"),
		):
			source = path.read_text(encoding="utf-8")
			self.assertNotIn("db.commit", source)
			self.assertNotIn(DRAFT_ON_FAILURE, source)
			submit = _method(source, "on_submit")
			journal_at = submit.index(journal_method)
			self.assertLess(submit.index(ledger_call), journal_at)
			self.assertLess(journal_at, submit.index('db_set("vehicle_cost_ledger"'))
			self.assertLess(journal_at, submit.index('db_set("journal_entry"'))
			self.assertLess(journal_at, submit.index("_update_vehicle_unit_links"))
			journal = _method(source, journal_method)
			self.assertIn("run_journal_post", journal)
			self.assertIn("_check_journal_accounts", journal)
			self.assertLess(journal.index("_check_journal_accounts"), journal.index("run_journal_post"))
			self.assertNotIn("log_error", journal)
			function = _function(ast.parse(source), journal_method)
			self.assertFalse(any(isinstance(node, ast.Try) for node in ast.walk(function)))

	def test_adr_068_leaves_the_later_items(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-068 — Journal failure stops the source", text)
			self.assertIn("AUTODS-006 through AUTODS-009", text)
			self.assertIn("AUTODS-005 through AUTODS-009", text)


def _method(source, name):
	return ast.get_source_segment(source, _function(ast.parse(source), name))


def _function(tree, name):
	for node in tree.body:
		if not isinstance(node, ast.ClassDef):
			continue
		for item in node.body:
			if isinstance(item, ast.FunctionDef) and item.name == name:
				return item
	raise AssertionError(name)


if __name__ == "__main__":
	unittest.main()

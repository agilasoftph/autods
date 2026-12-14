# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""The delivery COGS journal uses the cost-ledger amount.

This file does not import Frappe. It reads the delivery controller as text.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.cogs_journal import cogs_journal_amount

CONTROLLER = (
	Path(__file__).resolve().parent / "doctype" / "vehicle_delivery_note" / "vehicle_delivery_note.py"
)
DRAFT_ON_SUBMIT = "COGS Journal Entry created in Draft state due to a posting error."


class _Ledger:
	def __init__(self, amount, current_cost):
		self.amount = amount
		self.current_cost = current_cost


class TestCogsJournalAmount(unittest.TestCase):
	def test_ledger_amount_is_used_when_current_cost_is_zero(self):
		stub = _Ledger(150000, 0)
		self.assertEqual(cogs_journal_amount(stub), 150000.00)
		self.assertEqual(
			cogs_journal_amount({"amount": 150000, "current_cost": 0}),
			150000.00,
		)

	def test_missing_ledger_returns_none(self):
		self.assertIsNone(cogs_journal_amount(None))

	def test_missing_amount_returns_none(self):
		self.assertIsNone(cogs_journal_amount({}))
		self.assertIsNone(cogs_journal_amount({"amount": None, "current_cost": 150000}))
		self.assertIsNone(cogs_journal_amount(_Ledger(None, 150000)))

	def test_zero_amount_returns_none(self):
		self.assertIsNone(cogs_journal_amount({"amount": 0, "current_cost": 150000}))

	def test_negative_amount_returns_none(self):
		self.assertIsNone(cogs_journal_amount({"amount": -1, "current_cost": 150000}))

	def test_journal_method_uses_the_ledger_amount(self):
		source = CONTROLLER.read_text(encoding="utf-8")
		function = _method(ast.parse(source), "_post_cogs_journal_entry")
		body = ast.get_source_segment(source, function)
		self.assertIsNotNone(body)
		self.assertTrue(_calls_with(function, "cogs_journal_amount", "ledger"))
		self.assertIn("auto_post_je", body)
		self.assertLess(body.index("auto_post_je"), body.index("cogs_journal_amount"))
		self.assertFalse(_calls(function, "_get_vehicle_cost"))
		self.assertFalse(_calls(function, "get_value"))
		self.assertIn('"account": self.cogs_account', body)
		self.assertIn('"debit_in_account_currency"', body)
		self.assertIn('"account": self.vehicle_inventory_account', body)
		self.assertIn('"credit_in_account_currency"', body)
		self.assertLess(body.index("self.cogs_account"), body.index("self.vehicle_inventory_account"))
		self.assertNotIn(DRAFT_ON_SUBMIT, body)
		self.assertIn("run_journal_post", body)
		self.assertFalse(any(isinstance(node, ast.Try) for node in ast.walk(function)))


def _method(tree, name):
	for node in tree.body:
		if not isinstance(node, ast.ClassDef):
			continue
		for item in node.body:
			if isinstance(item, ast.FunctionDef) and item.name == name:
				return item
	raise AssertionError(name)


def _calls_with(function, function_name, argument_name):
	for node in ast.walk(function):
		if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
			continue
		if node.func.id != function_name or len(node.args) != 1:
			continue
		if isinstance(node.args[0], ast.Name) and node.args[0].id == argument_name:
			return True
	return False


def _calls(function, function_name):
	for node in ast.walk(function):
		if not isinstance(node, ast.Call):
			continue
		called = node.func
		name = called.id if isinstance(called, ast.Name) else getattr(called, "attr", None)
		if name == function_name:
			return True
	return False

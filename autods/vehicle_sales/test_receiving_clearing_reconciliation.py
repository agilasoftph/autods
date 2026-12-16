# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving clearing comparison follows ADR-083.

This file reads source and imports ``receiving_clearing_reconciliation``, which
does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from decimal import Decimal
from pathlib import Path

from autods.vehicle_sales.receiving_clearing_reconciliation import reconcile_receiving_clearing
from autods.vehicle_sales.vehicle_unit_ownership_rules import CUSTOMER, DEALERSHIP

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "vehicle_sales" / "receiving_clearing_reconciliation.py"
REPORT = REPO / "autods" / "vehicle_sales" / "receiving_clearing_reconciliation_report.py"
HOOKS = REPO / "autods" / "hooks.py"
DECISION_LOGS = (
	REPO / "docs" / "autods" / "DECISION_LOG.md",
	REPO / "docs" / "project" / "DECISION_LOG.md",
)
_WRITE_CALLS = {
	"set_value",
	"insert",
	"save",
	"submit",
	"cancel",
	"commit",
	"add_entry",
	"sql",
	"db_set",
	"set_single_value",
	"rename_doc",
	"delete",
	"recompute_vehicle_unit_cost",
	"update_current_cost",
}


def _receiving(name, company, unit, cost="100.00", journal="JE-1", clearing="Clearing"):
	return {
		"name": name,
		"docstatus": 1,
		"company": company,
		"vehicle_unit": unit,
		"journal_entry": journal,
		"stock_received_but_not_billed": clearing,
		"total_cost": cost,
	}


def _unit(name, company, ownership=DEALERSHIP):
	return {"name": name, "ownership": ownership, "company": company}


def _line(journal, account, company, debit=0, credit=0, docstatus=1):
	return {
		"journal_entry": journal,
		"account": account,
		"company": company,
		"debit": debit,
		"credit": credit,
		"docstatus": docstatus,
	}


def _match(company, amount, name, unit, journal):
	return reconcile_receiving_clearing(
		_receiving(name, company, unit, cost=amount, journal=journal),
		_unit(unit, company),
		[
			_line(journal, "Inventory", company, debit=amount),
			_line(journal, "Clearing", company, credit=amount),
		],
	)


def _calls(source):
	names = set()
	for node in ast.walk(ast.parse(source)):
		if not isinstance(node, ast.Call):
			continue
		func = node.func
		if isinstance(func, ast.Name):
			names.add(func.id)
		elif isinstance(func, ast.Attribute):
			names.add(func.attr)
	return names


class TestReceivingClearingReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = _match("A", "100.00", "RCV-A", "UNIT-A", "JE-A")
		company_b = _match("B", "80.50", "RCV-B", "UNIT-B", "JE-B")
		for result, cost in ((company_a, "100.00"), (company_b, "80.50")):
			self.assertTrue(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.mismatches, ())
			self.assertEqual(result.received_cost, Decimal(cost))
			self.assertEqual(result.clearing_credit, Decimal(cost))

	def test_clearing_credit_mismatch(self):
		result = reconcile_receiving_clearing(
			_receiving("RCV-A", "A", "UNIT-A"),
			_unit("UNIT-A", "A"),
			[
				_line("JE-1", "Inventory", "A", debit="100.00"),
				_line("JE-1", "Clearing", "A", credit="70.00"),
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn(
			"Received cost does not match the Stock Received But Not Billed credit.",
			result.mismatches,
		)
		self.assertEqual(result.received_cost, Decimal("100.00"))
		self.assertEqual(result.clearing_credit, Decimal("70.00"))

	def test_inventory_debit_is_not_the_clearing_amount(self):
		result = reconcile_receiving_clearing(
			_receiving("RCV-A", "A", "UNIT-A"),
			_unit("UNIT-A", "A"),
			[_line("JE-1", "Inventory", "A", debit="100.00")],
		)
		self.assertTrue(result.mismatch)
		self.assertEqual(result.clearing_credit, Decimal("0.00"))
		self.assertIn("Journal Entry JE-1 has no submitted line on Clearing for A.", result.mismatches)

	def test_blank_ownership_customer_and_draft_are_not_sources(self):
		receiving = _receiving("RCV-A", "A", "UNIT-A")
		lines = [
			_line("JE-1", "Inventory", "A", debit="100.00"),
			_line("JE-1", "Clearing", "A", credit="20.00"),
		]
		blank = reconcile_receiving_clearing(receiving, _unit("UNIT-A", "A", ownership="  "), lines)
		customer = reconcile_receiving_clearing(receiving, _unit("UNIT-A", "Beta", ownership=CUSTOMER), lines)
		missing_company = reconcile_receiving_clearing(receiving, _unit("UNIT-A", "  "), lines)
		draft = dict(receiving)
		draft["docstatus"] = 0
		not_submitted = reconcile_receiving_clearing(draft, _unit("UNIT-A", "A"), lines)
		for result in (blank, customer, missing_company, not_submitted):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertIsNone(result.received_cost)
			self.assertEqual(result.mismatches, ())
		self.assertNotIn("A", repr(blank))
		self.assertNotIn("Beta", repr(customer))
		self.assertNotIn("A", repr(missing_company))

	def test_other_company_journal_is_not_the_source(self):
		result = reconcile_receiving_clearing(
			_receiving("RCV-A", "A", "UNIT-A", journal="JE-A"),
			_unit("UNIT-A", "A"),
			[
				_line("JE-A", "Clearing", "A", credit="100.00"),
				_line("JE-A", "Inventory", "A", debit="100.00"),
				_line("JE-B", "Clearing", "B", credit="40.00"),
				_line("JE-A", "Clearing", "A", credit="50.00", docstatus=0),
			],
		)
		self.assertFalse(result.mismatch)
		self.assertEqual(result.clearing_credit, Decimal("100.00"))
		self.assertEqual(result.received_cost, Decimal("100.00"))

	def test_other_company_line_on_the_same_journal_is_reported(self):
		result = reconcile_receiving_clearing(
			_receiving("RCV-A", "A", "UNIT-A"),
			_unit("UNIT-A", "A"),
			[
				_line("JE-1", "Clearing", "A", credit="100.00"),
				_line("JE-1", "Clearing", "B", credit="40.00"),
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Journal Entry JE-1 belongs to B, not A.", result.mismatches)
		self.assertEqual(result.clearing_credit, Decimal("100.00"))

	def test_missing_journal_is_a_mismatch_and_nothing_is_written(self):
		result = reconcile_receiving_clearing(
			_receiving("RCV-A", "A", "UNIT-A", journal=""),
			_unit("UNIT-A", "A"),
			[],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Receiving RCV-A has no Journal Entry.", result.mismatches)
		self.assertEqual(result.clearing_credit, Decimal("0.00"))
		self.assertEqual(result.received_cost, Decimal("100.00"))
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("base_cost", rules)
		self.assertNotIn("freight", rules)
		self.assertNotIn("other_landed_cost", rules)
		self.assertNotIn("vehicle_inventory_account", rules)
		self.assertNotIn("Vehicle Cost Ledger", rules)
		self.assertNotIn(DEALERSHIP, report)
		self.assertNotIn(CUSTOMER, report)
		self.assertNotIn("customer", report)
		self.assertIn("reconcile_receiving_clearing", report)
		self.assertIn("limit_page_length=0", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("receiving_clearing_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_083_records_the_clearing_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-082"), text.index("## ADR-083"))
			self.assertIn("Stock Received But Not Billed", text)
			self.assertIn("does not insert a Vehicle Cost Ledger row", text)


if __name__ == "__main__":
	unittest.main()

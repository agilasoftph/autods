# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving cost comparison follows ADR-082.

This file reads source and imports ``receiving_cost_reconciliation``, which
does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from decimal import Decimal
from pathlib import Path

from autods.vehicle_sales.receiving_cost_reconciliation import reconcile_receiving_cost
from autods.vehicle_sales.vehicle_unit_ownership_rules import CUSTOMER, DEALERSHIP

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "vehicle_sales" / "receiving_cost_reconciliation.py"
REPORT = REPO / "autods" / "vehicle_sales" / "receiving_cost_reconciliation_report.py"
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


def _receiving(name, company, unit, cost="100.00", journal="JE-1", ledger="VCL-1"):
	return {
		"name": name,
		"docstatus": 1,
		"company": company,
		"vehicle_unit": unit,
		"journal_entry": journal,
		"vehicle_cost_ledger": ledger,
		"vehicle_inventory_account": "Inventory",
		"total_cost": cost,
	}


def _unit(name, company, ownership=DEALERSHIP):
	return {"name": name, "ownership": ownership, "company": company}


def _ledger(name, unit, company, amount, voucher, cost_type="Base", docstatus=1):
	return {
		"name": name,
		"vehicle_unit": unit,
		"company": company,
		"docstatus": docstatus,
		"cost_type": cost_type,
		"amount": amount,
		"voucher_type": "Vehicle Receiving",
		"voucher_no": voucher,
	}


def _line(journal, account, company, debit=0, credit=0, docstatus=1):
	return {
		"journal_entry": journal,
		"account": account,
		"company": company,
		"debit": debit,
		"credit": credit,
		"docstatus": docstatus,
	}


def _match(company, amount, name, unit, journal, ledger):
	return reconcile_receiving_cost(
		_receiving(name, company, unit, cost=amount, journal=journal, ledger=ledger),
		_unit(unit, company),
		[_ledger(ledger, unit, company, amount, name)],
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


class TestReceivingCostReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = _match("A", "100.00", "RCV-A", "UNIT-A", "JE-A", "VCL-A")
		company_b = _match("B", "80.50", "RCV-B", "UNIT-B", "JE-B", "VCL-B")
		for result, cost in ((company_a, "100.00"), (company_b, "80.50")):
			self.assertTrue(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.mismatches, ())
			self.assertEqual(result.received_cost, Decimal(cost))
			self.assertEqual(result.ledger_cost, Decimal(cost))
			self.assertEqual(result.journal_inventory, Decimal(cost))

	def test_received_ledger_and_journal_mismatch(self):
		ledger = reconcile_receiving_cost(
			_receiving("RCV-A", "A", "UNIT-A"),
			_unit("UNIT-A", "A"),
			[_ledger("VCL-1", "UNIT-A", "A", "90.00", "RCV-A")],
			[
				_line("JE-1", "Inventory", "A", debit="100.00"),
				_line("JE-1", "Clearing", "A", credit="100.00"),
			],
		)
		self.assertTrue(ledger.mismatch)
		self.assertIn("Received cost does not match the Vehicle Cost Ledger.", ledger.mismatches)
		self.assertEqual(ledger.ledger_cost, Decimal("90.00"))
		journal = reconcile_receiving_cost(
			_receiving("RCV-A", "A", "UNIT-A"),
			_unit("UNIT-A", "A"),
			[_ledger("VCL-1", "UNIT-A", "A", "100.00", "RCV-A")],
			[
				_line("JE-1", "Inventory", "A", debit="70.00"),
				_line("JE-1", "Clearing", "A", credit="100.00"),
			],
		)
		self.assertIn("Received cost does not match the Journal Entry inventory lines.", journal.mismatches)
		self.assertEqual(journal.journal_inventory, Decimal("70.00"))
		self.assertIn(
			"Vehicle Cost Ledger does not match the Journal Entry inventory lines.", journal.mismatches
		)

	def test_blank_ownership_customer_and_draft_are_not_sources(self):
		receiving = _receiving("RCV-A", "A", "UNIT-A")
		rows = [_ledger("VCL-1", "UNIT-A", "A", "20.00", "RCV-A")]
		lines = [
			_line("JE-1", "Inventory", "A", debit="10.00"),
			_line("JE-1", "Clearing", "A", credit="10.00"),
		]
		blank = reconcile_receiving_cost(receiving, _unit("UNIT-A", "A", ownership="  "), rows, lines)
		customer = reconcile_receiving_cost(
			receiving, _unit("UNIT-A", "Beta", ownership=CUSTOMER), rows, lines
		)
		missing_company = reconcile_receiving_cost(receiving, _unit("UNIT-A", "  "), rows, lines)
		draft = dict(receiving)
		draft["docstatus"] = 0
		not_submitted = reconcile_receiving_cost(draft, _unit("UNIT-A", "A"), rows, lines)
		for result in (blank, customer, missing_company, not_submitted):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertIsNone(result.received_cost)
			self.assertEqual(result.mismatches, ())
		self.assertNotIn("A", repr(blank))
		self.assertNotIn("Beta", repr(customer))
		self.assertNotIn("A", repr(missing_company))

	def test_other_company_and_other_receiving_are_not_the_source(self):
		result = reconcile_receiving_cost(
			_receiving("RCV-A", "A", "UNIT-A", journal="JE-A", ledger="VCL-A"),
			_unit("UNIT-A", "A"),
			[
				_ledger("VCL-A", "UNIT-A", "A", "100.00", "RCV-A"),
				_ledger("VCL-B", "UNIT-A", "B", "40.00", "RCV-A"),
				_ledger("VCL-OTHER", "UNIT-A", "A", "15.00", "RCV-OTHER"),
				_ledger("VCL-DRAFT", "UNIT-A", "A", "15.00", "RCV-A", docstatus=0),
				_ledger("VCL-OLD", "UNIT-A", "A", "15.00", "RCV-A", docstatus=2),
			],
			[
				_line("JE-A", "Inventory", "A", debit="100.00"),
				_line("JE-A", "Clearing", "A", credit="100.00"),
				_line("JE-B", "Inventory", "B", debit="40.00"),
				_line("JE-A", "Inventory", "A", debit="50.00", docstatus=0),
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Cost Ledger VCL-B belongs to B, not A.", result.mismatches)
		self.assertEqual(result.ledger_cost, Decimal("100.00"))
		self.assertEqual(result.received_cost, Decimal("100.00"))
		self.assertEqual(result.journal_inventory, Decimal("100.00"))
		self.assertNotIn("RCV-OTHER", " ".join(result.mismatches))

	def test_clearing_credit_is_not_the_inventory_amount(self):
		result = _match("A", "100.00", "RCV-A", "UNIT-A", "JE-A", "VCL-A")
		self.assertEqual(result.journal_inventory, Decimal("100.00"))
		self.assertFalse(result.mismatch)

	def test_missing_journal_is_a_mismatch_and_nothing_is_written(self):
		receiving = _receiving("RCV-A", "A", "UNIT-A", journal="")
		result = reconcile_receiving_cost(
			receiving,
			_unit("UNIT-A", "A"),
			[_ledger("VCL-1", "UNIT-A", "A", "25.00", "RCV-A")],
			[],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Receiving RCV-A has no Journal Entry.", result.mismatches)
		self.assertEqual(result.journal_inventory, Decimal("0.00"))
		self.assertEqual(result.received_cost, Decimal("100.00"))
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("base_cost", rules)
		self.assertNotIn("freight", rules)
		self.assertNotIn("other_landed_cost", rules)
		self.assertNotIn(DEALERSHIP, report)
		self.assertNotIn(CUSTOMER, report)
		self.assertNotIn("customer", report)
		self.assertIn("reconcile_receiving_cost", report)
		self.assertIn("limit_page_length=0", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("receiving_cost_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_082_records_the_receiving_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-081"), text.index("## ADR-082"))
			self.assertIn("does not insert a Vehicle Cost Ledger row", text)
			self.assertIn("Journal Entry inventory", text)


if __name__ == "__main__":
	unittest.main()

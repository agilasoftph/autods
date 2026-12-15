# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Unit cost comparison follows ADR-077.

This file reads source and imports ``cost_reconciliation``, which does not
import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from decimal import Decimal
from pathlib import Path

from autods.vehicle_sales.cost_reconciliation import reconcile_vehicle_unit_cost
from autods.vehicle_sales.vehicle_unit_ownership_rules import CUSTOMER, DEALERSHIP

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "vehicle_sales" / "cost_reconciliation.py"
REPORT = REPO / "autods" / "vehicle_sales" / "cost_reconciliation_report.py"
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


def _unit(name, company, cost, ownership=DEALERSHIP):
	return {"name": name, "ownership": ownership, "company": company, "current_cost": cost}


def _ledger(name, unit, company, amount, cost_type="Base", journal="JE-1", account="Inventory", docstatus=1):
	return {
		"name": name,
		"vehicle_unit": unit,
		"company": company,
		"docstatus": docstatus,
		"cost_type": cost_type,
		"amount": amount,
		"account": account,
		"journal_entry": journal,
	}


def _gl(journal, account, company, debit=0, credit=0, docstatus=1, voucher_type="Journal Entry"):
	return {
		"voucher_type": voucher_type,
		"voucher_no": journal,
		"account": account,
		"company": company,
		"debit": debit,
		"credit": credit,
		"is_cancelled": 0,
		"docstatus": docstatus,
	}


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


class TestCostReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "100.00"),
			[_ledger("VCL-A", "UNIT-A", "A", "100.00", journal="JE-A")],
			[_gl("JE-A", "Inventory", "A", debit="100.00")],
		)
		company_b = reconcile_vehicle_unit_cost(
			_unit("UNIT-B", "B", "80.50"),
			[_ledger("VCL-B", "UNIT-B", "B", "80.50", journal="JE-B")],
			[_gl("JE-B", "Inventory", "B", debit="80.50")],
		)
		for result, cost in ((company_a, "100.00"), (company_b, "80.50")):
			self.assertTrue(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.mismatches, ())
			self.assertEqual(result.stored_cost, Decimal(cost))
			self.assertEqual(result.ledger_cost, Decimal(cost))
			self.assertEqual(result.gl_cost, Decimal(cost))

	def test_cogs_reduces_cost_on_the_ledger_account(self):
		result = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "0.00"),
			[
				_ledger("VCL-BASE", "UNIT-A", "A", "100.00", journal="JE-BASE"),
				_ledger(
					"VCL-COGS", "UNIT-A", "A", "100.00", cost_type="COGS", journal="JE-COGS", account="COGS"
				),
			],
			[
				_gl("JE-BASE", "Inventory", "A", debit="100.00"),
				_gl("JE-BASE", "Clearing", "A", credit="100.00"),
				_gl("JE-COGS", "COGS", "A", debit="100.00"),
				_gl("JE-COGS", "Inventory", "A", credit="100.00"),
			],
		)
		self.assertFalse(result.mismatch)
		self.assertEqual(result.stored_cost, Decimal("0.00"))
		self.assertEqual(result.ledger_cost, Decimal("0.00"))
		self.assertEqual(result.gl_cost, Decimal("0.00"))

	def test_stored_cost_ledger_and_gl_mismatch(self):
		stored = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "100.00"),
			[_ledger("VCL-A", "UNIT-A", "A", "90.00")],
			[_gl("JE-1", "Inventory", "A", debit="90.00")],
		)
		self.assertTrue(stored.mismatch)
		self.assertIn("Stored cost does not match the Vehicle Cost Ledger.", stored.mismatches)
		self.assertEqual(stored.ledger_cost, Decimal("90.00"))
		gl = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "100.00"),
			[_ledger("VCL-A", "UNIT-A", "A", "100.00")],
			[_gl("JE-1", "Inventory", "A", debit="80.00")],
		)
		self.assertTrue(gl.mismatch)
		self.assertIn("Stored cost does not match the related GL entries.", gl.mismatches)
		self.assertIn(
			"Journal Entry JE-1 on Inventory does not match the Vehicle Cost Ledger.", gl.mismatches
		)
		self.assertEqual(gl.gl_cost, Decimal("80.00"))

	def test_blank_ownership_and_customer_are_not_sources(self):
		rows = [_ledger("VCL-A", "UNIT-A", "A", "20.00")]
		gl_rows = [_gl("JE-1", "Inventory", "A", debit="10.00")]
		blank = reconcile_vehicle_unit_cost(_unit("UNIT-A", "A", "10.00", ownership="  "), rows, gl_rows)
		customer = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "Beta", "10.00", ownership=CUSTOMER), rows, gl_rows
		)
		missing_company = reconcile_vehicle_unit_cost(_unit("UNIT-A", "  ", "10.00"), rows, gl_rows)
		for result in (blank, customer, missing_company):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertIsNone(result.stored_cost)
			self.assertEqual(result.mismatches, ())
		self.assertNotIn("A", repr(blank))
		self.assertNotIn("Beta", repr(customer))
		self.assertNotIn("A", repr(missing_company))

	def test_other_company_draft_and_cancelled_rows_are_not_the_source(self):
		result = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "100.00"),
			[
				_ledger("VCL-A", "UNIT-A", "A", "100.00", journal="JE-A"),
				_ledger("VCL-B", "UNIT-A", "B", "40.00", journal="JE-B"),
				_ledger("VCL-DRAFT", "UNIT-A", "A", "15.00", docstatus=0, journal="JE-DRAFT"),
				_ledger("VCL-OLD", "UNIT-A", "A", "15.00", docstatus=2, journal="JE-OLD"),
				_ledger("VCL-OTHER", "UNIT-B", "A", "999.00", journal="JE-OTHER"),
			],
			[
				_gl("JE-A", "Inventory", "A", debit="100.00"),
				_gl("JE-B", "Inventory", "B", debit="40.00"),
				_gl("JE-A", "Inventory", "A", debit="100.00", docstatus=0),
				_gl("JE-A", "Inventory", "A", debit="50.00", docstatus=2),
			],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Cost Ledger VCL-B belongs to B, not A.", result.mismatches)
		self.assertEqual(result.ledger_cost, Decimal("140.00"))
		self.assertEqual(result.gl_cost, Decimal("100.00"))
		self.assertNotIn("JE-OTHER", " ".join(result.mismatches))

	def test_missing_journal_is_a_mismatch_and_nothing_is_written(self):
		result = reconcile_vehicle_unit_cost(
			_unit("UNIT-A", "A", "25.00"),
			[_ledger("VCL-A", "UNIT-A", "A", "25.00", journal="")],
			[],
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Cost Ledger VCL-A has no Journal Entry.", result.mismatches)
		self.assertEqual(result.gl_cost, Decimal("0.00"))
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("Dealership", report)
		self.assertNotIn("Customer", report)
		self.assertIn("reconcile_vehicle_unit_cost", report)
		self.assertIn("limit_page_length=0", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("cost_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_077_records_the_read_only_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertIn("## ADR-077", text)
			self.assertIn("current_cost", text)
			self.assertIn("Delivery-versus-COGS", text)
			self.assertIn("does not insert a Vehicle Cost Ledger row", text)


if __name__ == "__main__":
	unittest.main()

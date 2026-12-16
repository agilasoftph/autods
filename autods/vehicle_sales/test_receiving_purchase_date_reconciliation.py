# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Vehicle Receiving purchase date comparison follows ADR-085.

This file reads source and imports ``receiving_purchase_date_reconciliation``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.vehicle_sales.receiving_purchase_date_reconciliation import (
	reconcile_receiving_purchase_date,
)
from autods.vehicle_sales.vehicle_unit_ownership_rules import CUSTOMER, DEALERSHIP

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "vehicle_sales" / "receiving_purchase_date_reconciliation.py"
REPORT = REPO / "autods" / "vehicle_sales" / "receiving_purchase_date_reconciliation_report.py"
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


def _receiving(name, company, unit, posted="2026-12-16"):
	return {
		"name": name,
		"docstatus": 1,
		"company": company,
		"vehicle_unit": unit,
		"posting_date": posted,
	}


def _unit(name, company, receiving, purchased="2026-12-16", ownership=DEALERSHIP):
	return {
		"name": name,
		"ownership": ownership,
		"company": company,
		"purchase_date": purchased,
		"vehicle_receiving": receiving,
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


class TestReceivingPurchaseDateReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = reconcile_receiving_purchase_date(
			_receiving("RCV-A", "A", "UNIT-A", "2026-12-16"),
			_unit("UNIT-A", "A", "RCV-A", "2026-12-16 00:00:00"),
		)
		company_b = reconcile_receiving_purchase_date(
			_receiving("RCV-B", "B", "UNIT-B", "2026-01-02"),
			_unit("UNIT-B", "B", "RCV-B", "2026-01-02"),
		)
		self.assertTrue(company_a.compared)
		self.assertFalse(company_a.mismatch)
		self.assertEqual(company_a.purchase_date, "2026-12-16")
		self.assertEqual(company_a.posting_date, "2026-12-16")
		self.assertFalse(company_b.mismatch)
		self.assertEqual(company_b.purchase_date, "2026-01-02")

	def test_purchase_date_mismatch(self):
		result = reconcile_receiving_purchase_date(
			_receiving("RCV-A", "A", "UNIT-A", "2026-12-16"),
			_unit("UNIT-A", "A", "RCV-A", "2026-12-01"),
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Purchase date does not match the receiving posting date.", result.mismatches)
		self.assertEqual(result.purchase_date, "2026-12-01")
		self.assertEqual(result.posting_date, "2026-12-16")

	def test_two_blank_dates_match_and_one_blank_does_not(self):
		blank = reconcile_receiving_purchase_date(
			_receiving("RCV-A", "A", "UNIT-A", "  "),
			_unit("UNIT-A", "A", "RCV-A", None),
		)
		self.assertTrue(blank.compared)
		self.assertFalse(blank.mismatch)
		self.assertIsNone(blank.purchase_date)
		self.assertIsNone(blank.posting_date)
		one = reconcile_receiving_purchase_date(
			_receiving("RCV-A", "A", "UNIT-A", "2026-12-16"),
			_unit("UNIT-A", "A", "RCV-A", ""),
		)
		self.assertTrue(one.mismatch)
		self.assertIsNone(one.purchase_date)
		self.assertEqual(one.posting_date, "2026-12-16")

	def test_blank_ownership_customer_and_other_receiving_are_not_sources(self):
		receiving = _receiving("RCV-A", "A", "UNIT-A")
		blank = reconcile_receiving_purchase_date(receiving, _unit("UNIT-A", "A", "RCV-A", ownership="  "))
		customer = reconcile_receiving_purchase_date(
			receiving, _unit("UNIT-A", "Beta", "RCV-A", ownership=CUSTOMER)
		)
		missing_company = reconcile_receiving_purchase_date(receiving, _unit("UNIT-A", "  ", "RCV-A"))
		draft = dict(receiving)
		draft["docstatus"] = 0
		not_submitted = reconcile_receiving_purchase_date(draft, _unit("UNIT-A", "A", "RCV-A"))
		other = reconcile_receiving_purchase_date(receiving, _unit("UNIT-A", "Gamma", "RCV-OTHER"))
		for result in (blank, customer, missing_company, not_submitted, other):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertIsNone(result.purchase_date)
			self.assertEqual(result.mismatches, ())
		self.assertNotIn("A", repr(blank))
		self.assertNotIn("Beta", repr(customer))
		self.assertNotIn("A", repr(missing_company))
		self.assertNotIn("Gamma", repr(other))

	def test_other_company_is_reported(self):
		result = reconcile_receiving_purchase_date(
			_receiving("RCV-A", "B", "UNIT-A", "2026-12-16"),
			_unit("UNIT-A", "A", "RCV-A", "2026-12-16"),
		)
		self.assertTrue(result.mismatch)
		self.assertIn("Vehicle Receiving RCV-A belongs to B, not A.", result.mismatches)
		self.assertEqual(result.purchase_date, "2026-12-16")
		self.assertNotIn("Purchase date does not match the receiving posting date.", result.mismatches)

	def test_nothing_is_written(self):
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("base_cost", rules)
		self.assertNotIn("purchase_price", rules)
		self.assertNotIn("warehouse", rules)
		self.assertNotIn("total_cost", rules)
		self.assertNotIn("Vehicle Cost Ledger", rules)
		self.assertNotIn(DEALERSHIP, report)
		self.assertNotIn(CUSTOMER, report)
		self.assertNotIn("customer", report)
		self.assertIn("reconcile_receiving_purchase_date", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("receiving_purchase_date_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_085_records_the_purchase_date_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-084"), text.index("## ADR-085"))
			self.assertIn("purchase date stored on the unit", text)
			self.assertIn("does not insert a Vehicle Cost Ledger row", text)


if __name__ == "__main__":
	unittest.main()

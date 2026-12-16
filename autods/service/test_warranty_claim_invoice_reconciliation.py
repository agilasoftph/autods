# Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
# For license information, please see license.txt

"""Warranty Claim and Sales Invoice link comparison follows ADR-086.

This file reads source and imports ``warranty_claim_invoice_reconciliation``,
which does not import Frappe. It does not patch ``frappe.session.user``.
"""

import ast
import unittest
from pathlib import Path

from autods.service.warranty_claim_invoice_reconciliation import reconcile_warranty_claim_invoice

REPO = Path(__file__).resolve().parents[2]
RULES = REPO / "autods" / "service" / "warranty_claim_invoice_reconciliation.py"
REPORT = REPO / "autods" / "service" / "warranty_claim_invoice_reconciliation_report.py"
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
}


def _claim(name="WC-A", unit="UNIT-A", order="RO-A", invoice="SI-A", docstatus=1):
	return {
		"name": name,
		"docstatus": docstatus,
		"vehicle_unit": unit,
		"repair_order": order,
		"sales_invoice": invoice,
	}


def _order(name="RO-A", company="A"):
	return {"name": name, "company": company}


def _invoice(name="SI-A", company="A", unit="UNIT-A", order="RO-A", docstatus=1, found=True):
	return {
		"found": found,
		"name": name,
		"docstatus": docstatus,
		"company": company,
		"vehicle_unit": unit,
		"repair_order": order,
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


class TestWarrantyClaimInvoiceReconciliation(unittest.TestCase):
	def test_company_a_and_company_b_match(self):
		company_a = reconcile_warranty_claim_invoice(_claim(), _order(), _invoice())
		company_b = reconcile_warranty_claim_invoice(
			_claim("WC-B", "UNIT-B", "RO-B", "SI-B"),
			_order("RO-B", "B"),
			_invoice("SI-B", "B", "UNIT-B", "RO-B"),
		)
		for result in (company_a, company_b):
			self.assertTrue(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.mismatches, ())

	def test_stored_links_that_differ_are_reported(self):
		unit = reconcile_warranty_claim_invoice(_claim(), _order(), _invoice(unit="UNIT-OTHER"))
		order = reconcile_warranty_claim_invoice(_claim(), _order(), _invoice(order="RO-OTHER"))
		self.assertIn("Sales Invoice SI-A names Vehicle Unit UNIT-OTHER, not UNIT-A.", unit.mismatches)
		self.assertIn("Sales Invoice SI-A names Repair Order RO-OTHER, not RO-A.", order.mismatches)

	def test_blank_invoice_links_are_not_filled(self):
		result = reconcile_warranty_claim_invoice(
			_claim(),
			_order(company=""),
			_invoice(company="Beta", unit="", order=""),
		)
		self.assertTrue(result.compared)
		self.assertFalse(result.mismatch)
		self.assertEqual(result.mismatches, ())
		self.assertNotIn("Beta", repr(result))

	def test_company_difference_and_cancelled_invoice(self):
		company = reconcile_warranty_claim_invoice(_claim(), _order(), _invoice(company="B"))
		self.assertIn("Sales Invoice SI-A belongs to B, not A.", company.mismatches)
		cancelled = reconcile_warranty_claim_invoice(_claim(), _order(), _invoice(docstatus=2))
		self.assertIn("Sales Invoice SI-A is cancelled.", cancelled.mismatches)
		missing = reconcile_warranty_claim_invoice(_claim(), _order(), None)
		self.assertTrue(missing.compared)
		self.assertIn("Sales Invoice SI-A was not found.", missing.mismatches)

	def test_claim_without_an_invoice_and_a_draft_are_not_compared(self):
		no_invoice = reconcile_warranty_claim_invoice(_claim(invoice=""), _order(company="Gamma"), _invoice())
		draft = reconcile_warranty_claim_invoice(_claim(docstatus=0), _order(company="Gamma"), _invoice())
		for result in (no_invoice, draft):
			self.assertFalse(result.compared)
			self.assertFalse(result.mismatch)
			self.assertEqual(result.mismatches, ())
			self.assertNotIn("Gamma", repr(result))

	def test_nothing_is_written(self):
		rules = RULES.read_text(encoding="utf-8")
		report = REPORT.read_text(encoding="utf-8")
		self.assertNotIn("import frappe", rules)
		self.assertNotIn("session.user", rules)
		self.assertNotIn("grand_total", rules)
		self.assertNotIn("custom_repair_bill_type", rules)
		self.assertNotIn("Dealership", report)
		self.assertNotIn("customer", report)
		self.assertIn("reconcile_warranty_claim_invoice", report)
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(rules)))
		self.assertTrue(_WRITE_CALLS.isdisjoint(_calls(report)))
		self.assertNotIn("warranty_claim_invoice_reconciliation", HOOKS.read_text(encoding="utf-8"))

	def test_adr_086_records_the_claim_invoice_comparison(self):
		for path in DECISION_LOGS:
			text = path.read_text(encoding="utf-8")
			self.assertLess(text.index("## ADR-085"), text.index("## ADR-086"))
			self.assertIn("claim stores no amount", text)
			self.assertIn("does not insert a ledger", text)


if __name__ == "__main__":
	unittest.main()
